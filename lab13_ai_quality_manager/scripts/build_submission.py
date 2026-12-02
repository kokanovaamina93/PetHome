"""Тапсыруға арналған құжаттарды жинау (қазақ тілінде).

python scripts/build_submission.py

Нәтиже — Тапсыру/ қалтасы:
  ЛЗ13_PetHome_AI_Quality_Manager_есеп.docx   — тапсырманың 16 тармағы бойынша толық есеп
  ЛЗ13_Қателер_журналы.xlsx                    — барлық бекітулер журналы, V1/V2 салыстыру
  ЛЗ13_Уақыт_өлшемдері.xlsx                    — қолмен өлшеулер мен есептеу
  Есептер_V1/, Есептер_V2/                     — 2 кезеңнің 4 есебі (md, docx)
Барлық сандар базадан (data/quality_manager.db) және фактілер сөздігінен алынады.
"""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Cm, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import config, db, llm, service  # noqa: E402
from app.sanitize import FORBIDDEN_CATEGORIES  # noqa: E402

OUT = ROOT / "Тапсыру"
REPO = config.REPO_URL
KZ_VERDICT = {"correct": "дұрыс", "semantic": "мағыналық қате", "stylistic": "стилистикалық қате", "pending": "тексерілмеген"}
REJECTED = [
    ("Мерзімдерді бағалау (тапсырма қашан бітеді)", "Модель сенімді түрде қателеседі; PetHome-да тарихи еңбек өлшемдері жоқ (тапсырмаларда тек size: S/M/L), ал мерзім үшін жауапты — PM. Қате бағасы жоғары."),
    ("Кездесу хаттамасының черновигі", "Жобада кездесулердің жазбалары/транскриптері жоқ — автоматтандыруға дерек жоқ. Транскриптте дербес деректер мен пікірлер болады (тыйым салынған санат)."),
    ("Ілініп қалған тапсырмаларды анықтау", "GitHub Projects тақтасында сүзгімен шешіледі (Status + Updated); ИИ қажет емес — тапсырмада «досканың сүзгісімен шешілетін процесс» балл жоғалтатыны айтылған."),
    ("Backlog басымдығын анықтау", "Бұл — PM мен тапсырыс берушінің шешімі; модель басымдықтың негізін ойдан шығаруы мүмкін, нәтижені объективті тексеру қиын."),
    ("Асырап алушыларға жауаптарды автоматты жіберу", "Сауалнамалардағы дербес деректер модельге берілуге тыйым салынған; қате жауаптың бағасы жоғары (жануар мен адамның қауіпсіздігі)."),
    ("PR-ды автоматты ревью және тапсырмаларды жабу", "Қате бағасы жоғары (кодқа немесе тақтаға тікелей әсер); PetHome-да PR саны аз (кезеңде 1–8), қолмен ревью арзанырақ."),
]


# ------------------------------------------------------------------ helpers
def set_cell(cell, text, bold=False, size=9):
    cell.text = ""
    run = cell.paragraphs[0].add_run(str(text))
    run.bold = bold
    run.font.size = Pt(size)


