"""Сценарии приложения: генерация отчёта, журнал проверки, расчёт экономии."""
from __future__ import annotations

import json
from statistics import mean

from . import claims as cl
from . import config, db, facts, llm

AI_TOOL = "Ollama {ver} + {model} (локально), PetHome AI Quality Manager"


def get_period(period_id: str | None = None, start: str | None = None, end: str | None = None) -> config.Period:
    if start and end:
        return config.custom_period(start, end)
    if period_id == "WEEK":
        return config.week_to_date()
    return config.period_by_id(period_id or "S2")


def disclosure(report: dict) -> str:
    tool = AI_TOOL.format(ver=report.get("ollama_version") or "", model=report.get("model") or "")
    if report["status"] == "approved" and report.get("reviewer"):
        check = (f"Каждое утверждение сверено с первичными источниками (GitHub, файлы проекта). "
                 f"Проверил(а) и утвердил(а): {report['reviewer']}, {report['approved_at'][:10]}.")
    else:
        check = "ЧЕРНОВИК: факты ещё не подтверждены человеком. Не отправлять без проверки."
    return (f"Раскрытие использования ИИ. Инструмент: {tool}. Назначение: формулировка текста отчёта "
            f"вокруг готовых чисел; все числа рассчитаны Python-скриптом из GitHub API и файлов проекта, "
            f"модель чисел не считала. Промпт: {report['prompt_version']}. Статус проверки: {check}")


