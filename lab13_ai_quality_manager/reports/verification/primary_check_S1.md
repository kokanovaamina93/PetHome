# Сверка фактов с первичными данными — Период 1: 02.11–15.11.2026

Дата сверки: 2026-11-30 13:59 UTC. Пересчёт — scripts/verify_primary.py (сырые ответы GitHub API из data/raw/github, git-клон, JUnit XML).

| ID | Показатель | Значение в фактах | Независимый пересчёт | Совпадает |
|---|---|---|---|---|
| F01 | Задачи (issues), созданные за период | 0 | 0 | да |
| F02 | Задачи, закрытые за период | 2 | 2 | да |
| F03 | Открытые задачи на конец периода (15.11.2026) | 12 | 12 | да |
| F04 | Открытые задачи с меткой security на конец периода | 3 | 3 | да |
| F05 | Задачи с меткой bug (за всё время) | 0 | 0 | да |
| F06 | Задачи в работе на конец периода | нет данных | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/projects | — |
| F07 | Заблокированные задачи на конец периода | нет данных | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/labels | — |
| F08 | Изменения статуса карточек на доске GitHub Projects за период | 9 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/issues/events | — |
| F09 | Pull requests, открытые за период | 8 | 8 | да |
| F10 | Pull requests, слитые (merged) за период | 7 | 7 | да |
| F11 | Открытые pull requests на конец периода | 1 | 1 | да |
| F12 | Запуски GitHub Actions за период | 43 | 43 | да |
| F13 | Успешные запуски GitHub Actions | 34 | 34 | да |
| F14 | Неуспешные запуски GitHub Actions | 9 | 9 | да |
| F15 | Доля успешных запусков GitHub Actions | 79.1 | 79.1 | да |
| F16 | Запуски основного конвейера «PetHome CI/CD» (тесты + сборка) | 24 | 24 | да |
| F17 | Записи GitHub Deployments API за период | 0 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/deployments | — |
| F18 | Production-развёртывания Vercel (успешный статус на коммите main) | 15 | 15 | да |
| F19 | Коммиты в ветку main за период (первая линия) | 23 | 23 | да |
| F20 | Коммиты во всех ветках за период | 33 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/branches | — |
| F21 | Автотесты PetHome на состоянии main 6a78ff9 (конец периода) | 2 | 2 | да |
| F22 | Успешные автотесты | 2 | 2 | да |
| F23 | Неуспешные автотесты (failed + error) | 0 | 0 | да |
| F24 | Доля успешных автотестов | 100.0 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/tree/6a78ff9dd66d1416c05bcc256dfb2213b28025cb/tests | — |
| F25 | Автотесты на ветке feature/lab10-ci-dora (последний коммит периода ad3c88b) | 20 успешных из 20 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/tree/ad3c88b368cc7879f1f6e9b9601076819bdd62c8/tests | — |
| F26 | Замеры качества ИИ за период | 0 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/blob/lab12-ai-recommender/evals/results/2026-11-24_231857_openai_gpt-oss-20b__gold_v2/metrics.json | — |
| F27 | Открытые дефекты в трекере ЛЗ 11 (defect_tracker.csv) | нет данных | проверено вручную по источнику: data/sources/lz11_defect_tracker.csv (копия ~/Desktop/PetHome_LZ11_Test/docs/uat/defect_tracker.csv) | — |
| F28 | Действия после инцидента со сроком в периоде (action_backlog.csv) | 0 | проверено вручную по источнику: data/sources/lz11_incident_action_backlog.csv (копия ~/Desktop/PetHome_LZ11_Test/docs/incidents/action_backlog.csv) | — |

Расхождений: 0.