def table(doc, headers, rows, widths=None, size=8.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        set_cell(t.rows[0].cells[i], h, bold=True, size=size)
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            set_cell(cells[i], "" if v is None else v, size=size)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def para(doc, text, bold=False, italic=False, size=11, color=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor(*color)
    return p


def bullets(doc, items):
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def mono(doc, text, size=8):
    for line in text.splitlines():
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line if line else " ")
        r.font.name = "Menlo"
        r.font.size = Pt(size)


def pct(x):
    return "—" if x is None else f"{100 * x:.1f} %".replace(".", ",")


def num(x, d=1):
    return "—" if x is None else (f"{x:.{d}f}".replace(".", ","))


# ------------------------------------------------------------------ data
def load():
    exp = db.rows("SELECT id FROM reports WHERE experiment=1 ORDER BY id")
    reports = [service.report_full(r["id"]) for r in exp]
    return {"reports": reports, "cmp": service.compare_prompts(), "sav": service.savings(),
            "ollama": llm.status(), "prompts": {v: llm.load_prompt(v) for v in ("V1", "V2")},
            "team": service.json_setting("team") or {}, "review": service.json_setting("review_status") or {}}


# ------------------------------------------------------------------ word
def build_docx(d):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2)
        s.top_margin = s.bottom_margin = Cm(1.8)

    reps = {(r["prompt_version"], r["period_id"]): r for r in d["reports"]}
    cmp, sav, oll = d["cmp"], d["sav"], d["ollama"]
    team, review = d["team"], d["review"]
    members = ", ".join(team.get("members", [])) or "______________________"
    revs = team.get("reviewers", {})
    rev_text = ", ".join(f"{n} ({v})" for v, n in revs.items()) or "______________________"
    be = sav.get("breakeven_review_fix_min")
    v1, v2 = cmp.get("V1", {}), cmp.get("V2", {})
    s1 = reps[("V1", "S1")]["facts"]
    s2 = reps[("V1", "S2")]["facts"]

    # титул
    doc.add_paragraph()
    para(doc, "№13 зертханалық жұмыс", bold=True, size=16).alignment = 1
    para(doc, "Жоба менеджерінің жеке ИИ-ассистенті", bold=True, size=18).alignment = 1
    para(doc, "PetHome AI Quality Manager — сапа туралы есепті дайындауды автоматтандыру", size=13).alignment = 1
    doc.add_paragraph()
    para(doc, f"Жоба: PetHome (жануарлар баспанасының веб-сайты), репозиторий {REPO}", size=11)
    para(doc, f"Орындаған: {members}" + (f", {team['group']} тобы" if team.get("group") else ""), size=11)
    para(doc, "Тексерген: ______________________", size=11)
    para(doc, f"Құжат жасалған күн: {datetime.now():%d.%m.%Y}. Барлық сандар скриптпен есептелген және data/quality_manager.db базасынан алынған.", italic=True, size=10)
    doc.add_page_break()

    # Қысқаша нәтиже
    doc.add_heading("Қысқаша нәтиже", 1)
    bullets(doc, [
        "Таңдалған процесс: жоба сапасы туралы апталық есептің черновигін GitHub деректері мен тест нәтижелерінен дайындау.",
        "Барлық сандарды Python есептейді (фактілер сөздігі F01…F32, әрқайсысында дереккөз бар); модель (Ollama, qwen2.5:3b, жергілікті) тек мәтін құрастырады.",
        f"Екі өткен кезеңде (02–15.11 және 16–29.11.2026) V1 және V2 промпттарымен 4 есеп жасалды; {v1.get('claims', 0) + v2.get('claims', 0)} бекіту ИИ-ассистентпен (Claude) алдын ала тексерілді; адамның әр бекітуді толық тәуелсіз тексеруі әлі аяқталмаған, есептер бекітілмеген.",
        f"V1: мағыналық қателер {v1.get('semantic')} / {v1.get('claims')} ({pct(v1.get('semantic_rate'))}); V2: {v2.get('semantic')} / {v2.get('claims')} ({pct(v2.get('semantic_rate'))}). "
        "Журнал бойынша түзетілген V2 көлемді қысқартты, бірақ мағыналық қателер көбейді — бұл адал теріс нәтиже.",
        "Уақыт үнемі: " + (f"таза үнем {num(sav.get('net_saving_min'))} мин/есеп ({num(sav.get('saving_pct'))} %)." if sav.get("net_saving_min") is not None
                         else (f"қолмен орташа {num(sav.get('manual_avg_min'))} мин, генерация {num(sav.get('gen_min'), 2)} мин; тексеру мен түзету уақыты өлшенбеген, "
                               f"сондықтан таза үнем есептелмеді. Үнем тек тексеру + түзету {num(be)} минуттан аз болғанда пайда болады (13-бөлім)."
                               if be is not None else "қолмен өлшеулер әлі енгізілмеген — есептеу 13-бөлімде өлшеулерден кейін толтырылады.")),
    ])

    # 1
    doc.add_heading("1. Процесті таңдау", 1)
    para(doc, "Таңдалған процесс — PetHome жобасының сапасы туралы есеп: тапсырмалар, pull request-тер, CI/CD нәтижелері, "
              "автотесттер, ақаулар және ИИ-функцияның сапа метрикалары. Адресат — жоба менеджері және курс оқытушысы.")
    table(doc, ["Критерий", "Бағалау", "Негіздеме (нақты деректер)"], [
        ["Жиілік", "Жоғары", "Апта сайын (жұма), курс бойы ≈ 15 есеп; GitHub-та 45 Actions іске қосылуы, 47 issue/PR"],
        ["Қол еңбегі", "Айтарлықтай", "GitHub Issues, Actions, Vercel статустары, ЛЗ 11 трекері, ЛЗ 12 метрикаларын қолмен ашып санау керек (3 қолмен өлшеу — 13-бөлім)"],
        ["Қате бағасы", "Төмен", "Черновик ішкі құжат, жіберер алдында адам тексереді; сандар скриптен"],
        ["Тексерудің жеңілдігі", "Жеңіл", "Әр фактіде GitHub сілтемесі бар; verify_primary.py тәуелсіз қайта есептейді"],
    ], [3.5, 2.5, 11])

    # 2
    doc.add_heading("2. Қабылданбаған кандидаттар", 1)
    table(doc, ["Процесс", "Неге автоматтандырылмады"], REJECTED, [5, 12])

    # 3
    doc.add_heading("3. Процесті қолмен өлшеу (кемінде 3 рет)", 1)
    man = sav["manual"]
    if man:
        table(doc, ["№", "Сипаттама", "Минут", "Күні", "Ескерту"],
              [[i + 1, m["label"].strip(), num(m["minutes"]), m["entry_date"], m["note"] or ""] for i, m in enumerate(man)], [1, 6, 2, 2.5, 5.5])
        para(doc, f"Орташа қолмен дайындау уақыты: {num(sav['manual_avg_min'])} мин (барлығы {num(sum(m['minutes'] for m in man))} мин).")
        para(doc, "Өлшеу әдісі: үш ретроспективті өлшеу секундомермен, автоматтандыру әзірленгеннен кейін бір орындаушы жүргізді. "
                  "GitHub-та Issues, Pull Requests және Actions күн бойынша сүзілді, көрсеткіштер қолмен саналды, тест нәтижелері мен инциденттер журналы тексерілді.", size=11)
        para(doc, "Шектеу: өлшеулер әзірлеуден кейін жүргізілгендіктен, орындаушы деректер көздерін алдын ала білді — қолмен уақыт нақтыдан аз болуы мүмкін "
                  "(яғни үнем бағасы консервативті). S1 және S2 — ретроспективті кезеңдер.", italic=True, size=10)
    if len(man) < 3:
        para(doc, f"Өлшеулер саны: {len(man)} / 3. Қолмен өлшеулерді орындаушы өзі жүргізеді және Time Savings бетіне енгізеді — "
                  "мәндер ойдан шығарылмайды. Енгізгеннен кейін `python scripts/build_submission.py` есепті қайта жинайды.",
             bold=True, color=(0xB0, 0x30, 0x30))

    # 4
    doc.add_heading("4. Шешімді жобалау: сандарды скрипт есептейді, модель тек мәтін жазады", 1)
    doc.add_picture(str(ROOT / "docs/img/architecture.png"), width=Cm(17))
    bullets(doc, [
        "collector/github.py — GitHub REST API (issues, pulls, issue events, Actions runs, deployments, commit statuses) + git клон және Wiki; жауаптар кэштеледі.",
        "collector/tests_runner.py — PetHome автотесттерін кезең соңындағы main коммитінде және ветка коммиттерінде pytest арқылы қайта іске қосу (git worktree; бастапқы жоба өзгермейді).",
        "facts.py — фактілер сөздігі: ID, көрсеткіш, мән, бірлік, дереккөз URL, есептеу әдісі, сенімділік белгісі.",
        "sanitize.py — құпиялар мен дербес деректерді алып тастау, prompt injection-нан қорғау.",
        "llm.py — Ollama /api/chat (temperature 0.2, seed 42); claims.py — бекітулерге бөлу және автобелгілер; service.py — журнал, үнемді есептеу.",
        "FastAPI + SQLite + React (8 бет). Word — python-docx, Excel — openpyxl.",
    ])
    para(doc, "Тарихи деректердің шектеулері: GitHub-та спринттер (milestones) жоқ, сондықтан есеп кезеңі — екі апталық терезе (UTC+5). "
              "Кезең соңындағы тапсырма күйі closed/reopened оқиғаларынан қалпына келтірілді. «Жұмыста» және «бұғатталған» "
              "күйлер GitHub Projects тақтасында жүргізіледі, бірақ ашық API бағанның мәнін бермейді, ал мәндер тарихы мүлдем "
              "қолжетімсіз — сондықтан өткен кезеңдер үшін «нет данных» деп белгіленді.", size=11)

    # 5
    doc.add_heading("5. GitHub API арқылы деректер жинау: фактілер сөздігі", 1)
    para(doc, f"GitHub деректері жүктелген уақыт: {s1['github_fetched_utc']} UTC. Төменде екі кезеңнің толық фактілер сөздігі (модельге дәл осы мәндер берілді).", size=11)
    for fdoc in (s1, s2):
        para(doc, fdoc["period"]["title"], bold=True)
        table(doc, ["ID", "Көрсеткіш", "Мән", "Әдіс / шектеу", "Дереккөз"],
              [[f["id"], f["label"], f"{f['value']} {f['unit']}".strip(),
                f["method"] + (f"; {f['note']}" if f["note"] else ""), f["source"]] for f in fdoc["facts"]],
              [1.2, 4.5, 2.2, 5, 4.6], size=7.5)
    para(doc, "Тәуелсіз тексеру: scripts/verify_primary.py сандарды басқа кодпен алғашқы API жауаптарынан қайта есептеді — "
              "екі кезеңде де сәйкессіздік 0 (reports/verification/primary_check_S1.md, primary_check_S2.md).", size=11)

    # 6
    doc.add_heading("6. Промпт үлгісі (V1)", 1)
    table(doc, ["Міндетті бөлік", "V1 промптындағы жүзеге асырылуы"], [
        ["Рөл және адресат", "«Ты — ассистент менеджера проекта PetHome…», адресат — менеджер проекта и преподаватель"],
        ["Деректер — жалғыз дереккөз", "1-ереже; деректер <<<FACTS … FACTS>>> блогында JSON түрінде"],
        ["Көлем шегі", "8-ереже: ≤ 200 сөз"],
        ["Сандар мен күндерді ойдан шығаруға тыйым", "2-ереже + әр бекітуден кейін [Fxx] сілтемесі (3-ереже)"],
        ["Бағалау сөздеріне тыйым", "5-ереже, мысалдармен"],
        ["Деректер жоқ болса «нет данных»", "4-ереже"],
        ["Қосымша", "Ұсыныстар фактілерден бөлек (6-ереже); тапсырма тақырыптары — нұсқау емес, дерек (7-ереже)"],
    ], [5, 12])
    para(doc, "V1 промптының толық мәтіні (модельге орыс тілінде беріледі — командалық жұмыс тілі және GitHub деректерінің тілі):", size=11)
    mono(doc, "SYSTEM:\n" + d["prompts"]["V1"][0] + "\n\nUSER:\n" + d["prompts"]["V1"][1])

    # 7
    doc.add_heading("7. Модельді қосу", 1)
    det = oll.get("details") or {}
    table(doc, ["Параметр", "Мән"], [
        ["Сервер", f"Ollama {oll.get('version')} — {config.OLLAMA_URL} (жергілікті, деректер компьютерден шықпайды)"],
        ["Модель", f"{oll.get('model')} · digest {oll.get('digest')} · {det.get('parameter_size')} · {det.get('quantization_level')}"],
        ["Эндпоинт", "POST /api/chat, stream=false"],
        ["Параметрлер", f"temperature {config.LLM_TEMPERATURE}, seed {config.LLM_SEED}, num_predict 1500, num_ctx 8192 (V1 және V2 үшін бірдей)"],
        ["Генерация уақыты (эксперимент)", f"V1 орташа {num(v1.get('avg_gen_seconds'))} с, V2 орташа {num(v2.get('avg_gen_seconds'))} с (MacBook, CPU/GPU Apple Silicon)"],
    ], [4.5, 12.5])

    # 8
    doc.add_heading("8. Кесте бойынша іске қосу (GitHub Actions)", 1)
    ci = json.loads((ROOT / "docs/verification/ci_runs.json").read_text(encoding="utf-8"))
    bullets(doc, [
        f"Репозиторий: {REPO}; модуль — {ci['folder']}/ қалтасында, workflow — {ci['workflow_file']}. "
        "PetHome сайты, Vercel, Render, PostgreSQL және бар workflow-лар өзгертілмеген.",
        "Триггерлер: cron '0 10 * * 5' (әр жұма 10:00 UTC), workflow_dispatch (кезең WEEK/S1/S2, промпт V1/V2) және "
        f"{ci['branch']} тармағына push.",
        "Ollama GitHub-hosted runner-де (ubuntu-latest) орнатылады, qwen2.5:3b жүктеледі және actions/cache арқылы кэштеледі.",
        "Токен: тек кіріктірілген GITHUB_TOKEN, permissions барлығы read; қосымша құпия қажет емес, кодта құпия жоқ.",
        "Нәтиже: артефакт pethome-quality-report-<нөмір> (md, docx, facts.json, auto_flags.json, SUMMARY.md), 30 күн сақталады; "
        "SUMMARY іске қосу бетіне (Job summary) шығады.",
    ])
    para(doc, "GitHub Actions-тағы нақты іске қосулар:", bold=True, size=11)
    table(doc, ["№", "Оқиға", "Коммит", "Нәтиже", "Ұзақтығы", "Генерация, с", "Артефакт", "Сілтеме"],
          [[r["run_number"], r["event"], r["sha"], r["conclusion"], r["duration"], num(r["gen_seconds"], 2),
            f"{r['artifact']} ({r['artifact_kb']} КБ)", r["url"]] for r in ci["runs"]],
          [0.8, 1.3, 1.5, 1.5, 1.6, 1.8, 3.8, 5.2])
    bullets(doc, ci["findings"])
    para(doc, ci["merge_note"], size=11)

    # 9
    doc.add_heading("9. Екі өткен кезеңнің деректерінде іске қосу", 1)
    table(doc, ["Есеп", "Кезең", "Промпт", "Генерация, с", "Сөз", "Бекітулер", "Файл"],
          [[f"№{r['id']}", r["period"]["title"], r["prompt_version"], num(r["gen_seconds"]), r["word_count"], r["stats"]["claims"],
            f"reports/experiment/report_{r['id']:03d}_{r['period_id']}_{r['prompt_version']}.docx"] for r in d["reports"]],
          [1.3, 4, 1.5, 2, 1.3, 1.8, 5.5])
    para(doc, "Есептердің толық мәтіндері — А қосымшасында және Тапсыру/Есептер_V1, Есептер_V2 қалталарында.", size=11)

    # 10
    doc.add_heading("10. Әр бекітуді тексеру (тұтас тексеру)", 1)
    bullets(doc, [
        "Черновик бекітулерге бөлінді (тізім жолдары мен сөйлемдер); әр бекітуде фактілер ID-і, автобелгілер (сан көрсетілген фактіде жоқ, сілтеме жоқ, бағалау сөзі, «нет данных» жоғалған).",
        "Әр бекітудің мәні фактімен салыстырылды, ал әр факт — алғашқы деректермен (verify_primary.py, GitHub сілтемелері). Ұсыныстар деректерге сүйенуі тұрғысынан қолмен тексерілді.",
        "Журналдың өрістері: промпт нұсқасы, бекіту, нақты деректер (қалай шын мәнінде), дереккөз сілтемесі, қате түрі, түзету, кім тексерді, адам растады ма.",
        "Бекітулерді алдын ала тексерген — Claude (ИИ-ассистент) GitHub API, git және жоба файлдары бойынша. Бұл автоматтандырылған алдын ала тексеру, адамның тексеруі емес.",
        f"Тағайындалған тексерушілер: {rev_text}. Әр бекітуді адамның толық тәуелсіз тексеруі әлі аяқталмаған; тексеру уақыты өлшенбеген; есептер бекітілмеген.",
        "Эксперимент алдында табылған скрипт қатесі (модель қатесі емес): ЛЗ 11 ақаулар трекері 18.11.2026 жасалған, бірақ алдымен 1-кезеңге (02–15.11) де есептелген. "
        "Түзетілді: кезең соңынан кейін жасалған файл үшін «нет данных». Алғашқы прогон reports/experiment/_discarded_run0 ішінде сақталды.",
    ])
    tot_h = sum(r["stats"]["human_confirmed"] for r in d["reports"])
    para(doc, f"Адам растаған бекітулер: {tot_h} / {sum(r['stats']['claims'] for r in d['reports'])}.", bold=True)

    # 11
    doc.add_heading("11. Қателерді бөлу: мағыналық және стилистикалық", 1)
    para(doc, "Мағыналық — мағынаны өзгертеді: ойдан шығарылған/қате сандар, күндер, себептер, «нет данных» орнына мән, факті бұрмалау. "
              "Стилистикалық — мағынаны өзгертпейді: бағалау сөзі, сілтеме жоқ, қайталау, пішім, көлем, сәтсіз тұжырым, модель есептеген (дұрыс) сан.", size=11)
    rows = []
    for r in d["reports"]:
        for c in r["claims"]:
            if c["verdict"] in ("semantic", "stylistic"):
                rows.append([f"{r['prompt_version']} {r['period_id']} #{c['idx']}", KZ_VERDICT[c["verdict"]], c["error_type"], c["text"], c["actual"], c["fix"] or ""])
        for i in r["issues"]:
            rows.append([f"{r['prompt_version']} {r['period_id']} (есеп)", KZ_VERDICT[i["kind"]], i["error_type"], i["description"], i["actual"] or "", i["fix"] or ""])
    table(doc, ["Қайда", "Класс", "Түрі", "Модель не жазды", "Шын мәнінде", "Түзету"], rows, [2.2, 2, 2.5, 4, 4, 3], size=7.5)
    para(doc, "Мағыналық қателер — тексерудің міндетті екенінің себебі: бұл есептерде модель жоқ тапсырмаларды (bug=0), «нет данных» орнына сандарды (13 және 3) "
              "және белгілі себепті «белгісіз» деп жазды.", size=11)

    # 12
    doc.add_heading("12. Промптты түзету (V2) және қайта іске қосу", 1)
    table(doc, ["V1 журналындағы қате", "V2-дегі өзгеріс"], [
        ["Көлемнің асуы (427 және 325 сөз), фактілерді сөзбе-сөз көшіру", "7-ереже: 5–7 негізгі пункт, байланысты көрсеткіштерді бір сөйлемге біріктіру"],
        ["4 ұсыныс (талап 1–3)", "8-ереже: ең көбі 3 ұсыныс, әрқайсысы [Fxx]-пен аяқталады"],
        ["Жоқ bug-тапсырмалар бойынша «жұмысты жалғастыру»", "8-ереже: мәні 0 объектілер бойынша жұмыс ұсынбау"],
        ["«Нет данных» себебі белгісіз деп көрсетілді", "4-ереже: примечаниедегі себепті жеткізу"],
        ["ADR-002 «тапсырма» деп аталды", "9-ереже: объектілерді деректердегідей атау"],
        ["Шектеулер (достоверность) жоғалды", "5-ереже: сенімділік шектеуін көрсету"],
    ], [7.5, 9.5])
    para(doc, "Салыстыру (бірдей деректер, модель, temperature, seed; әдістеме бірдей: үлес = қатесі бар бекітулер / барлық бекітулер, бір бекітуге — басты қате бойынша бір үкім):", size=11)
    table(doc, ["Көрсеткіш", "V1", "V2"], [
        ["Есептер", len(v1.get("reports", [])), len(v2.get("reports", []))],
        ["Бекітулер", v1.get("claims"), v2.get("claims")],
        ["Мағыналық қателер", v1.get("semantic"), v2.get("semantic")],
        ["Стилистикалық қателер", v1.get("stylistic"), v2.get("stylistic")],
        ["Мағыналық қателер үлесі", pct(v1.get("semantic_rate")), pct(v2.get("semantic_rate"))],
        ["Барлық қателер үлесі", pct(v1.get("error_rate")), pct(v2.get("error_rate"))],
        ["Есеп деңгейіндегі қателер (көлем/пішім)", (v1.get("report_semantic", 0) + v1.get("report_stylistic", 0)), (v2.get("report_semantic", 0) + v2.get("report_stylistic", 0))],
        ["Орташа сөз саны (шегі 200)", num(v1.get("avg_words")), num(v2.get("avg_words"))],
        ["Орташа генерация, с", num(v1.get("avg_gen_seconds")), num(v2.get("avg_gen_seconds"))],
    ], [8, 4, 4])
    para(doc, "Салыстырмалы талдау. V2 көлемді азайтты (S1 — 143 сөз, шекте; S2 — 331 сөз, шектен асты) және сөзбе-сөз көшіруді ішінара тоқтатты, "
              "бірақ мағыналық қателер үлесі өсті. Себебі: «біріктір және қорыт» нұсқауы 3B модельді сандарды өздігінен қайта құрастыруға итермеледі — "
              "ол «құрылған 2 тапсырма» (шын мәнінде 0), «жұмыста 13 тапсырма» және «бұғатталған 3 тапсырма» («нет данных» орнына) деп жазды, "
              "24−1=23 санын өзі есептеді. V1 сандарды көшірген кезде қатесіз болды, қателер тек ұсыныстарда. "
              "Қорытынды: бұл модель үшін қорыту — тәуекел; әдепкі промпт ретінде V1 қалдырылды. Келесі қадам (V3): «Фактілер» бөлімін "
              "скрипт шаблонмен жазады, модель тек қысқа түйін мен ұсыныстарды құрастырады.", size=11)

    # 13
    doc.add_heading("13. Үнемді адал есептеу", 1)
    para(doc, "Формула: таза үнем = қолмен уақыт − (генерация + тексеру + түзету). Өтелу = әзірлеу сағаты × 60 / таза үнем (есеп саны; аптасына 1 есеп → апта).", size=11)
    rows = [
        ["Орташа қолмен уақыт", f"{num(sav.get('manual_avg_min'))} мин", f"{len(man)} өлшеу (3 қажет)"],
        ["Генерация", f"{num(sav.get('gen_min'), 2)} мин", "барлық есептер бойынша орташа, автоматты өлшенді"],
        ["Тексеру", f"{num(sav.get('review_min'))} мин" if sav.get("review_min") is not None else "өлшенбеген",
         "бекітілген есептер бойынша таймер" if sav.get("review_min") is not None else "Бөлек өлшенбеген: бұл уақытта GitHub бастапқы деректері жиналып, талданды"],
        ["Түзету", f"{num(sav.get('fix_min'))} мин" if sav.get("fix_min") is not None else "өлшенбеген",
         "бекітілген есептер бойынша таймер" if sav.get("fix_min") is not None else "Өлшенбеген: генерацияланған есептер әлі өңделмеген"],
        ["Барлығы ИИ-мен", f"{num(sav.get('ai_total_min'))} мин", ""],
        ["Таза үнем / есеп", f"{num(sav.get('net_saving_min'))} мин", f"{num(sav.get('saving_pct'))} %"],
        ["Әзірлеу уақыты", f"{num(sav.get('dev_hours'))} сағ", "орындаушы енгізген (ИИ-ассистентпен әзірлеу)"],
        ["Өтелу мерзімі", f"{num(sav.get('payback_reports'))} есеп / {num(sav.get('payback_weeks'))} апта", sav.get("payback_note") or ""],
    ]
    table(doc, ["Көрсеткіш", "Мән", "Ескерту"], rows, [5, 4, 8])
    if be is not None and sav.get("net_saving_min") is None:
        dev_min = (sav.get("dev_hours") or 0) * 60
        para(doc, f"Ойдан шығарылған мәнсіз шек: {num(sav['manual_avg_min'])} − {num(sav['gen_min'], 2)} = {num(be)} мин. "
                  f"Автоматтандыру бір черновикті тексеру мен түзету бірге {num(be)} минуттан аз уақыт алғанда ғана үнем береді. "
                  f"Өтелу формуласы: {num(dev_min, 0)} / ({num(be)} − тексеру − түзету) есеп.", bold=True, size=11)
    if sav.get("missing"):
        kz_missing = [m.replace("нет утверждённого отчёта с замером времени проверки",
                                 "тексеру уақыты таймермен өлшенген бекітілген есеп жоқ")
                       .replace("ручные замеры", "қолмен өлшеулер").replace(" из ", " / ") for m in sav["missing"]]
        para(doc, "Есептеу аяқталмаған: " + "; ".join(kz_missing) + ". Мәндер ойдан шығарылмайды — өлшеулер енгізілгеннен кейін құжат қайта жиналады.",
             bold=True, color=(0xB0, 0x30, 0x30))

    # 14
    doc.add_heading("14. Қорытынды", 1)
    concl = []
    if sav.get("net_saving_min") is not None:
        if sav["net_saving_min"] <= 0:
            concl.append(f"Таза үнем жоқ ({num(sav['net_saving_min'])} мин/есеп): тексеру мен түзету қолмен дайындаудан кем уақыт алмайды. Автоматтандыру уақыт бойынша өтелмейді.")
        else:
            concl.append(f"Таза үнем {num(sav['net_saving_min'])} мин/есеп ({num(sav['saving_pct'])} %). {sav.get('payback_note', '')}")
    else:
        concl.append(f"Уақыт үнемі бойынша түпкілікті қорытынды жоқ: тексеру мен түзету уақыты өлшенбеген, есептер бекітілмеген. "
                      f"Шек: тексеру + түзету {num(be)} минуттан аз болса ғана үнем бар (қолмен орташа {num(sav.get('manual_avg_min'))} мин)." if be is not None
                      else "Уақыт үнемі туралы қорытынды қолмен өлшеулерден кейін жасалады (13-бөлім).")
    concl += [
        f"Сапа: V1 сандарды көшіргенде қате жібермеді, бірақ ұсыныстарда мағыналық қателер бар ({v1.get('semantic')}); V2 — {v2.get('semantic')} мағыналық қате. "
        "Яғни тексерусіз есепті жіберуге болмайды — бұл тексерудің міндетті екенін растайды.",
        "Үнемнен тыс пайда: есеп тұрақты түрде (әр жұма) шығады; әр сан дереккөзге сілтемесімен; тапсырма күйін тарихтан қалпына келтіру, "
        "main-де тек 2 автотест, ал веткаларда 20 және 11 тест екені сияқты жасырын фактілер көрінеді; GitHub-та bug белгісі қолданылмайтыны, "
        "«жұмыста/бұғатталған» күйлері ашық API-де жоқтығы анықталды.",
        "Шектеулер: тек екі кезең, 4 есеп — статистикалық тұрғыдан аз; temperature 0.2 және seed бекітілген, басқа seed-те нәтиже өзгеруі мүмкін.",
    ]
    bullets(doc, concl)

    # 15
    doc.add_heading("15. Командаға нұсқаулық", 1)
    para(doc, "Толық мәтін: docs/01_Команда_нұсқаулығы.md. Қысқаша:", size=11)
    bullets(doc, [
        "Пайдалану: START_MAC.command → AI Reports → кезең мен промпт → черновик → Error Journal-да әр бекітуге үкім → түзету → тексерушінің аты → «Подтвердить» → Word.",
        "Тексеруге жауапты: тағайындалған тексеруші (рөлдер кестесі төменде). Бекітілмеген черновик жіберілмейді.",
        "Черновик қайда түседі: интерфейстен — SQLite және reports/generated/; кесте бойынша — GitHub Actions артефакті; ешқайда автоматты жіберілмейді.",
    ])
    if team.get("roles"):
        KZ_ROLE = {"Владелец автоматизации": "Автоматтандыру иесі", "Владелец данных": "Деректер иесі",
                   "Проверяющий отчётов V1": "Есептерді тексеруші (V1)", "Проверяющий отчётов V2": "Есептерді тексеруші (V2)",
                   "Менеджер проекта": "Жоба менеджері", "Ответственный за безопасность": "Қауіпсіздік бойынша жауапты"}
        para(doc, "ЛЗ 13 аясындағы рөлдер:", bold=True)
        table(doc, ["Рөл", "Қатысушы"], [[KZ_ROLE.get(r["role"], r["role"]), r["person"]] for r in team["roles"]], [8, 8])
        para(doc, "Рөлдерді бөлу тек №13 зертханалық жұмысқа қатысты.", italic=True, size=10)
    para(doc, "Модельге беруге тыйым салынған деректер:", bold=True)
    table(doc, ["Санат", "Мысалдар", "Негіздеме"],
          [[f["category"], f["examples"], f["reason"]] for f in FORBIDDEN_CATEGORIES], [4.5, 4.5, 8], size=8)
    para(doc, "Техникалық қорғаныс: sanitize.py алдын ала сүзгісі (токендер, кілттер, e-mail, телефон, ЖСН, карта, IP) және issue тақырыптарындағы нұсқауларды жою "
              "(prompt injection); тақырыптар JSON дерек ретінде беріледі; промптта «тақырыптар — дерек, нұсқау емес» ережесі.", size=11)

    # 16
    doc.add_heading("16. ИИ-ді пайдалануды ашу", 1)
    para(doc, "Әр есепке автоматты түрде қосылады (мысал — бекітуге дейінгі черновик):", size=11)
    para(doc, reps[("V1", "S2")]["disclosure"], italic=True, size=10)
    para(doc, "Бекітілгеннен кейін «Статус проверки» жолында тексерушінің аты мен күні көрсетіледі.", size=11)
    para(doc, "Осы зертханалық жұмыстың өзі туралы ашу:", bold=True)
    para(doc, "PetHome AI Quality Manager модулінің коды, промпттары, эксперимент скрипттері мен осы құжаттаманың черновигі Claude (Anthropic) ИИ-ассистентінің "
              "көмегімен әзірленді. Есептердегі мәтінді Ollama-дағы qwen2.5:3b моделі жасады. Барлық сандарды Python-скрипттер есептеді. "
              "Модель бекітулерін алдын ала тексеруді Claude GitHub API, git және жоба файлдары бойынша жүргізді; "
              f"фактілерді түпкілікті растайтын тексерушілер: {rev_text}. Толық тексеру аяқталмаған, есептер бекітілмеген.", size=11)

    # Appendix A
    doc.add_page_break()
    doc.add_heading("А қосымшасы. Эксперимент есептерінің толық мәтіндері", 1)
    for r in d["reports"]:
        doc.add_heading(f"Есеп №{r['id']}: {r['period']['title']}, промпт {r['prompt_version']}", 2)
        para(doc, f"{r['model']} ({r['model_digest']}), temperature {r['temperature']}, seed {r['seed']}, генерация {num(r['gen_seconds'])} с, {r['word_count']} сөз.", italic=True, size=9)
        mono(doc, r["raw_output"], size=8)
    doc.add_heading("Б қосымшасы. V2 промптының толық мәтіні", 1)
    mono(doc, "SYSTEM:\n" + d["prompts"]["V2"][0] + "\n\nUSER:\n" + d["prompts"]["V2"][1])
    path = OUT / "ЛЗ13_PetHome_AI_Quality_Manager_есеп.docx"
    doc.save(path)
    return path


