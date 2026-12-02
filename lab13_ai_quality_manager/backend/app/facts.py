"""Словарь фактов за период. ВСЕ числа считаются здесь, модель их только пересказывает.

Каждый факт: id (F01…), показатель, значение, источник (URL/файл), метод расчёта
и пометка достоверности. Если показатель нельзя достоверно восстановить для
прошлого периода, значение = "нет данных" и указана причина.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone

from . import config
from .collector import github as gh
from .collector import local
from .collector.tests_runner import run_tests_at
from .sanitize import neutralize_untrusted

NO_DATA = "нет данных"


def _dt(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _in(ts: datetime | None, p: config.Period) -> bool:
    return ts is not None and p.start_dt <= ts < p.end_dt


def _fmt_date(ts: datetime) -> str:
    return ts.astimezone(config.TEAM_TZ).strftime("%d.%m.%Y")


class FactBook:
    def __init__(self, period: config.Period):
        self.period = period
        self.facts: list[dict] = []
        self.injection_hits: list[dict] = []

    def add(self, key: str, label: str, value, source: str, method: str, *, unit: str = "",
            items: list | None = None, reliability: str = "точно", note: str = "", group: str = "") -> str:
        fid = f"F{len(self.facts) + 1:02d}"
        self.facts.append({"id": fid, "key": key, "group": group, "label": label, "value": value,
                           "unit": unit, "items": items or [], "source": source, "method": method,
                           "reliability": reliability, "note": note})
        return fid

    def safe_title(self, kind: str, number: int, title: str) -> str:
        t, hits = neutralize_untrusted(title)
        if hits:
            self.injection_hits.append({"kind": kind, "number": number, "filters": sorted(set(hits))})
        return t


def _issue_state_at(issue: dict, events: list[dict], at: datetime) -> str | None:
    """Состояние задачи на момент `at` по событиям closed/reopened. None — ещё не создана."""
    if _dt(issue["created_at"]) >= at:
        return None
    evs = sorted((e for e in events if e["issue"]["number"] == issue["number"]
                  and e["event"] in ("closed", "reopened") and _dt(e["created_at"]) < at),
                 key=lambda e: e["created_at"])
    if evs:
        return "closed" if evs[-1]["event"] == "closed" else "open"
    # событий нет в выгрузке — опираемся на closed_at
    ca = _dt(issue.get("closed_at"))
    return "closed" if ca and ca < at else "open"


def _labels_at(issue: dict, events: list[dict], at: datetime) -> set[str]:
    labels: set[str] = set()
    evs = sorted((e for e in events if e["issue"]["number"] == issue["number"]
                  and e["event"] in ("labeled", "unlabeled") and _dt(e["created_at"]) < at),
                 key=lambda e: e["created_at"])
    if not evs:  # события меток могли не попасть в выгрузку — текущие метки
        return {lb["name"] for lb in issue.get("labels", [])} if _dt(issue["created_at"]) < at else set()
    for e in evs:
        (labels.add if e["event"] == "labeled" else labels.discard)(e["label"]["name"])
    return labels


def run_outcome(run: dict) -> str:
    """Итог запуска Actions; у незавершённого conclusion = None — берём status (in_progress/queued)."""
    return run.get("conclusion") or run.get("status") or "unknown"


def build_facts(period: config.Period, *, run_tests: bool = True) -> dict:
    fb = FactBook(period)
    p = period
    R = config.REPO_URL
    issues_all = gh.load("issues")["data"]
    events_c = gh.load("issue_events")
    events = events_c["data"]
    pulls = gh.load("pulls")["data"]
    runs = gh.load("actions_runs")["data"]
    deployments = gh.load("deployments")
    issues = [i for i in issues_all if "pull_request" not in i]
    fetched = gh.load("issues")["fetched_utc"]

    # ---------------------------------------------------------------- задачи
    created = sorted((i for i in issues if _in(_dt(i["created_at"]), p)), key=lambda i: i["number"])
    closed = sorted((i for i in issues if any(
        e["issue"]["number"] == i["number"] and e["event"] == "closed" and _in(_dt(e["created_at"]), p)
        for e in events) or _in(_dt(i.get("closed_at")), p)), key=lambda i: i["number"])
    fb.add("issues_created", "Задачи (issues), созданные за период", len(created),
           f"{R}/issues?q=is:issue+created:{p.start}..{p.end}",
           "GitHub REST /issues (без pull requests), created_at в границах периода (UTC+5)",
           unit="шт.", group="Задачи",
           items=[{"ref": f"#{i['number']}", "title": fb.safe_title("issue", i["number"], i["title"]),
                   "url": i["html_url"], "date": _fmt_date(_dt(i["created_at"]))} for i in created])
    fb.add("issues_closed", "Задачи, закрытые за период", len(closed),
           f"{R}/issues?q=is:issue+closed:{p.start}..{p.end}",
           "События closed из /issues/events и closed_at в границах периода", unit="шт.", group="Задачи",
           items=[{"ref": f"#{i['number']}", "title": fb.safe_title("issue", i["number"], i["title"]),
                   "url": i["html_url"], "date": _fmt_date(_dt(i["closed_at"])) if i.get("closed_at") else ""}
                  for i in closed])
    open_end = [i for i in issues if _issue_state_at(i, events, p.end_dt) == "open"]
    fb.add("issues_open_end", f"Открытые задачи на конец периода ({p.end:%d.%m.%Y})", len(open_end),
           f"{R}/issues", "Состояние восстановлено по событиям closed/reopened до конца периода",
           unit="шт.", group="Задачи",
           items=[{"ref": f"#{i['number']}", "title": fb.safe_title("issue", i["number"], i["title"]),
                   "url": i["html_url"]} for i in sorted(open_end, key=lambda i: i["number"])],
           reliability="восстановлено по истории событий")
    sec_open = [i for i in open_end if "security" in _labels_at(i, events, p.end_dt)]
    fb.add("security_open_end", "Открытые задачи с меткой security на конец периода", len(sec_open),
           f"{R}/issues?q=is:issue+label:security", "Метки восстановлены по событиям labeled/unlabeled",
           unit="шт.", group="Задачи",
           items=[{"ref": f"#{i['number']}", "title": fb.safe_title("issue", i["number"], i["title"]),
                   "url": i["html_url"]} for i in sec_open], reliability="восстановлено по истории событий")
    bug_all = [i for i in issues if any(lb["name"] == "bug" for lb in i.get("labels", []))]
    fb.add("bug_issues", "Задачи с меткой bug (за всё время)", len(bug_all), f"{R}/issues?q=label:bug",
           "Подсчёт задач с меткой bug", unit="шт.", group="Дефекты",
           note="Дефекты в GitHub меткой bug не оформлялись" if not bug_all else "")

    # В работе / заблокированные
    labels_repo = {lb["name"].lower() for lb in gh.load("labels")["data"]}
    status_events = [e for e in events if e["event"] == "project_v2_item_status_changed" and _in(_dt(e["created_at"]), p)]
    project = gh._read_cache("project_status")
    proj_note = ("Колонки «In Progress» и «Blocked» ведутся на доске GitHub Projects. Публичный REST API "
                 "показывает только факт смены статуса, но не его значение; история значений через API "
                 "недоступна, поэтому состояние на конец прошлого периода восстановить нельзя.")
    # Текущие статусы доски применимы только к периоду, который включает момент загрузки.
    proj_fresh = bool(project) and bool(project.get("data")) and _in(_dt(project["fetched_utc"]), p)
    if project and proj_fresh:
        inprog = [x for x in project["data"] if (x["status"] or "").lower() in ("in progress", "в работе")]
        blocked = [x for x in project["data"] if "block" in (x["status"] or "").lower() or "заблок" in (x["status"] or "").lower()]
        fb.add("in_progress", "Задачи в колонке «In Progress» (на момент загрузки)", len(inprog),
               f"{R}/projects", "GraphQL ProjectV2, поле Status", unit="шт.", group="Задачи",
               items=[{"ref": f"#{x['number']}"} for x in inprog], reliability="текущее состояние")
        fb.add("blocked", "Заблокированные задачи (на момент загрузки)", len(blocked), f"{R}/projects",
               "GraphQL ProjectV2, поле Status", unit="шт.", group="Задачи",
               items=[{"ref": f"#{x['number']}"} for x in blocked], reliability="текущее состояние")
    else:
        fb.add("in_progress", "Задачи в работе на конец периода", NO_DATA, f"{R}/projects",
               "Требуется значение колонки Status доски GitHub Projects", group="Задачи",
               reliability="невозможно восстановить", note=proj_note)
        has_blocked_label = any("block" in lb or "заблок" in lb for lb in labels_repo)
        fb.add("blocked", "Заблокированные задачи на конец периода", NO_DATA, f"{R}/labels",
               "Метки blocked в репозитории нет; статусы доски недоступны", group="Задачи",
               reliability="невозможно восстановить",
               note=("Метки «blocked» в репозитории нет. " if not has_blocked_label else "") + proj_note)
    fb.add("board_status_changes", "Изменения статуса карточек на доске GitHub Projects за период",
           len(status_events), f"{R}/issues/events", "События project_v2_item_status_changed",
           unit="событий", group="Задачи",
           items=[{"ref": f"#{e['issue']['number']}", "date": _fmt_date(_dt(e['created_at']))} for e in status_events],
           note="Значение нового статуса в публичном API не передаётся")

    # ----------------------------------------------------------- pull requests
    pr_opened = [x for x in pulls if _in(_dt(x["created_at"]), p)]
    pr_merged = [x for x in pulls if _in(_dt(x.get("merged_at")), p)]
    pr_open_end = [x for x in pulls if _dt(x["created_at"]) < p.end_dt and not (
        (_dt(x.get("closed_at")) and _dt(x["closed_at"]) < p.end_dt))]
    def _pr_items(lst):
        return [{"ref": f"PR #{x['number']}", "title": fb.safe_title("pr", x["number"], x["title"]),
                 "url": x["html_url"]} for x in sorted(lst, key=lambda x: x["number"])]
    fb.add("pr_opened", "Pull requests, открытые за период", len(pr_opened), f"{R}/pulls?q=is:pr+created:{p.start}..{p.end}",
           "GitHub REST /pulls, created_at", unit="шт.", group="Pull requests", items=_pr_items(pr_opened))
    fb.add("pr_merged", "Pull requests, слитые (merged) за период", len(pr_merged), f"{R}/pulls?q=is:pr+is:merged",
           "GitHub REST /pulls, merged_at", unit="шт.", group="Pull requests", items=_pr_items(pr_merged))
    fb.add("pr_open_end", "Открытые pull requests на конец периода", len(pr_open_end), f"{R}/pulls",
           "created_at < конца периода и не закрыт до конца периода", unit="шт.", group="Pull requests",
           items=_pr_items(pr_open_end))

    # ------------------------------------------------------------------- CI
    p_runs = [r for r in runs if _in(_dt(r["created_at"]), p)]
    ok = [r for r in p_runs if r["conclusion"] == "success"]
    bad = [r for r in p_runs if r["conclusion"] == "failure"]
    done = [r for r in p_runs if r.get("status") == "completed"]
    running = len(p_runs) - len(done)
    fb.add("ci_runs", "Запуски GitHub Actions за период", len(p_runs), f"{R}/actions",
           "GitHub REST /actions/runs, created_at", unit="шт.", group="CI/CD",
           note=f"Из них не завершены на момент загрузки: {running}" if running else "")
    fb.add("ci_success", "Успешные запуски GitHub Actions", len(ok), f"{R}/actions?query=is:success",
           "conclusion = success", unit="шт.", group="CI/CD")
    fb.add("ci_failure", "Неуспешные запуски GitHub Actions", len(bad), f"{R}/actions?query=is:failure",
           "conclusion = failure", unit="шт.", group="CI/CD",
           items=[{"ref": f"run {r['id']}", "title": r["name"], "url": r["html_url"],
                   "date": _fmt_date(_dt(r['created_at']))} for r in bad])
    fb.add("ci_success_rate", "Доля успешных запусков GitHub Actions",
           round(100 * len(ok) / len(done), 1) if done else NO_DATA, f"{R}/actions",
           "успешные / все завершённые × 100", unit="%", group="CI/CD")
    by_wf = Counter((r["name"], run_outcome(r)) for r in p_runs)
    wf_items = [{"ref": name, "title": f"{concl}: {n}"} for (name, concl), n in sorted(by_wf.items())]
    cicd = [r for r in p_runs if r["name"] == "PetHome CI/CD"]
    cicd_bad = [r for r in cicd if r["conclusion"] == "failure"]
    fb.add("cicd_pipeline", "Запуски основного конвейера «PetHome CI/CD» (тесты + сборка)", len(cicd),
           f"{R}/actions/workflows/ci.yml", "name = PetHome CI/CD", unit="шт.", group="CI/CD", items=wf_items,
           note=f"из них неуспешных: {len(cicd_bad)}")

    # --------------------------------------------------------- развёртывания
    gh_deps = deployments["data"]
    commits = gh.main_commits(p.start_dt, p.end_dt)
    statuses = gh.commit_statuses([c["sha"] for c in commits])
    vercel_ok = []
    unknown = [c["short"] for c in commits if not statuses[c["sha"]].get("data")]
    for c in commits:
        st = statuses[c["sha"]].get("data") or {}
        for s in st.get("statuses", []):
            if s["context"].lower().startswith("vercel") and s["state"] == "success":
                vercel_ok.append({"ref": c["short"], "title": fb.safe_title("commit", 0, c["subject"]),
                                  "url": c["url"], "date": _fmt_date(_dt(c["committed"]))})
                break
    fb.add("deployments_github", "Записи GitHub Deployments API за период",
           len([d for d in gh_deps if _in(_dt(d["created_at"]), p)]), f"{R}/deployments",
           "GitHub REST /deployments", unit="шт.", group="Развёртывания",
           note="Vercel не создаёт записи Deployments в этом репозитории" if not gh_deps else "")
    fb.add("deployments_vercel", "Production-развёртывания Vercel (успешный статус на коммите main)",
           NO_DATA if unknown else len(vercel_ok), f"{R}/commits/main",
           "Коммиты первой линии main + статус контекста Vercel = success",
           unit="" if unknown else "шт.", group="Развёртывания", items=vercel_ok,
           note=(f"Статус не получен для коммитов {', '.join(unknown)} (лимит GitHub API) — повторите сбор"
                 if unknown else ""))
    fb.add("main_commits", "Коммиты в ветку main за период (первая линия)", len(commits), f"{R}/commits/main",
           "git log --first-parent origin/main", unit="шт.", group="Развёртывания")
    all_c = gh.all_commits(p.start_dt, p.end_dt)
    fb.add("all_commits", "Коммиты во всех ветках за период", len(all_c), f"{R}/branches",
           "git log --all", unit="шт.", group="Развёртывания")

    # ------------------------------------------------------------------ тесты
    sha_end = gh.last_main_commit_before(p.end_dt)
    test_res = None
    if sha_end and run_tests:
        test_res = run_tests_at(sha_end)
    if test_res and test_res["total"]:
        src = f"{R}/tree/{sha_end}/tests"
        fb.add("tests_total", f"Автотесты PetHome на состоянии main {sha_end[:7]} (конец периода)",
               test_res["total"], src, test_res["method"], unit="шт.", group="Тестирование",
               items=[{"ref": c["name"], "title": c["status"]} for c in test_res["cases"]])
        fb.add("tests_passed", "Успешные автотесты", test_res["passed"], src, "pytest, статус passed",
               unit="шт.", group="Тестирование")
        fb.add("tests_failed", "Неуспешные автотесты (failed + error)", test_res["failed"] + test_res["errors"],
               src, "pytest, статусы failed/error", unit="шт.", group="Тестирование")
        fb.add("tests_pass_rate", "Доля успешных автотестов",
               round(100 * test_res["passed"] / test_res["total"], 1), src, "passed / total × 100",
               unit="%", group="Тестирование")
    else:
        fb.add("tests_total", "Автотесты PetHome на конец периода", NO_DATA if not sha_end else 0,
               f"{R}/tree/{sha_end}/tests" if sha_end else R, "pytest на коммите main", group="Тестирование",
               note="Папки tests на этом коммите нет или тесты не найдены")

    # Ветки, где в периоде менялись тесты (отличаются от main): прогоняем их тоже.
    branch_runs = []
    if run_tests and sha_end:
        for br in gh.branches_with_commits(p.start_dt, p.end_dt):
            if br["name"] == "main":
                continue
            if gh.tests_differ(sha_end, br["sha"]):
                tr = run_tests_at(br["sha"])
                branch_runs.append({"branch": br["name"], "sha": br["sha"], **{k: tr[k] for k in (
                    "total", "passed", "failed", "errors", "exit_code")}})
    for b in branch_runs:
        fb.add(f"tests_branch_{b['branch']}",
               f"Автотесты на ветке {b['branch']} (последний коммит периода {b['sha'][:7]})",
               f"{b['passed']} успешных из {b['total']}", f"{R}/tree/{b['sha']}/tests",
               "pytest tests на коммите ветки (локальный worktree)", group="Тестирование",
               note=f"неуспешных: {b['failed'] + b['errors']}; этот коммит не входит в main на конец периода"
               if not gh.is_merged_before(b["sha"], p.end_dt) else
               f"неуспешных: {b['failed'] + b['errors']}")

    # ------------------------------------------------------- качество ИИ (ЛЗ 12)
    rec = local.recommender_eval()
    rec_date = _dt(rec["date"])
    if _in(rec_date, p):
        best = max((v for v in rec["variants"] if v["key"] != "A"), key=lambda v: v["macro_f1"])
        base = next(v for v in rec["variants"] if v["key"] == "A")
        fb.add("ai_eval_runs", "Замеры качества ИИ-подбора (ЛЗ 12) за период", 1, rec["source"],
               f"Прогон {rec['run_id']}, {rec['n_scenarios']} сценариев, эталон v2", unit="шт.", group="Качество ИИ")
        fb.add("ai_best_f1", f"Лучший ИИ-вариант по macro F1: {best['name']}", round(best["macro_f1"], 3),
               rec["source"], "metrics.json → results → macro_f1", group="Качество ИИ")
        fb.add("ai_baseline_f1", "Macro F1 базового варианта без ИИ (правила)", round(base["macro_f1"], 3),
               rec["source"], "metrics.json → results.A.macro_f1", group="Качество ИИ")
        fb.add("ai_violations", f"Нарушения ограничений в рекомендациях ({best['name']})",
               f"{best['violations']} из {best['recommended_items']}", rec["source"],
               "violations / recommended_items", group="Качество ИИ")
        adr = "evals/../docs/lab12/06-adr-002.md"
        fb.add("ai_decision", "Решение по ИИ-подбору (ADR-002)", "Отложено: критерий приёмки не выполнен",
               f"{R}/blob/lab12-ai-recommender/docs/lab12/06-adr-002.md", "Статус из ADR-002", group="Качество ИИ")
        del adr
    else:
        fb.add("ai_eval_runs", "Замеры качества ИИ за период", 0, rec["source"],
               "Даты прогонов evals вне периода", unit="шт.", group="Качество ИИ")

    # ------------------------------------------------------------ дефекты UAT
    uat = local.uat_defects()
    if uat["as_of"] > p.end.isoformat():
        fb.add("uat_defects_open", "Открытые дефекты в трекере ЛЗ 11 (defect_tracker.csv)", NO_DATA, uat["source"],
               "Файл трекера создан после окончания периода", group="Дефекты",
               reliability="невозможно восстановить",
               note=f"Трекер создан {uat['as_of']}, после окончания периода; состояние на конец периода неизвестно")
    else:
        open_uat = [d for d in uat["rows"] if d.get("Статус", "").lower() not in ("закрыт", "закрыто", "исправлен")]
        fb.add("uat_defects_open", "Открытые дефекты в трекере ЛЗ 11 (defect_tracker.csv)", len(open_uat), uat["source"],
               "Строки со статусом, отличным от «закрыт»", unit="шт.", group="Дефекты",
               items=[{"ref": d["ID"], "title": f"{d['Описание']} · {d['Приоритет']} · {d['Статус']} · владелец: {d['Владелец']}"}
                      for d in open_uat], reliability=f"состояние файла на {uat['as_of']}",
               note="Трекер вне GitHub; дата изменения статуса не ведётся")
    inc = local.incident_actions()
    due = [r for r in inc["rows"] if p.start.isoformat() <= r["Срок"] <= p.end.isoformat()]
    fb.add("incident_actions_due", "Действия после инцидента со сроком в периоде (action_backlog.csv)", len(due),
           inc["source"], "Срок в границах периода", unit="шт.", group="Дефекты",
           items=[{"ref": r["ID"], "title": f"{r['Действие']} · срок {r['Срок']} · статус в файле: {r['Статус']}"} for r in due],
           reliability=f"статусы — по состоянию файла на {inc['as_of']}")

    return {
        "period": p.as_dict(),
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "github_fetched_utc": fetched,
        "repo": R,
        "facts": fb.facts,
        "injection_hits": fb.injection_hits,
        "tests": test_res,
    }


def facts_for_model(fact_doc: dict) -> str:
    """Компактный JSON для промпта: только id, показатель, значение, перечни и пометки.

    Ссылки и методы остаются в приложении для проверки — модели они не нужны.
    """
    slim = []
    for f in fact_doc["facts"]:
        d = {"id": f["id"], "показатель": f["label"], "значение": f["value"]}
        if f["unit"]:
            d["ед"] = f["unit"]
        if f["items"] and len(f["items"]) <= 12:
            d["перечень"] = [" ".join(x for x in (it.get("ref", ""), it.get("title", ""), it.get("date", "")) if x)
                             for it in f["items"]]
        if f["reliability"] != "точно":
            d["достоверность"] = f["reliability"]
        if f["note"]:
            d["примечание"] = f["note"]
        slim.append(d)
    return json.dumps({"период": fact_doc["period"]["title"], "факты": slim}, ensure_ascii=False, indent=1)
