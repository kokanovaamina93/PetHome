"""Еженедельный черновик отчёта о качестве PetHome (запуск из GitHub Actions или вручную).

python scripts/weekly_status.py                 # текущая неделя (пн — день запуска)
python scripts/weekly_status.py --period S2     # один из прошедших периодов
python scripts/weekly_status.py --prompt V1 --offline

Шаги: сбор данных GitHub → словарь фактов (числа считает Python) → фильтрация →
генерация текста в Ollama → автопометки → файлы в reports/ci/<дата>/ (md, docx, facts.json).
Черновик НЕ отправляется никуда автоматически: его проверяет ответственный (см. docs/).
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import config, db, exports, llm, service  # noqa: E402
from app.collector import github as gh  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="WEEK", help="WEEK, S1, S2")
    ap.add_argument("--prompt", default="V1", help="версия промпта (по итогам эксперимента V1)")
    ap.add_argument("--offline", action="store_true", help="не обращаться к GitHub, использовать кэш")
    ap.add_argument("--out", default=str(ROOT / "reports" / "ci"))
    a = ap.parse_args()

    db.init()
    st = llm.status()
    if not st["ok"] or not st["model_installed"]:
        print(f"Ollama недоступна или нет модели {config.OLLAMA_MODEL}: {st}", file=sys.stderr)
        return 2
    meta = gh.collect_all(offline=a.offline)
    errors = {k: v["error"] for k, v in meta["items"].items() if v.get("error")}
    print("Сбор GitHub:", json.dumps({k: v["count"] for k, v in meta["items"].items()}, ensure_ascii=False))
    if errors:
        print("Предупреждения сбора:", errors)

    period = service.get_period(a.period)
    rid = service.create_report(period, a.prompt, origin="schedule")
    r = service.report_full(rid)
    out = Path(a.out) / datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out.mkdir(parents=True, exist_ok=True)
    files = exports.save_report_files(rid, out)
    (out / f"facts_{period.id}.json").write_text(json.dumps(r["facts"], ensure_ascii=False, indent=1), "utf-8")
    flags = [{"idx": c["idx"], "text": c["text"], "flags": c["auto_flags"]} for c in r["claims"] if c["auto_flags"]]
    (out / "auto_flags.json").write_text(json.dumps({"report_issues": r["issues"], "claims": flags},
                                                    ensure_ascii=False, indent=1), "utf-8")
    meta = {"report_id": rid, "period": r["period"], "prompt_version": a.prompt,
            "model": r.get("model"), "model_digest": r.get("model_digest"), "ollama_version": st.get("version"),
            "temperature": config.LLM_TEMPERATURE, "seed": config.LLM_SEED,
            "gen_seconds": r.get("gen_seconds"), "word_count": r.get("word_count"),
            "status": r.get("status"), "created_at": r.get("created_at"),
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "stats": r.get("stats"), "auto_flagged_claims": len(flags),
            "collect_errors": errors, "files": [p.name for p in files]}
    (out / "report_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
    summary = (f"## Черновик отчёта PetHome: {period.title}\n\n"
               f"- Промпт {a.prompt}, модель {r['model']} ({r['model_digest']}), генерация {r['gen_seconds']} с, {r['word_count']} слов\n"
               f"- Утверждений: {r['stats']['claims']}, с автопометками: {len(flags)}\n"
               f"- Файлы: {', '.join(p.name for p in files)}\n\n"
               "**Статус: черновик, не проверен человеком.** Ответственный проверяет каждое утверждение "
               "по ссылкам в таблице фактов и утверждает отчёт в PetHome AI Quality Manager.\n")
    (out / "SUMMARY.md").write_text(summary, "utf-8")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