def create_report(period: config.Period, prompt_version: str, *, origin: str = "ui",
                  experiment: bool = False, model: str | None = None) -> int:
    fact_doc = facts.build_facts(period)
    fj = facts.facts_for_model(fact_doc)
    g = llm.generate(prompt_version, fj, model=model)
    rid = db.execute(
        """INSERT INTO reports(period_id, period_json, prompt_version, model, model_digest, ollama_version,
           temperature, seed, system_prompt, user_prompt, facts_json, raw_output, draft_text, gen_seconds,
           prompt_tokens, output_tokens, experiment, origin, created_at)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (period.id, json.dumps(period.as_dict(), ensure_ascii=False), g["prompt_version"], g["model"], g["digest"],
         g["ollama_version"], g["temperature"], g["seed"], g["system_prompt"], g["user_prompt"],
         json.dumps(fact_doc, ensure_ascii=False), g["text"], g["text"], g["gen_seconds"],
         g["prompt_tokens"], g["output_tokens"], int(experiment), origin, db.now()))
    rebuild_claims(rid)
    return rid


def rebuild_claims(rid: int) -> None:
    """Заново разбирает исходный ответ модели на утверждения (журнал проверки строится по ответу модели)."""
    r = db.one("SELECT * FROM reports WHERE id=?", (rid,))
    fdoc = json.loads(r["facts_json"])
    db.execute("DELETE FROM claims WHERE report_id=?", (rid,))
    db.execute("DELETE FROM report_issues WHERE report_id=? AND checked_by='автопроверка'", (rid,))
    for i, c in enumerate(cl.split_claims(r["raw_output"]), 1):
        a = cl.auto_check(c, fdoc["facts"])
        db.execute("INSERT INTO claims(report_id, idx, section, text, fact_ids, auto_flags) VALUES(?,?,?,?,?,?)",
                   (rid, i, c["section"], c["text"], cl.dumps(a["fact_ids"]), cl.dumps(a["flags"])))
    for iss in cl.report_level_checks(r["raw_output"]):
        db.execute("INSERT INTO report_issues(report_id, kind, error_type, description, checked_by) VALUES(?,?,?,?,?)",
                   (rid, iss["kind"], iss["error_type"], iss["description"], "автопроверка"))


def report_full(rid: int) -> dict:
    r = db.one("SELECT * FROM reports WHERE id=?", (rid,))
    if not r:
        raise KeyError(rid)
    r["period"] = json.loads(r.pop("period_json"))
    r["facts"] = json.loads(r.pop("facts_json"))
    r["claims"] = db.rows("SELECT * FROM claims WHERE report_id=? ORDER BY idx", (rid,))
    for c in r["claims"]:
        c["fact_ids"] = json.loads(c["fact_ids"] or "[]")
        c["auto_flags"] = json.loads(c["auto_flags"] or "[]")
    r["issues"] = db.rows("SELECT * FROM report_issues WHERE report_id=?", (rid,))
    r["word_count"] = cl.word_count(r["raw_output"])
    r["disclosure"] = disclosure(r)
    r["stats"] = report_stats(r)
    return r


def report_stats(r: dict) -> dict:
    cs = r["claims"]
    checked = [c for c in cs if c["verdict"] != "pending"]
    sem = [c for c in cs if c["verdict"] == "semantic"]
    sty = [c for c in cs if c["verdict"] == "stylistic"]
    iss_sem = [i for i in r["issues"] if i["kind"] == "semantic"]
    iss_sty = [i for i in r["issues"] if i["kind"] == "stylistic"]
    n = len(cs)
    return {
        "claims": n, "checked": len(checked), "pending": n - len(checked),
        "correct": sum(c["verdict"] == "correct" for c in cs),
        "semantic": len(sem), "stylistic": len(sty),
        "report_semantic": len(iss_sem), "report_stylistic": len(iss_sty),
        "error_rate": round((len(sem) + len(sty)) / n, 3) if n else None,
        "semantic_rate": round(len(sem) / n, 3) if n else None,
        "stylistic_rate": round(len(sty) / n, 3) if n else None,
        "human_confirmed": sum(c["human_confirmed"] for c in cs),
    }


def list_reports() -> list[dict]:
    out = []
    for r in db.rows("SELECT id FROM reports ORDER BY id DESC"):
        f = report_full(r["id"])
        out.append({k: f[k] for k in ("id", "period_id", "period", "prompt_version", "model", "status", "reviewer",
                                      "approved_at", "gen_seconds", "review_seconds", "fix_seconds", "created_at",
                                      "experiment", "origin", "word_count", "stats")})
    return out


def compare_prompts() -> dict:
    """Доля ошибок по версиям промпта (одинаковая методика для V1 и V2): только экспериментальные отчёты."""
    res = {}
    for r in db.rows("SELECT id, prompt_version, period_id FROM reports WHERE experiment=1 ORDER BY id"):
        f = report_full(r["id"])
        s = f["stats"]
        v = res.setdefault(r["prompt_version"], {"reports": [], "claims": 0, "semantic": 0, "stylistic": 0,
                                                 "report_semantic": 0, "report_stylistic": 0, "pending": 0,
                                                 "words": [], "gen_seconds": []})
        v["reports"].append({"id": r["id"], "period": r["period_id"], **s, "words": f["word_count"]})
        for k in ("claims", "semantic", "stylistic", "report_semantic", "report_stylistic", "pending"):
            v[k] += s[k]
        v["words"].append(f["word_count"])
        v["gen_seconds"].append(f["gen_seconds"])
    for v in res.values():
        n = v["claims"]
        v["error_rate"] = round((v["semantic"] + v["stylistic"]) / n, 3) if n else None
        v["semantic_rate"] = round(v["semantic"] / n, 3) if n else None
        v["stylistic_rate"] = round(v["stylistic"] / n, 3) if n else None
        v["avg_words"] = round(mean(v["words"]), 1) if v["words"] else None
        v["avg_gen_seconds"] = round(mean(v["gen_seconds"]), 1) if v["gen_seconds"] else None
    return res


def json_setting(key: str):
    """Значение настройки, сохранённое как JSON (команда, статус проверки); None, если не задано."""
    raw = db.get_setting(key)
    try:
        return json.loads(raw) if raw else None
    except ValueError:
        return None


def savings() -> dict:
    manual = db.rows("SELECT * FROM time_entries WHERE kind='manual' ORDER BY id")
    dev = db.rows("SELECT * FROM time_entries WHERE kind='dev' ORDER BY id")
    approved = db.rows("SELECT gen_seconds, review_seconds, fix_seconds FROM reports "
                       "WHERE status='approved' AND review_seconds > 0")
    gen_all = [r["gen_seconds"] for r in db.rows("SELECT gen_seconds FROM reports WHERE gen_seconds IS NOT NULL")]
    out: dict = {"manual": manual, "dev": dev, "approved_reports": len(approved),
                 "review_status": json_setting("review_status"),
                 "manual_needed": max(0, 3 - len(manual))}
    out["manual_avg_min"] = round(mean(m["minutes"] for m in manual), 1) if manual else None
    out["gen_min"] = round(mean(gen_all) / 60, 2) if gen_all else None
    out["review_min"] = round(mean(r["review_seconds"] for r in approved) / 60, 1) if approved else None
    out["fix_min"] = round(mean(r["fix_seconds"] for r in approved) / 60, 1) if approved else None
    out["dev_hours"] = round(sum(d["minutes"] for d in dev) / 60, 1) if dev else None
    if out["manual_avg_min"] is not None and out["gen_min"] is not None:
        # Порог без выдуманных значений: экономия > 0 только если проверка + правка короче этого времени
        out["breakeven_review_fix_min"] = round(out["manual_avg_min"] - out["gen_min"], 1)
    ready = len(manual) >= 3 and approved and gen_all
    if ready:
        ai = out["gen_min"] + out["review_min"] + out["fix_min"]
        out["ai_total_min"] = round(ai, 1)
        out["net_saving_min"] = round(out["manual_avg_min"] - ai, 1)
        out["saving_pct"] = round(100 * out["net_saving_min"] / out["manual_avg_min"], 1)
        if out["dev_hours"] is not None:
            if out["net_saving_min"] > 0:
                n = out["dev_hours"] * 60 / out["net_saving_min"]
                out["payback_reports"] = round(n, 1)
                out["payback_weeks"] = round(n, 1)  # один отчёт в неделю
                out["payback_note"] = ("Окупаемость при одном отчёте в неделю. Семестр ≈ 15 недель: "
                                       + ("окупается в пределах семестра." if n <= 15 else
                                          "в пределах семестра НЕ окупается."))
            else:
                out["payback_reports"] = None
                out["payback_weeks"] = None
                out["payback_note"] = ("Чистая экономия не положительная: автоматизация не окупается — "
                                       "проверка и правка черновика занимают не меньше времени, чем ручная подготовка.")
    else:
        miss = []
        if len(manual) < 3:
            miss.append(f"ручные замеры: {len(manual)} из 3")
        if not approved:
            miss.append("нет утверждённого отчёта с замером времени проверки")
        out["missing"] = miss
    return out
