"""Запуск автотестов PetHome на состоянии ветки main на конец периода.

GitHub не отдаёт логи Actions без токена, поэтому результаты тестов
воспроизводятся: код на нужном коммите извлекается в отдельный worktree
и тесты запускаются pytest с JUnit XML. Исходный проект не изменяется.
"""
from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from .. import config
from .github import REPO_DIR

OUT = config.CACHE / "tests"
WT = config.CACHE / "worktrees"


def run_tests_at(sha: str, force: bool = False) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    out_json = OUT / f"pytest_{sha[:12]}.json"
    if out_json.is_file() and not force:
        return json.loads(out_json.read_text("utf-8"))
    wt = WT / sha[:12]
    if not wt.is_dir():
        WT.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "worktree", "add", "--detach", "-f", str(wt), sha], cwd=REPO_DIR,
                       check=True, capture_output=True)
    xml_path = OUT / f"pytest_{sha[:12]}.xml"
    started = datetime.now(timezone.utc)
    proc = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider",
                           f"--junitxml={xml_path}"], cwd=wt, capture_output=True, text=True, timeout=600)
    cases = []
    if xml_path.is_file():
        root = ET.parse(xml_path).getroot()
        for tc in root.iter("testcase"):
            status = "passed"
            msg = ""
            for tag in ("failure", "error", "skipped"):
                el = tc.find(tag)
                if el is not None:
                    status = {"failure": "failed", "error": "error", "skipped": "skipped"}[tag]
                    msg = (el.get("message") or "")[:300]
            cases.append({"name": tc.get("name"), "classname": tc.get("classname"),
                          "file": (tc.get("classname") or "").replace(".", "/") + ".py",
                          "time_s": float(tc.get("time") or 0), "status": status, "message": msg})
    res = {
        "sha": sha,
        "ran_utc": started.isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "exit_code": proc.returncode,
        "total": len(cases),
        "passed": sum(c["status"] == "passed" for c in cases),
        "failed": sum(c["status"] == "failed" for c in cases),
        "errors": sum(c["status"] == "error" for c in cases),
        "skipped": sum(c["status"] == "skipped" for c in cases),
        "cases": cases,
        "stdout_tail": proc.stdout[-1500:],
        "source": f"{config.REPO_URL}/tree/{sha}/tests",
        "method": "pytest tests на коммите main (локальный worktree), JUnit XML",
    }
    out_json.write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    return res
