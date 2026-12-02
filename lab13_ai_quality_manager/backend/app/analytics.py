"""Агрегаты для страниц Overview, Sprint Analysis, Quality Metrics и Defect Analysis.

Только расчёт по сохранённым данным: GitHub-кэш, клон репозитория, результаты pytest, файлы ЛЗ 11/12.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import date, datetime, timedelta

from . import config, facts
from .collector import github as gh
from .collector import local
from .facts import _dt, _issue_state_at


def _weeks(start: date, end: date):
    d = start - timedelta(days=start.weekday())
    while d <= end:
        yield d, d + timedelta(days=6)
        d += timedelta(days=7)


def weekly_series() -> list[dict]:
    issues = [i for i in gh.load("issues")["data"] if "pull_request" not in i]
    events = gh.load("issue_events")["data"]
    runs = gh.load("actions_runs")["data"]
    pulls = gh.load("pulls")["data"]
    out = []
    for ws, we in _weeks(date(2026, 9, 14), config.PERIODS[-1].end):
        p = config.Period("w", "", ws, we, "")
        wr = [r for r in runs if facts._in(_dt(r["created_at"]), p)]
        out.append({
            "week": f"{ws:%d.%m}",
            "week_start": ws.isoformat(),
            "issues_created": sum(facts._in(_dt(i["created_at"]), p) for i in issues),
            "issues_closed": sum(facts._in(_dt(i.get("closed_at")), p) for i in issues),
            "open_at_end": sum(_issue_state_at(i, events, p.end_dt) == "open" for i in issues),
            "prs_merged": sum(facts._in(_dt(x.get("merged_at")), p) for x in pulls),
            "ci_success": sum(r["conclusion"] == "success" for r in wr),
            "ci_failure": sum(r["conclusion"] == "failure" for r in wr),
            "ci_rate": (round(100 * sum(r["conclusion"] == "success" for r in wr)
                             / sum(r.get("status") == "completed" for r in wr), 1)
                        if any(r.get("status") == "completed" for r in wr) else None),
        })
    return out


def overview() -> dict:
    issues = [i for i in gh.load("issues")["data"] if "pull_request" not in i]
    runs = gh.load("actions_runs")["data"]
    tests = {}
    for p in config.PERIODS:
        sha = gh.last_main_commit_before(p.end_dt)
        f = config.CACHE / "tests" / f"pytest_{sha[:12]}.json"
        if f.is_file():
            t = json.loads(f.read_text("utf-8"))
            tests[p.id] = {k: t[k] for k in ("sha", "total", "passed", "failed", "errors", "skipped", "source")}
    branch_tests = []
    for f in sorted((config.CACHE / "tests").glob("pytest_*.json")):
        t = json.loads(f.read_text("utf-8"))
        branch_tests.append({k: t[k] for k in ("sha", "total", "passed", "failed", "errors", "ran_utc")})
    uat = local.uat_defects()["rows"]
    sec_open = [i for i in issues if i["state"] == "open" and any(lb["name"] == "security" for lb in i["labels"])]
    return {
        "repo": config.REPO_URL,
        "fetched_utc": gh.load("issues")["fetched_utc"],
        "issues_total": len(issues),
        "issues_open": sum(i["state"] == "open" for i in issues),
        "issues_closed": sum(i["state"] == "closed" for i in issues),
        "security_open": len(sec_open),
        "bug_issues": sum(any(lb["name"] == "bug" for lb in i["labels"]) for i in issues),
        "uat_defects_open": len(uat),
        "ci_runs": len(runs),
        "ci_success": sum(r["conclusion"] == "success" for r in runs),
        "ci_failure": sum(r["conclusion"] == "failure" for r in runs),
        "tests_by_period": tests,
        "test_runs": branch_tests,
        "weekly": weekly_series(),
        "periods": [p.as_dict() for p in config.PERIODS],
    }


def sprint_compare() -> dict:
    docs = {p.id: facts.build_facts(p) for p in config.PERIODS}
    keys: list[str] = []
    for d in docs.values():
        for f in d["facts"]:
            if f["key"] not in keys:
                keys.append(f["key"])
    rows = []
    for k in keys:
        row = {"key": k}
        for pid, d in docs.items():
            f = next((x for x in d["facts"] if x["key"] == k), None)
            row[pid] = f
            if f:
                row["label"] = row.get("label") or f["label"]
                row["group"] = f["group"]
        rows.append(row)
    return {"periods": [p.as_dict() for p in config.PERIODS], "rows": rows,
            "notes": [config.PERIOD_NOTE,
                      "Состояние задач на конец периода восстановлено по событиям closed/reopened GitHub.",
                      "Значения колонок доски (In Progress, Blocked) для прошлых периодов недоступны — «нет данных»."]}


def quality() -> dict:
    rec = local.recommender_eval()
    tri = local.triage_eval()
    # доля успешных тестов — по всем прогонам pytest
    test_runs = []
    for f in sorted((config.CACHE / "tests").glob("pytest_*.json")):
        t = json.loads(f.read_text("utf-8"))
        test_runs.append({"sha": t["sha"][:7], "total": t["total"], "passed": t["passed"],
                          "rate": round(100 * t["passed"] / t["total"], 1) if t["total"] else None,
                          "source": t["source"]})
    return {"recommender": rec, "triage": tri, "tests": test_runs,
            "not_applicable": [
                {"metric": "Accuracy / Precision / Recall / F1 для отчёта PM",
                 "reason": "Нет эталонной разметки утверждений отчёта как классов; качество отчёта измеряется долей ошибок в журнале проверки."},
                {"metric": "Покрытие кода тестами",
                 "reason": "Отчёт о покрытии в main не сохраняется; порог 50 % задан только в ветке feature/lab10-ci-dora (PR #38 открыт)."},
            ]}


def defects() -> dict:
    errs = local.recommender_errors()
    ea = local.recommender_error_analysis()
    uat = local.uat_defects()
    inc = local.incident_actions()
    runs = gh.load("actions_runs")["data"]
    failed = [r for r in runs if r["conclusion"] == "failure"]
    by_wf = Counter(r["name"] for r in failed)
    issues = [i for i in gh.load("issues")["data"] if "pull_request" not in i]
    sec = [i for i in issues if any(lb["name"] == "security" for lb in i["labels"])]
    inc_issues = [i for i in issues if i["title"].startswith("[INC")]
    registry = []
    for d in uat["rows"]:
        registry.append({"id": d["ID"], "category": "Производительность (UAT/нагрузка)", "title": d["Описание"],
                         "severity": d["Приоритет"], "status": d["Статус"], "cause": "не установлена (статус «Требует анализа»)",
                         "source": uat["source"]})
    for i in sec:
        registry.append({"id": f"#{i['number']}", "category": "Безопасность (проверка)", "title": i["title"],
                         "severity": "не указана", "status": "открыта" if i["state"] == "open" else "закрыта",
                         "cause": "—", "source": i["html_url"]})
    for i in inc_issues:
        registry.append({"id": f"#{i['number']}", "category": "Инцидент: действие после разбора", "title": i["title"],
                         "severity": "не указана", "status": "открыта" if i["state"] == "open" else "закрыта",
                         "cause": "постмортем ЛЗ 11: 18.11.2026 API на Render вернул HTTP 503 (suspend-by-user), восстановлен за ~2 мин (data/sources/lz11_postmortem_render.md)", "source": i["html_url"]})
    for r in failed:
        registry.append({"id": f"run {r['id']}", "category": "Сбой CI (GitHub Actions)", "title": r["name"],
                         "severity": "не указана", "status": "failure", "cause": "не установлена: логи без токена недоступны",
                         "source": r["html_url"], "date": r["created_at"][:10]})
    return {
        "registry": registry,
        "ci_failures_by_workflow": dict(by_wf),
        "eval_error_types": errs["types"],
        "eval_error_by_variant": errs["by_variant"],
        "eval_errors_source": errs["source"],
        "eval_rows": errs["n_rows"],
        "confirmed_causes": ea["cases"],
        "confirmed_causes_source": ea["source"],
        "confirmed_intro": ea["intro"],
        "incident_actions": inc,
        "uat": uat,
    }
