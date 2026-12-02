# PetHome AI Quality Manager (ЛЗ 13)

PetHome жобасының сапасы туралы есепті дайындауды автоматтандыратын модуль:
GitHub деректері мен тест нәтижелерінен **Python барлық сандарды есептейді**, жергілікті тіл моделі
(Ollama, qwen2.5:3b) тек мәтінді құрастырады, ал адам әр бекітуді дереккөз бойынша тексеріп бекітеді.

Негізгі PetHome жобасы өзгертілмейді: репозиторий `data/raw/repo` ішіне тек оқу үшін клондалады,
тесттер жеке `git worktree`-де іске қосылады.

![Архитектура](docs/img/architecture.png)

## Жылдам іске қосу (MacBook)

`START_MAC.command` файлын екі рет басыңыз. Скрипт:
1. `.venv` жасап, Python тәуелділіктерін орнатады;
2. frontend-ті жинайды (`npm install`, `npm run build`);
3. Ollama-ны іске қосады және `qwen2.5:3b` жоқ болса жүктейді;
4. GitHub деректерін алғаш рет жинайды;
5. backend-ті http://127.0.0.1:8010 мекенжайында іске қосып, браузерді ашады.

Талаптар: macOS, Python 3.11+, Node.js 20+, Ollama (`brew install ollama`), git.

## Қолмен іске қосу (әзірлеу режимі)

```bash
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8010
```

```bash
cd frontend && npm install && npm run dev
```

Әзірлеу интерфейсі: http://localhost:5174 (`/api` → 8010 портына прокси).

## Беттер

| Бет | Мазмұны |
|---|---|
| Overview | Тесттер, CI сәтті/сәтсіз, ашық/жабық тапсырмалар, ақаулар, апталық динамика |
| Sprint Analysis | Екі өткен кезеңді (02–15.11 және 16–29.11.2026) салыстыру, әр фактінің әдісі мен дереккөзі |
| Quality Metrics | Accuracy, Precision, Recall, F1, қателер матрицасы — эталоны бар екі ИИ-бағалау үшін (ЛЗ 12); сәтті тесттер үлесі |
| Defect Analysis | UAT ақаулары, security, инциденттер, CI сбойлары, ИИ-қателер түрлері, расталған себептер |
| AI Reports | Кезеңді таңдау, фактілерді көру, генерация, черновикті түзету, тексеру/түзету таймерлері, адамның бекітуі, Word экспорты |
| Error Journal | Модельдің барлық бекітулері, мағыналық/стилистикалық қателер, V1 мен V2 салыстыру, Excel |
| Time Savings | Үш қолмен өлшеу, генерация/тексеру/түзету уақыты, таза үнем, өтелу мерзімі |
| Settings | GitHub, Ollama күйі, модель, әдепкі промпт, автоматтандыру, тыйым салынған деректер |

## Құрылым

```
backend/app/          FastAPI: config, collector/ (github, tests_runner, local), facts, sanitize,
                      llm, claims, service, analytics, exports, prompts/v1.txt, v2.txt
frontend/             React + Vite + Tailwind + Recharts
scripts/              run_experiment.py, apply_review.py, verify_primary.py, weekly_status.py,
                      build_submission.py, draw_architecture.py
data/sources/         ЛЗ 11–12 файлдарының көшірмелері (SHA256SUMS)
data/raw/github/      GitHub API алғашқы жауаптары (тәуелсіз тексеру үшін)
data/cache/           API кэші, pytest нәтижелері (JUnit XML)
docs/                 командаға нұсқаулық, тексеру файлдары (review_V1/V2.json), сурет
reports/experiment/   V1 және V2 промпттарымен 4 есеп (md + docx)
reports/verification/ фактілерді тәуелсіз қайта есептеу
Тапсыру/              тапсыруға арналған Word есеп, Excel журнал, уақыт кестесі
.github/workflows/    weekly-status.yml
```

## GitHub Actions

Репозиторийде workflow түбірдегі `.github/workflows/weekly-status.yml` файлында, модуль — `lab13_ai_quality_manager/` қалтасында
(PetHome сайты, Vercel, Render, PostgreSQL және бар workflow-лар өзгертілмеген). Бұл қалтадағы `.github/workflows/weekly-status.yml` — сол файлдың көшірмесі.

* Іске қосу: әр жұма 10:00 UTC (`cron: '0 10 * * 5'`), қолмен (`workflow_dispatch`, кезең WEEK/S1/S2 және промпт V1/V2 таңдалады)
  және `lab13-ai-quality-manager` тармағына push.
* Ollama GitHub-hosted runner-де орнатылады, `qwen2.5:3b` жүктеледі және `actions/cache` арқылы кэштеледі.
* Токен: тек кіріктірілген `GITHUB_TOKEN` (`permissions` — барлығы `read`). Қосымша құпия қажет емес, кодта құпия жоқ.
  `GITHUB_TOKEN` GitHub Projects тақтасын көрмейді, сондықтан «In Progress / Blocked» CI-да «нет данных» болады.
* Нәтиже: артефакт `pethome-quality-report-<нөмір>` (md, docx, facts.json, auto_flags.json, SUMMARY.md), 30 күн сақталады;
  SUMMARY іске қосу бетіне (Job summary) шығады.

Кесте мен «Run workflow» батырмасы workflow `main` тармағында болғанда ғана жұмыс істейді. `main` ережелері: PR,
басқа қатысушының 1 бекітуі және «Check PetHome» тексерісі. Сондықтан модуль PR #51 арқылы ұсынылды:
https://github.com/kokanovaamina93/PetHome/pull/51

Нақты іске қосулар — Тапсыру/ ішіндегі Word есептің 8-бөлімінде.

## Эксперимент және тексеру

```bash
.venv/bin/python scripts/run_experiment.py V1        # S1 және S2 есептері, V1 промпты
.venv/bin/python scripts/verify_primary.py           # фактілерді тәуелсіз қайта есептеу
.venv/bin/python scripts/apply_review.py docs/verification/review_V1.json
.venv/bin/python scripts/run_experiment.py V2
.venv/bin/python scripts/apply_review.py docs/verification/review_V2.json
.venv/bin/python scripts/build_submission.py         # Word есеп + Excel файлдар → Тапсыру/
```

Командаға арналған нұсқаулық, жауапкершілік және тыйым салынған деректер: [docs/01_Команда_нұсқаулығы.md](docs/01_Команда_нұсқаулығы.md).