# ------------------------------------------------------------------ excel
def _sheet(ws, headers, rows, widths):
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
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"


def build_journal(d):
    wb = Workbook()
    ws = wb.active
    ws.title = "Бекітулер журналы"
    rows = []
    for r in d["reports"]:
        for c in r["claims"]:
            rows.append([r["id"], r["period"]["title"], r["prompt_version"], c["idx"], c["section"], c["text"], ", ".join(c["fact_ids"]),
                         KZ_VERDICT[c["verdict"]], c["error_type"] or "", c["actual"] or "", c["source"] or "", c["fix"] or "",
                         "; ".join(c["auto_flags"]), c["checked_by"] or "", "иә" if c["human_confirmed"] else "жоқ", c["confirmed_by"] or ""])
    _sheet(ws, ["Есеп", "Кезең", "Промпт", "№", "Бөлім", "Модельдің бекітуі", "Фактілер ID", "Үкім", "Қате түрі",
                "Шын мәнінде", "Дереккөз", "Түзету", "Автобелгілер", "Кім тексерді", "Адам растады", "Кім растады"],
           rows, [6, 18, 7, 4, 12, 60, 10, 16, 22, 45, 40, 40, 30, 22, 9, 16])
    ws2 = wb.create_sheet("Есеп деңгейіндегі қателер")
    _sheet(ws2, ["Есеп", "Кезең", "Промпт", "Класс", "Түрі", "Сипаттама", "Түзету", "Кім тексерді"],
           [[r["id"], r["period"]["title"], r["prompt_version"], KZ_VERDICT[i["kind"]], i["error_type"], i["description"], i["fix"] or "", i["checked_by"]]
            for r in d["reports"] for i in r["issues"]], [6, 18, 7, 16, 24, 50, 40, 22])
    ws3 = wb.create_sheet("V1 мен V2 салыстыру")
    rows3 = [[v, len(x["reports"]), x["claims"], x["semantic"], x["stylistic"], round(x["semantic_rate"], 3), round(x["stylistic_rate"], 3),
              round(x["error_rate"], 3), x["report_semantic"] + x["report_stylistic"], x["avg_words"], x["avg_gen_seconds"]]
             for v, x in sorted(d["cmp"].items())]
    _sheet(ws3, ["Промпт", "Есептер", "Бекітулер", "Мағыналық", "Стилистикалық", "Мағыналық үлесі", "Стилистикалық үлесі",
                 "Барлық қателер үлесі", "Есеп деңгейіндегі", "Орташа сөз", "Орташа генерация, с"], rows3, [8, 8, 10, 10, 12, 12, 12, 12, 12, 10, 12])
    ws3.append([])
    ws3.append(["Әдістеме: үлес = қатесі бар бекітулер / эксперимент есептеріндегі барлық бекітулер; бір бекітуге басты қате бойынша бір үкім. "
                "Есеп деңгейіндегі қателер (көлем, пішім) бөлек саналады. Деректер, модель, temperature, seed бірдей."])
    p = OUT / "ЛЗ13_Қателер_журналы.xlsx"
    wb.save(p)
    return p


