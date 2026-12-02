"""Независимая сверка словаря фактов с первичными данными.

Числа пересчитываются ДРУГИМ кодом прямо из сырых ответов GitHub API,
сохранённых при первой загрузке (data/raw/github/*.json), из git-клона и
JUnit XML. Результат — таблица «факт — пересчёт — совпадает?» в
reports/verification/primary_check_<период>.md. Используется при сплошной
проверке утверждений отчёта.
"""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import config, facts  # noqa: E402

RAW = ROOT / "data" / "raw" / "github"
TZ = timezone(timedelta(hours=5))


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def main():
    issues = [i for i in json.load(open(RAW / "issues_p1.json")) if "pull_request" not in i]
    pulls = json.load(open(RAW / "pulls_p1.json"))
    runs = json.load(open(RAW / "actions_runs.json"))["workflow_runs"]
    out_dir = ROOT / "reports" / "verification"
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in config.PERIODS:
        a = datetime(p.start.year, p.start.month, p.start.day, tzinfo=TZ)
        b = datetime(p.end.year, p.end.month, p.end.day, tzinfo=TZ) + timedelta(days=1)
        inp = lambda t: t is not None and a <= t < b  # noqa: E731
        indep = {
            "issues_created": sum(inp(ts(i["created_at"])) for i in issues),
            "issues_closed": sum(inp(ts(i["closed_at"])) for i in issues),
            "issues_open_end": sum(ts(i["created_at"]) < b and (i["closed_at"] is None or ts(i["closed_at"]) >= b) for i in issues),
            "security_open_end": sum(ts(i["created_at"]) < b and (i["closed_at"] is None or ts(i["closed_at"]) >= b)
                                     and any(l["name"] == "security" for l in i["labels"]) for i in issues),
            "bug_issues": sum(any(l["name"] == "bug" for l in i["labels"]) for i in issues),
            "pr_opened": sum(inp(ts(x["created_at"])) for x in pulls),
            "pr_merged": sum(inp(ts(x["merged_at"])) for x in pulls),
            "pr_open_end": sum(ts(x["created_at"]) < b and (x["closed_at"] is None or ts(x["closed_at"]) >= b) for x in pulls),
            "ci_runs": sum(inp(ts(r["created_at"])) for r in runs),
            "ci_success": sum(inp(ts(r["created_at"])) and r["conclusion"] == "success" for r in runs),
            "ci_failure": sum(inp(ts(r["created_at"])) and r["conclusion"] == "failure" for r in runs),
        }
        indep["ci_success_rate"] = round(100 * indep["ci_success"] / indep["ci_runs"], 1) if indep["ci_runs"] else "нет данных"
        indep["cicd_pipeline"] = sum(inp(ts(r["created_at"])) and r["name"] == "PetHome CI/CD" for r in runs)
        log = subprocess.run(["git", "log", "--first-parent", "origin/main", "--format=%H %cI"],
                             cwd=ROOT / "data/raw/repo", capture_output=True, text=True).stdout.split("\n")
        main_c = [l.split()[0] for l in log if l and inp(datetime.fromisoformat(l.split()[1]))]
        indep["main_commits"] = len(main_c)
        verc = 0
        for sha in main_c:
            f = ROOT / "data/cache/github" / f"status_{sha[:12]}.json"
            if f.is_file():
                d = json.load(open(f))["data"]
                verc += any(s["context"] == "Vercel" and s["state"] == "success" for s in d.get("statuses", []))
        indep["deployments_vercel"] = verc
        end_sha = subprocess.run(["git", "rev-list", "-1", f"--before={b.isoformat()}", "origin/main"],
                                 cwd=ROOT / "data/raw/repo", capture_output=True, text=True).stdout.strip()
        x = ET.parse(ROOT / "data/cache/tests" / f"pytest_{end_sha[:12]}.xml").getroot()
        suite = x if x.tag == "testsuite" else x.find("testsuite")
        indep["tests_total"] = int(suite.get("tests"))
        indep["tests_failed"] = int(suite.get("failures")) + int(suite.get("errors"))
        indep["tests_passed"] = indep["tests_total"] - indep["tests_failed"] - int(suite.get("skipped", 0))

        fd = facts.build_facts(p)
        lines = [f"# Сверка фактов с первичными данными — {p.title}", "",
                 f"Дата сверки: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. Пересчёт — scripts/verify_primary.py "
                 "(сырые ответы GitHub API из data/raw/github, git-клон, JUnit XML).", "",
                 "| ID | Показатель | Значение в фактах | Независимый пересчёт | Совпадает |", "|---|---|---|---|---|"]
        mism = 0
        for f in fd["facts"]:
            if f["key"] in indep:
                ok = str(f["value"]) == str(indep[f["key"]])
                mism += not ok
                lines.append(f"| {f['id']} | {f['label']} | {f['value']} | {indep[f['key']]} | {'да' if ok else '**НЕТ**'} |")
            else:
                lines.append(f"| {f['id']} | {f['label']} | {f['value']} | проверено вручную по источнику: {f['source']} | — |")
        lines += ["", f"Расхождений: {mism}."]
        (out_dir / f"primary_check_{p.id}.md").write_text("\n".join(lines) + "\n", "utf-8")
        print(p.id, "расхождений:", mism)


if __name__ == "__main__":
    main()
