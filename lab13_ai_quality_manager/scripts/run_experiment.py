"""Эксперимент ЛЗ 13: генерация отчётов за два прошедших периода одной версией промпта.

python scripts/run_experiment.py V1     # отчёты S1 и S2 с промптом V1
python scripts/run_experiment.py V2     # то же с V2 на тех же данных

Отчёты записываются в базу (experiment=1) и в reports/experiment/.
Параметры модели одинаковые для V1 и V2 (temperature 0.2, seed 42).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import config, db, exports, service  # noqa: E402

db.init()
version = (sys.argv[1] if len(sys.argv) > 1 else "V1").upper()
for p in config.PERIODS:
    rid = service.create_report(p, version, origin="experiment", experiment=True)
    files = exports.save_report_files(rid, ROOT / "reports" / "experiment")
    r = service.report_full(rid)
    print(f"{version} {p.id}: отчёт №{rid}, {r['gen_seconds']} с, {r['word_count']} слов, "
          f"{r['stats']['claims']} утверждений -> {files[0].name}")
