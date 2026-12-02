"""Экспорт: отчёт в Word (python-docx), журнал ошибок и замеры времени в Excel (openpyxl)."""
from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import config, db, service

VERDICT_RU = {"pending": "не проверено", "correct": "верно", "semantic": "смысловая ошибка",
              "stylistic": "стилистическая ошибка"}


def _md_to_docx(doc: Document, text: str) -> None:
    for line in text.splitlines():
        s = line.rstrip()
        if not s:
            continue
        if s.startswith("## "):
            doc.add_heading(s[3:], level=2)
        elif s.startswith("# "):
            doc.add_heading(s[2:], level=1)
        elif re.match(r"^\s*[-*•]\s+", s):
            doc.add_paragraph(re.sub(r"^\s*[-*•]\s+", "", s).replace("**", ""), style="List Bullet")
        else:
            doc.add_paragraph(s.replace("**", ""))


def report_docx(rid: int, text_override: str | None = None) -> bytes:
    r = service.report_full(rid)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    doc.add_heading(f"PetHome — отчёт о качестве проекта", 0)
    p = doc.add_paragraph(f"{r['period']['title']} · промпт {r['prompt_version']} · отчёт №{r['id']}")
    p.runs[0].italic = True
    if r["status"] != "approved":
        w = doc.add_paragraph("ЧЕРНОВИК — НЕ ПРОВЕРЕН ЧЕЛОВЕКОМ")
        w.runs[0].bold = True
        w.runs[0].font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
    _md_to_docx(doc, text_override if text_override is not None else r["draft_text"])
    doc.add_heading("Факты и источники", level=2)
    t = doc.add_table(rows=1, cols=4)
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(("ID", "Показатель", "Значение", "Источник")):
        t.rows[0].cells[i].text = h
    for f in r["facts"]["facts"]:
        row = t.add_row().cells
        row[0].text = f["id"]
        row[1].text = f["label"]
        row[2].text = f"{f['value']} {f['unit']}".strip()
        row[3].text = f["source"]
        for c in row:
            for par in c.paragraphs:
                for run in par.runs:
                    run.font.size = Pt(8)
    doc.add_paragraph(r["facts"]["period"]["note"]).runs[0].font.size = Pt(9)
    d = doc.add_paragraph()
    run = d.add_run(r["disclosure"])
    run.italic = True
    run.font.size = Pt(9)
    d.alignment = WD_ALIGN_PARAGRAPH.LEFT
    bio = BytesIO()
    doc.save(bio)
    return bio.getvalue()


def _sheet(ws, headers: list[str], rows: list[list], widths: list[int] | None = None) -> None:
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F2937")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate(widths or [], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"


def journal_xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Журнал утверждений"
    rows = []
    for r in db.rows("SELECT * FROM reports ORDER BY id"):
        for c in db.rows("SELECT * FROM claims WHERE report_id=? ORDER BY idx", (r["id"],)):
            rows.append([r["id"], r["period_id"], r["prompt_version"], "да" if r["experiment"] else "нет", c["idx"],
                         c["section"], c["text"], c["fact_ids"], VERDICT_RU.get(c["verdict"], c["verdict"]),
                         c["error_type"] or "", c["actual"] or "", c["source"] or "", c["fix"] or "",
                         c["auto_flags"], c["checked_by"] or "", "да" if c["human_confirmed"] else "нет",
                         c["confirmed_by"] or ""])
    _sheet(ws, ["Отчёт", "Период", "Промпт", "Эксперимент", "№", "Раздел", "Утверждение модели", "ID фактов",
                "Вердикт", "Тип ошибки", "Как на самом деле", "Источник", "Исправление", "Автопометки",
                "Проверил", "Подтверждено человеком", "Кем подтверждено"],
           rows, [7, 8, 7, 9, 4, 12, 60, 12, 16, 22, 40, 40, 40, 30, 16, 10, 16])
    ws2 = wb.create_sheet("Ошибки уровня отчёта")
    rows2 = [[i["report_id"], r["period_id"], r["prompt_version"], "смысловая" if i["kind"] == "semantic" else "стилистическая",
              i["error_type"], i["description"] or "", i["actual"] or "", i["source"] or "", i["fix"] or "", i["checked_by"] or ""]
             for r in db.rows("SELECT * FROM reports ORDER BY id")
             for i in db.rows("SELECT * FROM report_issues WHERE report_id=?", (r["id"],))]
    _sheet(ws2, ["Отчёт", "Период", "Промпт", "Класс", "Тип", "Описание", "Как на самом деле", "Источник",
                 "Исправление", "Проверил"], rows2, [7, 8, 7, 14, 22, 50, 40, 40, 40, 16])
    ws3 = wb.create_sheet("Сравнение V1 и V2")
    cmp = service.compare_prompts()
    rows3 = []
    for v, d in sorted(cmp.items()):
        rows3.append([v, len(d["reports"]), d["claims"], d["semantic"], d["stylistic"], d["semantic_rate"],
                      d["stylistic_rate"], d["error_rate"], d["report_semantic"], d["report_stylistic"],
                      d["avg_words"], d["avg_gen_seconds"], d["pending"]])
    _sheet(ws3, ["Промпт", "Отчётов", "Утверждений", "Смысловых", "Стилистических", "Доля смысловых",
                 "Доля стилистических", "Доля ошибочных утверждений", "Ошибок уровня отчёта (смысл.)",
                 "Ошибок уровня отчёта (стил.)", "Слов в среднем", "Генерация, с (среднее)", "Не проверено"],
           rows3, [8, 9, 12, 11, 14, 12, 14, 16, 16, 16, 12, 14, 12])
    ws3.append([])
    ws3.append(["Методика: доля = утверждения с вердиктом «ошибка» / все утверждения отчётов эксперимента. "
                "Одно утверждение считается один раз (по главной ошибке). Ошибки уровня отчёта (объём, формат) считаются отдельно."])
    bio = BytesIO()
    wb.save(bio)
    return bio.getvalue()