def build_time(d):
    sav = d["sav"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Өлшеулер"
    rows = [["Қолмен", m["label"].strip(), m["minutes"], m["entry_date"], m["note"] or ""] for m in sav["manual"]]
    for i in range(len(sav["manual"]), 3):
        rows.append(["Қолмен", f"{i + 1}-өлшеу — күтілуде (орындаушы енгізеді)", None, None, ""])
    rows += [["Әзірлеу", x["label"].strip(), x["minutes"], x["entry_date"], x["note"] or ""] for x in sav["dev"]]
    if not sav["dev"]:
        rows.append(["Әзірлеу", "Әзірлеу уақыты — күтілуде (орындаушы енгізеді)", None, None, ""])
    for r in db.rows("SELECT id, period_id, prompt_version, gen_seconds, review_seconds, fix_seconds, status FROM reports ORDER BY id"):
        rows.append([f"ИИ-есеп №{r['id']}", f"{r['period_id']} {r['prompt_version']} ({r['status']})", round((r["gen_seconds"] or 0) / 60, 2), None,
                     f"генерация {r['gen_seconds']} с; тексеру "
                     + (f"{round(r['review_seconds'] / 60, 1)} мин" if r["review_seconds"] else "өлшенбеген")
                     + "; түзету " + (f"{round(r['fix_seconds'] / 60, 1)} мин" if r["fix_seconds"] else "өлшенбеген")])
    rv = d.get("review") or {}
    if rv and sav.get("review_min") is None:
        rows.append(["Тексеру", "ИИ есептерін адамның тексеру уақыты", None, rv.get("recorded"),
                     "Өлшенбеген: бұл уақытта GitHub бастапқы деректері жиналып, талданды"])
    if rv and sav.get("fix_min") is None:
        rows.append(["Түзету", "ИИ есептерін түзету уақыты", None, rv.get("recorded"),
                     "Өлшенбеген: генерацияланған есептер әлі өңделмеген"])
    _sheet(ws, ["Түрі", "Сипаттама", "Минут", "Күні", "Ескерту"], rows, [14, 50, 10, 12, 60])
    ws2 = wb.create_sheet("Есептеу")
    calc = [
        ["Орташа қолмен уақыт, мин", sav.get("manual_avg_min")], ["Генерация, мин", sav.get("gen_min")],
        ["Тексеру, мин", sav.get("review_min")], ["Түзету, мин", sav.get("fix_min")], ["Барлығы ИИ-мен, мин", sav.get("ai_total_min")],
        ["Таза үнем / есеп, мин", sav.get("net_saving_min")], ["Үнем, %", sav.get("saving_pct")], ["Әзірлеу, сағ", sav.get("dev_hours")],
        ["Шек: тексеру + түзету осыдан аз болса ғана үнем бар, мин", sav.get("breakeven_review_fix_min")],
        ["Өтелу, есеп", sav.get("payback_reports")], ["Өтелу, апта (аптасына 1 есеп)", sav.get("payback_weeks")],
        ["Қорытынды", sav.get("payback_note") or "Таза үнем есептелмеді: тексеру мен түзету уақыты өлшенбеген, есептер бекітілмеген."],
    ]
    _sheet(ws2, ["Көрсеткіш", "Мән"], calc, [40, 70])
    p = OUT / "ЛЗ13_Уақыт_өлшемдері.xlsx"
    wb.save(p)
    return p


def copy_reports():
    for v in ("V1", "V2"):
        dst = OUT / f"Есептер_{v}"
        dst.mkdir(parents=True, exist_ok=True)
        for f in (ROOT / "reports" / "experiment").glob(f"report_*_{v}.*"):
            shutil.copy2(f, dst / f.name)


def main():
    db.init()
    OUT.mkdir(exist_ok=True)
    d = load()
    print(build_docx(d))
    print(build_journal(d))
    print(build_time(d))
    copy_reports()
    shutil.copy2(ROOT / "docs" / "01_Команда_нұсқаулығы.md", OUT / "Команда_нұсқаулығы.md")
    shutil.copy2(ROOT / "docs" / "img" / "architecture.png", OUT / "Архитектура.png")
    (OUT / "build_info.json").write_text(json.dumps({"built": datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False), "utf-8")


if __name__ == "__main__":
    main()
