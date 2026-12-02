# Сверка фактов с первичными данными — Период 2: 16.11–29.11.2026

Дата сверки: 2026-11-30 13:59 UTC. Пересчёт — scripts/verify_primary.py (сырые ответы GitHub API из data/raw/github, git-клон, JUnit XML).

| ID | Показатель | Значение в фактах | Независимый пересчёт | Совпадает |
|---|---|---|---|---|
| F01 | Задачи (issues), созданные за период | 1 | 1 | да |
| F02 | Задачи, закрытые за период | 0 | 0 | да |
| F03 | Открытые задачи на конец периода (29.11.2026) | 13 | 13 | да |
| F04 | Открытые задачи с меткой security на конец периода | 3 | 3 | да |
| F05 | Задачи с меткой bug (за всё время) | 0 | 0 | да |
| F06 | Задачи в работе на конец периода | нет данных | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/projects | — |
| F07 | Заблокированные задачи на конец периода | нет данных | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/labels | — |
| F08 | Изменения статуса карточек на доске GitHub Projects за период | 1 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/issues/events | — |
| F09 | Pull requests, открытые за период | 1 | 1 | да |
| F10 | Pull requests, слитые (merged) за период | 1 | 1 | да |
| F11 | Открытые pull requests на конец периода | 1 | 1 | да |
| F12 | Запуски GitHub Actions за период | 2 | 2 | да |
| F13 | Успешные запуски GitHub Actions | 2 | 2 | да |
| F14 | Неуспешные запуски GitHub Actions | 0 | 0 | да |
| F15 | Доля успешных запусков GitHub Actions | 100.0 | 100.0 | да |
| F16 | Запуски основного конвейера «PetHome CI/CD» (тесты + сборка) | 2 | 2 | да |
| F17 | Записи GitHub Deployments API за период | 0 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/deployments | — |
| F18 | Production-развёртывания Vercel (успешный статус на коммите main) | 1 | 1 | да |
| F19 | Коммиты в ветку main за период (первая линия) | 1 | 1 | да |
| F20 | Коммиты во всех ветках за период | 19 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/branches | — |
| F21 | Автотесты PetHome на состоянии main 4eafb87 (конец периода) | 2 | 2 | да |
| F22 | Успешные автотесты | 2 | 2 | да |
| F23 | Неуспешные автотесты (failed + error) | 0 | 0 | да |
| F24 | Доля успешных автотестов | 100.0 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/tree/4eafb875aa95b490bb3a11f2832607c3efe07771/tests | — |
| F25 | Автотесты на ветке lab12-ai-recommender (последний коммит периода ae91cc5) | 11 успешных из 11 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/tree/ae91cc530e172e1c1e8cff53a97594afb5ff524d/tests | — |
| F26 | Замеры качества ИИ-подбора (ЛЗ 12) за период | 1 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/blob/lab12-ai-recommender/evals/results/2026-11-24_231857_openai_gpt-oss-20b__gold_v2/metrics.json | — |
| F27 | Лучший ИИ-вариант по macro F1: D2. Отказ v2 | 0.406 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/blob/lab12-ai-recommender/evals/results/2026-11-24_231857_openai_gpt-oss-20b__gold_v2/metrics.json | — |
| F28 | Macro F1 базового варианта без ИИ (правила) | 0.385 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/blob/lab12-ai-recommender/evals/results/2026-11-24_231857_openai_gpt-oss-20b__gold_v2/metrics.json | — |
| F29 | Нарушения ограничений в рекомендациях (D2. Отказ v2) | 23 из 72 | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/blob/lab12-ai-recommender/evals/results/2026-11-24_231857_openai_gpt-oss-20b__gold_v2/metrics.json | — |
| F30 | Решение по ИИ-подбору (ADR-002) | Отложено: критерий приёмки не выполнен | проверено вручную по источнику: https://github.com/kokanovaamina93/PetHome/blob/lab12-ai-recommender/docs/lab12/06-adr-002.md | — |
| F31 | Открытые дефекты в трекере ЛЗ 11 (defect_tracker.csv) | 1 | проверено вручную по источнику: data/sources/lz11_defect_tracker.csv (копия ~/Desktop/PetHome_LZ11_Test/docs/uat/defect_tracker.csv) | — |
| F32 | Действия после инцидента со сроком в периоде (action_backlog.csv) | 3 | проверено вручную по источнику: data/sources/lz11_incident_action_backlog.csv (копия ~/Desktop/PetHome_LZ11_Test/docs/incidents/action_backlog.csv) | — |

Расхождений: 0.
