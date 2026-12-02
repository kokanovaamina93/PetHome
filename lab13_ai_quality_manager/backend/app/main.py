"""PetHome AI Quality Manager — FastAPI backend.

Запуск: uvicorn app.main:app --port 8010 (из папки backend).
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import analytics, claims, config, db, exports, facts, llm, service
from .collector import github as gh
from .sanitize import FORBIDDEN_CATEGORIES

app = FastAPI(title="PetHome AI Quality Manager", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5174", "http://127.0.0.1:5174"],
                   allow_methods=["*"], allow_headers=["*"])
db.init()
_jobs: dict[str, dict] = {}
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@app.get("/api/health")
def health():
    return {"ok": True, "ollama": llm.status(db.get_setting("model", config.OLLAMA_MODEL))["ok"]}


# ------------------------------------------------------------------ данные
@app.get("/api/periods")
def periods():
    w = config.week_to_date()
    return {"periods": [p.as_dict() for p in config.PERIODS], "week": w.as_dict()}


@app.get("/api/overview")
def overview():
    return analytics.overview()


@app.get("/api/sprints")
def sprints():
    return analytics.sprint_compare()


@app.get("/api/quality")
def quality():
    return analytics.quality()


@app.get("/api/defects")
def defects():
    return analytics.defects()


@app.get("/api/facts")
def get_facts(period_id: str = "S2", start: str | None = None, end: str | None = None):
    try:
        p = service.get_period(period_id, start, end)
    except (KeyError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc
    d = facts.build_facts(p)
    return {**d, "model_payload": facts.facts_for_model(d)}


def _collect_job(offline: bool):
    _jobs["collect"] = {"state": "running"}
    try:
        meta = gh.collect_all(offline=offline)
        _jobs["collect"] = {"state": "done", "meta": meta}
    except Exception as exc:  # noqa: BLE001
        _jobs["collect"] = {"state": "error", "error": str(exc)[:300]}


@app.post("/api/collect")
def collect(offline: bool = False):
    if _jobs.get("collect", {}).get("state") == "running":
        return _jobs["collect"]
    threading.Thread(target=_collect_job, args=(offline,), daemon=True).start()
    return {"state": "running"}


@app.get("/api/collect")
def collect_status():
    meta_file = gh.CACHE / "_collect_meta.json"
    last = json.loads(meta_file.read_text("utf-8")) if meta_file.is_file() else None
    return {"job": _jobs.get("collect"), "last": last}


# ------------------------------------------------------------------ отчёты
class GenerateIn(BaseModel):
    period_id: str | None = "S2"
    start: str | None = None
    end: str | None = None
    prompt_version: str = "V1"
    experiment: bool = False


def _gen_job(job_id: str, body: GenerateIn):
    _jobs[job_id] = {"state": "running"}
    try:
        p = service.get_period(body.period_id, body.start, body.end)
        rid = service.create_report(p, body.prompt_version, experiment=body.experiment,
                                    model=db.get_setting("model", config.OLLAMA_MODEL))
        exports.save_report_files(rid)
        _jobs[job_id] = {"state": "done", "report_id": rid}
    except Exception as exc:  # noqa: BLE001
        _jobs[job_id] = {"state": "error", "error": f"{type(exc).__name__}: {exc}"[:400]}


@app.post("/api/reports/generate")
def generate(body: GenerateIn):
    if body.prompt_version.upper() not in llm.available_prompts():
        raise HTTPException(400, "Нет такой версии промпта")
    if not llm.status()["ok"]:
        raise HTTPException(503, "Ollama недоступна на " + config.OLLAMA_URL)
    job_id = f"gen_{len(_jobs) + 1}"
    threading.Thread(target=_gen_job, args=(job_id, body), daemon=True).start()
    return {"job_id": job_id, "state": "running"}


@app.get("/api/jobs/{job_id}")
def job(job_id: str):
    if job_id not in _jobs:
        raise HTTPException(404)
    return _jobs[job_id]


@app.get("/api/reports")
def reports():
    return service.list_reports()


@app.get("/api/reports/{rid}")
def report(rid: int):
    try:
        return service.report_full(rid)
    except KeyError as exc:
        raise HTTPException(404) from exc


class DraftIn(BaseModel):
    draft_text: str


@app.put("/api/reports/{rid}/draft")
def save_draft(rid: int, body: DraftIn):
    r = db.one("SELECT status FROM reports WHERE id=?", (rid,))
    if not r:
        raise HTTPException(404)
    if r["status"] == "approved":
        raise HTTPException(409, "Отчёт уже утверждён")
    db.execute("UPDATE reports SET draft_text=? WHERE id=?", (body.draft_text, rid))
    return {"ok": True}


class TimeIn(BaseModel):
    kind: str = Field(pattern="^(review|fix)$")
    seconds: float = Field(ge=0, le=6 * 3600)


@app.post("/api/reports/{rid}/time")
def add_time(rid: int, body: TimeIn):
    col = "review_seconds" if body.kind == "review" else "fix_seconds"
    db.execute(f"UPDATE reports SET {col} = COALESCE({col},0) + ? WHERE id=?", (body.seconds, rid))
    return db.one(f"SELECT review_seconds, fix_seconds FROM reports WHERE id=?", (rid,))


class ApproveIn(BaseModel):
    reviewer: str = Field(min_length=2, max_length=80)


@app.post("/api/reports/{rid}/approve")
def approve(rid: int, body: ApproveIn):
    r = service.report_full(rid)
    if r["stats"]["pending"]:
        raise HTTPException(409, f"Не проверено утверждений: {r['stats']['pending']}. Проверьте все перед утверждением.")
    db.execute("UPDATE reports SET status='approved', reviewer=?, approved_at=? WHERE id=?",
               (body.reviewer.strip(), db.now(), rid))
    db.execute("UPDATE claims SET human_confirmed=1, confirmed_by=?, confirmed_at=? WHERE report_id=?",
               (body.reviewer.strip(), db.now(), rid))
    exports.save_report_files(rid)
    return service.report_full(rid)


@app.delete("/api/reports/{rid}")
def delete_report(rid: int):
    r = db.one("SELECT experiment FROM reports WHERE id=?", (rid,))
    if not r:
        raise HTTPException(404)
    if r["experiment"]:
        raise HTTPException(409, "Отчёты эксперимента удалять нельзя: на них построен журнал ошибок")
    db.execute("DELETE FROM reports WHERE id=?", (rid,))
    return {"ok": True}


@app.get("/api/reports/{rid}/docx")
def report_docx(rid: int):
    data = exports.report_docx(rid)
    return Response(data, media_type=DOCX,
                    headers={"Content-Disposition": f'attachment; filename="PetHome_report_{rid}.docx"'})


# ------------------------------------------------------------ журнал ошибок
class ClaimIn(BaseModel):
    verdict: str = Field(pattern="^(pending|correct|semantic|stylistic)$")
    error_type: str | None = None
    actual: str | None = None
    source: str | None = None
    fix: str | None = None
    checked_by: str | None = None


@app.put("/api/claims/{cid}")
def update_claim(cid: int, body: ClaimIn):
    c = db.one("SELECT c.id, r.status FROM claims c JOIN reports r ON r.id=c.report_id WHERE c.id=?", (cid,))
    if not c:
        raise HTTPException(404)
    if c["status"] == "approved":
        raise HTTPException(409, "Отчёт утверждён, журнал закрыт")
    db.execute("""UPDATE claims SET verdict=?, error_type=?, actual=?, source=?, fix=?, checked_by=?, checked_at=?
                  WHERE id=?""", (body.verdict, body.error_type, body.actual, body.source, body.fix,
                                  body.checked_by, db.now(), cid))
    return db.one("SELECT * FROM claims WHERE id=?", (cid,))


class ConfirmIn(BaseModel):
    confirmed_by: str = Field(min_length=2, max_length=80)
    confirmed: bool = True


@app.post("/api/claims/{cid}/confirm")
def confirm_claim(cid: int, body: ConfirmIn):
    db.execute("UPDATE claims SET human_confirmed=?, confirmed_by=?, confirmed_at=? WHERE id=?",
               (int(body.confirmed), body.confirmed_by if body.confirmed else None,
                db.now() if body.confirmed else None, cid))
    return db.one("SELECT * FROM claims WHERE id=?", (cid,))


@app.get("/api/journal")
def journal(prompt_version: str | None = None, verdict: str | None = None, period_id: str | None = None,
            experiment_only: bool = True):
    sql = """SELECT c.*, r.prompt_version, r.period_id, r.experiment FROM claims c
             JOIN reports r ON r.id = c.report_id WHERE 1=1"""
    args: list = []
    if experiment_only:
        sql += " AND r.experiment=1"
    if prompt_version:
        sql += " AND r.prompt_version=?"
        args.append(prompt_version)
    if verdict:
        sql += " AND c.verdict=?"
        args.append(verdict)
    if period_id:
        sql += " AND r.period_id=?"
        args.append(period_id)
    rows = db.rows(sql + " ORDER BY r.id, c.idx", tuple(args))
    for r in rows:
        r["fact_ids"] = json.loads(r["fact_ids"] or "[]")
        r["auto_flags"] = json.loads(r["auto_flags"] or "[]")
    issues = db.rows("""SELECT i.*, r.prompt_version, r.period_id FROM report_issues i JOIN reports r ON r.id=i.report_id
                        WHERE r.experiment=1 OR ?=0 ORDER BY i.report_id""", (int(experiment_only),))
    return {"claims": rows, "report_issues": issues, "compare": service.compare_prompts(),
            "error_types": claims.ERROR_TYPES}


@app.get("/api/journal/xlsx")
def journal_xlsx():
    return Response(exports.journal_xlsx(), media_type=XLSX,
                    headers={"Content-Disposition": 'attachment; filename="PetHome_error_journal.xlsx"'})


@app.get("/api/prompts")
def prompts():
    out = {}
    for v in llm.available_prompts():
        s, u = llm.load_prompt(v)
        out[v] = {"system": s, "user": u}
    return out


# ------------------------------------------------------------ экономия времени
class TimeEntryIn(BaseModel):
    kind: str = Field(pattern="^(manual|dev)$")
    label: str = Field(min_length=1, max_length=200)
    minutes: float = Field(gt=0, le=100000)
    entry_date: str | None = None
    note: str | None = None


@app.get("/api/savings")
def savings():
    return service.savings()


@app.post("/api/time-entries")
def add_entry(body: TimeEntryIn):
    rid = db.execute("INSERT INTO time_entries(kind,label,minutes,entry_date,note,created_at) VALUES(?,?,?,?,?,?)",
                     (body.kind, body.label, body.minutes, body.entry_date, body.note, db.now()))
    return db.one("SELECT * FROM time_entries WHERE id=?", (rid,))


@app.delete("/api/time-entries/{eid}")
def del_entry(eid: int):
    db.execute("DELETE FROM time_entries WHERE id=?", (eid,))
    return {"ok": True}


@app.get("/api/time/xlsx")
def time_xlsx():
    return Response(exports.time_xlsx(), media_type=XLSX,
                    headers={"Content-Disposition": 'attachment; filename="PetHome_time_measurements.xlsx"'})


# ------------------------------------------------------------------ настройки
@app.get("/api/settings")
def settings():
    model = db.get_setting("model", config.OLLAMA_MODEL)
    return {
        "github": {"repo": config.REPO_URL, "token_configured": bool(config.gh_token()),
                   "rate_limit": gh.rate_limit()},
        "ollama": llm.status(model),
        "model": model,
        "temperature": config.LLM_TEMPERATURE, "seed": config.LLM_SEED,
        "prompts": llm.available_prompts(),
        "default_prompt": db.get_setting("default_prompt", "V1"),  # по эксперименту V1 даёт меньше смысловых ошибок
        "automation": {
            "workflow": ".github/workflows/weekly-status.yml",
            "schedule": "каждую пятницу 10:00 UTC (cron '0 10 * * 5') + ручной запуск workflow_dispatch",
            "runner": db.get_setting("runner", "github-hosted"),
        },
        "forbidden": FORBIDDEN_CATEGORIES,
        "team": service.json_setting("team"),
        "review_status": service.json_setting("review_status"),
    }


class SettingsIn(BaseModel):
    model: str | None = None
    default_prompt: str | None = None
    runner: str | None = Field(default=None, pattern="^(github-hosted|self-hosted)$")


@app.put("/api/settings")
def put_settings(body: SettingsIn):
    if body.model:
        if body.model not in (llm.status().get("models") or []):
            raise HTTPException(400, "Модель не установлена в Ollama")
        db.set_setting("model", body.model)
    if body.default_prompt:
        db.set_setting("default_prompt", body.default_prompt.upper())
    if body.runner:
        db.set_setting("runner", body.runner)
    return settings()


# ------------------------------------------------------------------ фронтенд
DIST = config.ROOT / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        f = DIST / path
        if path and f.is_file() and DIST in f.resolve().parents:
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
