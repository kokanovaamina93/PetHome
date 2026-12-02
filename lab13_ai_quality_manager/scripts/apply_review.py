"""Записывает результаты сплошной проверки утверждений в журнал (SQLite).

python scripts/apply_review.py docs/verification/review_V1.json

Файл проверки содержит вердикты только для утверждений с ошибками; остальные
утверждения раздела «Факты» проверяются автоматически по правилу: число/значение
в утверждении совпадает со значением указанного факта, а факт совпал с
независимым пересчётом (reports/verification/primary_check_*.md). Утверждения
раздела «Рекомендации» без замечаний отмечаются как верные явно в файле.
Подтверждение человеком ставится отдельно — в интерфейсе (Error Journal / AI Reports).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import claims as cl, db, service  # noqa: E402

CHECKER = "Claude (ИИ-ассистент) — сверка с GitHub API, git и файлами проекта; требует подтверждения человеком"


def main(path: str):
    review = json.loads(Path(path).read_text("utf-8"))
    version = review["prompt_version"]
    for rep in review["reports"]:
        r = db.one("SELECT id FROM reports WHERE experiment=1 AND prompt_version=? AND period_id=? ORDER BY id DESC",
                   (version, rep["period"]))
        rid = r["id"]
        full = service.report_full(rid)
        facts = {f["id"]: f for f in full["facts"]["facts"]}
        marked = {c["idx"]: c for c in rep["claims"]}
        for c in full["claims"]:
            m = marked.get(c["idx"])
            if m:
                assert c["text"].startswith(m["starts"]), f"{rep['period']} #{c['idx']}: текст не совпал: {c['text'][:60]}"
                verdict, et, actual, src, fix = m["verdict"], m.get("error_type"), m.get("actual"), m.get("source"), m.get("fix")
            else:
                # автоматическая сверка значения с фактом
                if not c["fact_ids"]:
                    raise SystemExit(f"{rep['period']} #{c['idx']} без ссылки и без ручного вердикта: {c['text'][:80]}")
                f = facts[c["fact_ids"][0]]
                val = str(f["value"])
                text_wo_ids = cl.ID_RE.sub("", c["text"])
                ok = val in text_wo_ids or val.replace(".", ",") in text_wo_ids or re.search(rf"\b{re.escape(val)}\b", text_wo_ids)
                if not ok:
                    raise SystemExit(f"{rep['period']} #{c['idx']}: значение {val} не найдено — нужен ручной вердикт")
                verdict, et, fix = "correct", None, None
                actual = f"Совпадает: {f['label']} = {f['value']} {f['unit']}".strip()
                src = f["source"]
            db.execute("""UPDATE claims SET verdict=?, error_type=?, actual=?, source=?, fix=?, checked_by=?, checked_at=?
                          WHERE id=?""", (verdict, et, actual, src, fix, CHECKER, db.now(), c["id"]))
        db.execute("DELETE FROM report_issues WHERE report_id=? AND checked_by<>'автопроверка'", (rid,))
        for iss in rep.get("report_issues", []):
            db.execute("""INSERT INTO report_issues(report_id, kind, error_type, description, actual, source, fix, checked_by)
                          VALUES(?,?,?,?,?,?,?,?)""", (rid, iss["kind"], iss["error_type"], iss["description"],
                                                       iss.get("actual"), iss.get("source"), iss.get("fix"), CHECKER))
        s = service.report_full(rid)["stats"]
        print(version, rep["period"], f"отчёт №{rid}:", s)


if __name__ == "__main__":
    main(sys.argv[1])