def time_xlsx() -> bytes:
    s = service.savings()
    wb = Workbook()
    ws = wb.active
    ws.title = "Замеры"
    rows = [["ручной", m["label"], m["minutes"], m["entry_date"], m["note"]] for m in s["manual"]]
    rows += [["разработка", d["label"], d["minutes"], d["entry_date"], d["note"]] for d in s["dev"]]
    for r in db.rows("SELECT id, period_id, prompt_version, gen_seconds, review_seconds, fix_seconds, status FROM reports ORDER BY id"):
        rows.append([f"ИИ-отчёт №{r['id']}", f"{r['period_id']} {r['prompt_version']} ({r['status']})",
                     round((r["gen_seconds"] or 0) / 60, 2), "", f"проверка {round((r['review_seconds'] or 0) / 60, 1)} мин; "
                     f"правка {round((r['fix_seconds'] or 0) / 60, 1)} мин"])
    _sheet(ws, ["Вид", "Описание", "Минуты (для ИИ — генерация)", "Дата", "Примечание"], rows, [16, 40, 16, 12, 50])
    ws2 = wb.create_sheet("Расчёт")
    calc = [
        ["Среднее время ручной подготовки, мин", s.get("manual_avg_min")],
        ["Время генерации, мин (среднее)", s.get("gen_min")],
        ["Время проверки, мин (среднее по утверждённым)", s.get("review_min")],
        ["Время правки, мин (среднее по утверждённым)", s.get("fix_min")],
        ["Итого с ИИ, мин", s.get("ai_total_min")],
        ["Чистая экономия на отчёт, мин", s.get("net_saving_min")],
        ["Экономия, %", s.get("saving_pct")],
        ["Разработка автоматизации, ч", s.get("dev_hours")],
        ["Окупаемость, отчётов", s.get("payback_reports")],
        ["Окупаемость, недель (1 отчёт в неделю)", s.get("payback_weeks")],
        ["Вывод", s.get("payback_note") or "; ".join(s.get("missing", []))],
    ]
    _sheet(ws2, ["Показатель", "Значение"], calc, [50, 60])
    bio = BytesIO()
    wb.save(bio)
    return bio.getvalue()


def save_report_files(rid: int, folder: Path | None = None) -> list[Path]:
    r = service.report_full(rid)
    folder = folder or (config.REPORTS_DIR / "generated")
    folder.mkdir(parents=True, exist_ok=True)
    base = folder / f"report_{rid:03d}_{r['period_id']}_{r['prompt_version']}"
    md = (f"# PetHome — отчёт о качестве: {r['period']['title']}\n\n"
          f"Промпт {r['prompt_version']} · модель {r['model']} ({r['model_digest']}) · "
          f"temperature {r['temperature']} · seed {r['seed']} · генерация {r['gen_seconds']} с · статус: {r['status']}\n\n"
          f"{r['draft_text']}\n\n---\n_{r['disclosure']}_\n")
    base.with_suffix(".md").write_text(md, "utf-8")
    base.with_suffix(".docx").write_bytes(report_docx(rid))
    return [base.with_suffix(".md"), base.with_suffix(".docx")]
