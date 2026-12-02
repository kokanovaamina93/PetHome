"""Чтение существующих артефактов качества PetHome (ЛЗ 11, ЛЗ 12).

Источники:
* репозиторий (ветка lab12-ai-recommender): evals/results/... — замер ИИ-подбора;
* снимки локальных файлов в data/sources/ (с SHA-256 в SHA256SUMS):
  - lz11_defect_tracker.csv, lz11_incident_action_backlog.csv, lz11_k6_comparison.md (ЛЗ 11);
  - lz12_triage_results.json (ранний замер сортировки заявок, ЛЗ 12).
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
from collections import Counter

from .. import config
from .github import REPO_DIR

LAB12_BRANCH = "origin/lab12-ai-recommender"
LAB12_RUN = "2026-11-24_231857_openai_gpt-oss-20b"
VARIANT_NAMES = {
    "A": "A. Правила (baseline)",
    "B": "B. Zero-shot",
    "C": "C. Few-shot",
    "D": "D. Few-shot + отказ",
    "D2": "D2. Отказ v2",
    "D3": "D3. Отказ v3 + ранжирование правилами",
}
CLASS_NAMES = {"suitable": "Подходит", "unsuitable": "Не подходит", "insufficient": "Недостаточно данных"}


def _git_show(path: str, ref: str = LAB12_BRANCH) -> str:
    return subprocess.run(["git", "show", f"{ref}:{path}"], cwd=REPO_DIR, check=True,
                          capture_output=True, text=True).stdout


def _git_file_date(path: str, ref: str = LAB12_BRANCH) -> str:
    return subprocess.run(["git", "log", "-1", "--format=%cI", ref, "--", path], cwd=REPO_DIR,
                          check=True, capture_output=True, text=True).stdout.strip()


def _blob_url(path: str) -> str:
    return f"{config.REPO_URL}/blob/lab12-ai-recommender/{path}"


def recommender_eval(gold: str = "gold_v2") -> dict:
    """Метрики ИИ-подбора питомца (ЛЗ 12) на эталоне v2 (согласованная разметка двух участниц)."""
    folder = f"evals/results/{LAB12_RUN}" + ("__gold_v2" if gold == "gold_v2" else "")
    path = f"{folder}/metrics.json"
    m = json.loads(_git_show(path))
    variants = []
    for key, r in m["results"].items():
        variants.append({
            "key": key, "name": VARIANT_NAMES.get(key, key),
            "accuracy": r["accuracy"], "macro_precision": r["macro_precision"],
            "macro_recall": r["macro_recall"], "macro_f1": r["macro_f1"],
            "per_class": {CLASS_NAMES.get(c, c): v for c, v in r["per_class"].items()},
            "confusion": {CLASS_NAMES.get(c, c): {CLASS_NAMES.get(k, k): n for k, n in row.items()}
                          for c, row in r["confusion"].items()},
            "violations": r.get("violations"), "recommended_items": r.get("recommended_items"),
            "violation_rate": r.get("violation_rate"), "ndcg_at_5": r.get("ndcg_at_5"),
            "latency_mean_s": r.get("latency_mean_s"),
        })
    meta = m["meta"]
    return {
        "title": "ИИ-подбор питомца (ЛЗ 12): классификация пар «запрос — животное»",
        "run_id": meta["run_id"], "model": meta["model"], "prompt_version": meta["prompt_version"],
        "date": meta["started_utc"], "n_scenarios": meta["n_scenarios"], "gold": m["gold"],
        "committed": _git_file_date(path), "variants": variants,
        "classes": list(CLASS_NAMES.values()),
        "source": _blob_url(path),
        "note": "Эталон v2 — согласованная разметка двух участниц (согласие 46,9 %, kappa 0,186 по данным ЛЗ 12).",
    }


def recommender_errors(gold: str = "gold_v2") -> dict:
    folder = f"evals/results/{LAB12_RUN}" + ("__gold_v2" if gold == "gold_v2" else "")
    path = f"{folder}/errors.csv"
    rows = list(csv.DictReader(io.StringIO(_git_show(path).lstrip("﻿"))))
    types: Counter = Counter()
    by_variant: dict[str, Counter] = {}
    for r in rows:
        for t in [t.strip() for t in (r.get("error_type") or "").split(";") if t.strip()]:
            types[t] += 1
            by_variant.setdefault(r["variant"], Counter())[t] += 1
    return {"rows": rows, "n_rows": len(rows), "types": dict(types.most_common()),
            "by_variant": {k: dict(v) for k, v in by_variant.items()},
            "source": _blob_url(path), "committed": _git_file_date(path)}


def recommender_error_analysis() -> dict:
    path = "evals/error_analysis.json"
    d = json.loads(_git_show(path))
    return {"intro": d.get("intro"), "cases": d.get("cases", []), "source": _blob_url(path),
            "committed": _git_file_date(path)}


def triage_eval() -> dict:
    """Ранний замер сортировки заявок (qwen2.5:3b, 48 примеров, метки — черновые)."""
    p = config.SOURCES / "lz12_triage_results.json"
    d = json.loads(p.read_text("utf-8"))
    names = {"rules": "Правила", "zero-shot": "Zero-shot", "few-shot": "Few-shot",
             "few-shot+refusal": "Few-shot + отказ", "hybrid (сайт)": "Гибрид (сайт)"}
    variants = []
    for k, r in d["approaches"].items():
        pc = r.get("per_class", {})
        mp = sum(v["precision"] for v in pc.values()) / len(pc) if pc else None
        mr = sum(v["recall"] for v in pc.values()) / len(pc) if pc else None
        variants.append({"key": k, "name": names.get(k, k), "accuracy": r.get("accuracy"),
                         "macro_precision": mp, "macro_recall": mr, "macro_f1": r.get("macro_f1"),
                         "per_class": pc, "confusion": r.get("confusion"), "coverage": r.get("coverage")})
    return {"title": "Сортировка заявок (ЛЗ 12, ранний вариант): классы ready / question / visit / risk",
            "date": d["meta"]["date"], "model": d["meta"]["model"], "n": d["meta"]["n_examples"],
            "label_source": d["meta"].get("label_source"), "variants": variants,
            "classes": ["ready", "question", "visit", "risk"],
            "source": "data/sources/lz12_triage_results.json (копия ~/Desktop/PetHome 3/evals/results.json)",
            "note": "Метки черновые (label_source = draft), вторая разметка не проводилась — метрики предварительные."}


def _read_csv(name: str) -> list[dict]:
    p = config.SOURCES / name
    return list(csv.DictReader(io.StringIO(p.read_text("utf-8-sig"))))


def uat_defects() -> dict:
    rows = _read_csv("lz11_defect_tracker.csv")
    return {"rows": rows, "source": "data/sources/lz11_defect_tracker.csv (копия ~/Desktop/PetHome_LZ11_Test/docs/uat/defect_tracker.csv)",
            "as_of": "2026-11-18"}


def incident_actions() -> dict:
    rows = _read_csv("lz11_incident_action_backlog.csv")
    return {"rows": rows,
            "source": "data/sources/lz11_incident_action_backlog.csv (копия ~/Desktop/PetHome_LZ11_Test/docs/incidents/action_backlog.csv)",
            "as_of": "2026-11-18"}


def load_tests_k6() -> dict:
    return {"source": "data/sources/lz11_k6_comparison.md",
            "text": (config.SOURCES / "lz11_k6_comparison.md").read_text("utf-8")}
