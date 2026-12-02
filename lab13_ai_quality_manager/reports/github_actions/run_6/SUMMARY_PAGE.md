# 🐾 PetHome AI Quality Report

> [!WARNING]
> **Черновик — не проверен человеком.** Числа рассчитаны Python-скриптом из GitHub API и файлов проекта; текст сформулирован моделью. Перед отправкой ответственный проверяет каждое утверждение по ссылкам и утверждает отчёт в PetHome AI Quality Manager.

| Параметр | Значение |
|---|---|
| Отчётный период | **Неделя 30.11–02.12.2026** (2026-11-30 — 2026-12-02, UTC+5) |
| Дата генерации | 02.12.2026 15:01 (UTC+5) · 10:01 UTC |
| Данные GitHub загружены | 02.12.2026 14:58 (UTC+5) · 09:58 UTC |
| Модель Ollama | `qwen2.5:3b` · digest `357c53fb659c` · Ollama 0.40.19 · temperature 0.2 · seed 42 |
| Промпт | V1 |
| Время генерации | 197.68 с · 274 слов |
| Репозиторий | https://github.com/kokanovaamina93/PetHome |
| Запуск | [46856088696](https://github.com/kokanovaamina93/PetHome/actions/runs/46856088696) · файлы — в разделе [Artifacts](https://github.com/kokanovaamina93/PetHome/actions/runs/46856088696#artifacts) |

## Ключевые показатели

| Задачи открыто / закрыто | PR открыто / слито / открытых | Автотесты | CI success | Дефекты (трекер) |
|---|---|---|---|---|
| 13 шт. / 0 шт. | 4 шт. / 3 шт. / 2 шт. | 2 шт. из 2 шт. (100,0 %) | 94,1 % | 1 шт. |

## 📋 Задачи

| ID | Показатель | Значение | Достоверность | Источник |
|---|---|---|---|---|
| F01 | Задачи (issues), созданные за период | **0** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/issues?q=is:issue+created:2026-11-30..2026-12-02) |
| F02 | Задачи, закрытые за период | **0** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/issues?q=is:issue+closed:2026-11-30..2026-12-02) |
| F03 | Открытые задачи на конец периода (02.12.2026) | **13** шт. | восстановлено по истории событий | [ссылка](https://github.com/kokanovaamina93/PetHome/issues) |
| F04 | Открытые задачи с меткой security на конец периода | **3** шт. | восстановлено по истории событий | [ссылка](https://github.com/kokanovaamina93/PetHome/issues?q=is:issue+label:security) |
| F06 | Задачи в работе на конец периода — Колонки «In Progress» и «Blocked» ведутся на доске GitHub Projects. Публичный REST API показывает только факт смены статуса, но не его значение; история значений через API недоступна, поэтому состояние на конец прошлого периода восстановить нельзя. | **нет данных** | невозможно восстановить | [ссылка](https://github.com/kokanovaamina93/PetHome/projects) |
| F07 | Заблокированные задачи на конец периода — Метки «blocked» в репозитории нет. Колонки «In Progress» и «Blocked» ведутся на доске GitHub Projects. Публичный REST API показывает только факт смены статуса, но не его значение; история значений через API недоступна, поэтому состояние на конец прошлого периода восстановить нельзя. | **нет данных** | невозможно восстановить | [ссылка](https://github.com/kokanovaamina93/PetHome/labels) |
| F08 | Изменения статуса карточек на доске GitHub Projects за период — Значение нового статуса в публичном API не передаётся | **0** событий | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/issues/events) |

<details><summary>F03: Открытые задачи на конец периода (02.12.2026)</summary>

  - [#7](https://github.com/kokanovaamina93/PetHome/issues/7) — Добавить фильтрацию животных
  - [#9](https://github.com/kokanovaamina93/PetHome/issues/9) — Добавить просмотр заявок сотрудником
  - [#10](https://github.com/kokanovaamina93/PetHome/issues/10) — Реализовать изменение статуса заявки
  - [#11](https://github.com/kokanovaamina93/PetHome/issues/11) — Добавить комментарии сотрудника
  - [#12](https://github.com/kokanovaamina93/PetHome/issues/12) — Добавить уведомление о статусе заявки
  - [#16](https://github.com/kokanovaamina93/PetHome/issues/16) — Провести тестирование основного сценария
  - [#30](https://github.com/kokanovaamina93/PetHome/issues/30) — PET-14 Одобрение или отклонение заявки
  - [#32](https://github.com/kokanovaamina93/PetHome/issues/32) — PET-16 Редактирование карточки животного
  - [#33](https://github.com/kokanovaamina93/PetHome/issues/33) — PET-17 Управление ролями пользователей
  - [#35](https://github.com/kokanovaamina93/PetHome/issues/35) — [TECH] SEC-01: Проверка авторизации и прав доступа в FastAPI
  - [#36](https://github.com/kokanovaamina93/PetHome/issues/36) — [TECH] SEC-02: Проверка защиты персональных данных PetHome
  - [#37](https://github.com/kokanovaamina93/PetHome/issues/37) — [TECH] SEC-03: Проверка журнала аудита и истории изменений заявок
  - [#46](https://github.com/kokanovaamina93/PetHome/issues/46) — [INC-01] Настроить уведомления Uptime Kuma[TECH]

</details>

<details><summary>F04: Открытые задачи с меткой security на конец периода</summary>

  - [#37](https://github.com/kokanovaamina93/PetHome/issues/37) — [TECH] SEC-03: Проверка журнала аудита и истории изменений заявок
  - [#36](https://github.com/kokanovaamina93/PetHome/issues/36) — [TECH] SEC-02: Проверка защиты персональных данных PetHome
  - [#35](https://github.com/kokanovaamina93/PetHome/issues/35) — [TECH] SEC-01: Проверка авторизации и прав доступа в FastAPI

</details>

## 🔀 Pull Requests

| ID | Показатель | Значение | Достоверность | Источник |
|---|---|---|---|---|
| F09 | Pull requests, открытые за период | **4** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/pulls?q=is:pr+created:2026-11-30..2026-12-02) |
| F10 | Pull requests, слитые (merged) за период | **3** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/pulls?q=is:pr+is:merged) |
| F11 | Открытые pull requests на конец периода | **2** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/pulls) |

<details><summary>F09: Pull requests, открытые за период</summary>

  - [PR #48](https://github.com/kokanovaamina93/PetHome/pull/48) — Create vercel.json
  - [PR #49](https://github.com/kokanovaamina93/PetHome/pull/49) — Create vercel.json
  - [PR #50](https://github.com/kokanovaamina93/PetHome/pull/50) — Rename verccel.json to vercel.json
  - [PR #51](https://github.com/kokanovaamina93/PetHome/pull/51) — ЛЗ 13: PetHome AI Quality Manager + еженедельный отчёт в GitHub Actions

</details>

<details><summary>F10: Pull requests, слитые (merged) за период</summary>

  - [PR #48](https://github.com/kokanovaamina93/PetHome/pull/48) — Create vercel.json
  - [PR #49](https://github.com/kokanovaamina93/PetHome/pull/49) — Create vercel.json
  - [PR #50](https://github.com/kokanovaamina93/PetHome/pull/50) — Rename verccel.json to vercel.json

</details>

<details><summary>F11: Открытые pull requests на конец периода</summary>

  - [PR #38](https://github.com/kokanovaamina93/PetHome/pull/38) — Lab 10: add test coverage to CI
  - [PR #51](https://github.com/kokanovaamina93/PetHome/pull/51) — ЛЗ 13: PetHome AI Quality Manager + еженедельный отчёт в GitHub Actions

</details>

## 🧪 Результаты тестирования

| ID | Показатель | Значение | Достоверность | Источник |
|---|---|---|---|---|
| F21 | Автотесты PetHome на состоянии main c466d4f (конец периода) | **2** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/tree/c466d4f8862027bf0a5989be3c3614dc3b4c658b/tests) |
| F22 | Успешные автотесты | **2** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/tree/c466d4f8862027bf0a5989be3c3614dc3b4c658b/tests) |
| F23 | Неуспешные автотесты (failed + error) | **0** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/tree/c466d4f8862027bf0a5989be3c3614dc3b4c658b/tests) |
| F24 | Доля успешных автотестов | **100,0** % | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/tree/c466d4f8862027bf0a5989be3c3614dc3b4c658b/tests) |

Прогон pytest на коммите [`c466d4f`](https://github.com/kokanovaamina93/PetHome/tree/c466d4f8862027bf0a5989be3c3614dc3b4c658b/tests) · Python 3.12.16 · exit code 0 · passed 2, failed 0, errors 0, skipped 0

<details><summary>Тест-кейсы</summary>

| Тест | Файл | Результат | Время, с |
|---|---|---|---|
| test_backend_main_exists | tests/test_backend.py | passed | 0.0 |
| test_backend_python_syntax | tests/test_backend.py | passed | 0.011 |

</details>

## 🐞 Дефекты

| ID | Показатель | Значение | Достоверность | Источник |
|---|---|---|---|---|
| F05 | Задачи с меткой bug (за всё время) — Дефекты в GitHub меткой bug не оформлялись | **0** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/issues?q=label:bug) |
| F26 | Открытые дефекты в трекере ЛЗ 11 (defect_tracker.csv) — Трекер вне GitHub; дата изменения статуса не ведётся | **1** шт. | состояние файла на 2026-11-18 | [ссылка](data/sources/lz11_defect_tracker.csv (копия ~/Desktop/PetHome_LZ11_Test/docs/uat/defect_tracker.csv)) |
| F27 | Действия после инцидента со сроком в периоде (action_backlog.csv) | **0** шт. | статусы — по состоянию файла на 2026-11-18 | [ссылка](data/sources/lz11_incident_action_backlog.csv (копия ~/Desktop/PetHome_LZ11_Test/docs/incidents/action_backlog.csv)) |

<details><summary>F26: Открытые дефекты в трекере ЛЗ 11 (defect_tracker.csv)</summary>

  - PERF-001 — Медленный ответ каталога при 5000 животных · P1 · Требует анализа · владелец: Не назначен

</details>

## ⚙️ CI/CD

| ID | Показатель | Значение | Достоверность | Источник |
|---|---|---|---|---|
| F12 | Запуски GitHub Actions за период — Из них не завершены на момент загрузки: 1 | **18** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/actions) |
| F13 | Успешные запуски GitHub Actions | **16** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/actions?query=is:success) |
| F14 | Неуспешные запуски GitHub Actions | **1** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/actions?query=is:failure) |
| F15 | Доля успешных запусков GitHub Actions | **94,1** % | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/actions) |
| F16 | Запуски основного конвейера «PetHome CI/CD» (тесты + сборка) — из них неуспешных: 0 | **12** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/actions/workflows/ci.yml) |

<details><summary>F14: Неуспешные запуски GitHub Actions</summary>

  - [run 46851960872](https://github.com/kokanovaamina93/PetHome/actions/runs/46851960872) — PetHome AI Quality Report (LZ13) · 02.12.2026

</details>

## 🚀 Развёртывания

| ID | Показатель | Значение | Достоверность | Источник |
|---|---|---|---|---|
| F17 | Записи GitHub Deployments API за период — Vercel не создаёт записи Deployments в этом репозитории | **0** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/deployments) |
| F18 | Production-развёртывания Vercel (успешный статус на коммите main) | **3** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/commits/main) |
| F19 | Коммиты в ветку main за период (первая линия) | **3** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/commits/main) |
| F20 | Коммиты во всех ветках за период | **13** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/branches) |

<details><summary>F18: Production-развёртывания Vercel (успешный статус на коммите main)</summary>

  - [c466d4f](https://github.com/kokanovaamina93/PetHome/commit/c466d4f8862027bf0a5989be3c3614dc3b4c658b) — Merge pull request #50 from kokanovaamina93/kokanovaamina93-patch-11 · 30.11.2026
  - [3dc15d1](https://github.com/kokanovaamina93/PetHome/commit/3dc15d12dde285bb15a9f71355bd563a21e24ba5) — Merge pull request #49 from kokanovaamina93/kokanovaamina93-patch-10 · 30.11.2026
  - [0087bea](https://github.com/kokanovaamina93/PetHome/commit/0087bea7c2767932c2a2f86d29584b1698d2f2f7) — Merge pull request #48 from kokanovaamina93/kokanovaamina93-patch-9 · 30.11.2026

</details>

## Прочие показатели

| ID | Показатель | Значение | Достоверность | Источник |
|---|---|---|---|---|
| F25 | Замеры качества ИИ за период | **0** шт. | точно | [ссылка](https://github.com/kokanovaamina93/PetHome/blob/lab12-ai-recommender/evals/results/2026-11-24_231857_openai_gpt-oss-20b__gold_v2/metrics.json) |

## 🤖 Полный текст отчёта, сгенерированного ИИ

_Модель `qwen2.5:3b`, промпт V1. Текст приведён без изменений (понижены только уровни заголовков)._

### PetHome — отчёт о качестве: Неделя 30.11–02.12.2026

Промпт V1 · модель qwen2.5:3b (357c53fb659c) · temperature 0.2 · seed 42 · генерация 197.68 с · статус: draft

#### Факты
- Задачи (issues), созданные за период: [F01] 0 шт.
- Задачи, закрытые за период: [F02] 0 шт.
- Открытые задачи на конец периода (02.12.2026): [F03] 13 шт.
- Открытые задачи с меткой security на конец периода: [F04] 3 шт.
- Задачи с меткой bug за всё время: [F05] 0 шт.
- Задачи в работе на конец периода: [F06] нет данных
- Заблокированные задачи на конец периода: [F07] нет данных
- Изменения статуса карточек на доске GitHub Projects за период: [F08] 0 события
- Pull requests, открытые за период: [F09] 4 шт.
- Pull requests, слитые (merged) за период: [F10] 3 шт.
- Открытые pull requests на конец периода: [F11] 2 шт.
- Запуски GitHub Actions за период: [F12] 18 шт.
- Успешные запуски GitHub Actions: [F13] 16 шт.
- Неуспешные запуски GitHub Actions: [F14] 1 шт.
- Доля успешных запусков GitHub Actions: [F15] 94.1 %
- Запуски основного конвейера «PetHome CI/CD» (тесты + сборка): [F16] 12 шт.
- Записи GitHub Deployments API за период: [F17] 0 шт.
- Production-развёртывания Vercel (успешный статус на коммите main): [F18] 3 шт.
- Коммиты в ветку main за период (первая линия): [F19] 3 шт.
- Коммиты во всех ветках за период: [F20] 13 шт.
- Автотесты PetHome на состоянии main c466d4f (конец периода): [F21] 2 шт.
- Успешные автотесты: [F22] 2 шт.
- Неуспешные автотесты (failed + error): [F23] 0 шт.
- Доля успешных автотестов: [F24] 100.0 %
- Замеры качества ИИ за период: [F25] 0 шт.
- Открытые дефекты в трекере ЛЗ 11 (defect_tracker.csv): [F26] 1 шт.
- Действия после инцидента со сроком в периоде (action_backlog.csv): [F27] 0 шт.

#### Рекомендации
- Предлагается провести дополнительное исследование состояния задач в GitHub Projects, чтобы восстановить информацию о задачах в работе и заблокированных задачах.
- Предлагается ввести систему для автоматического отслеживания статуса задач в GitHub Projects, чтобы избежать проблем с восстановлением информации.
- Предлагается улучшить документацию и инструкции по использованию GitHub API для получения информации о статусе задач, чтобы уменьшить трудоемкость восстановления данных.

---
_Раскрытие использования ИИ. Инструмент: Ollama 0.40.19 + qwen2.5:3b (локально), PetHome AI Quality Manager. Назначение: формулировка текста отчёта вокруг готовых чисел; все числа рассчитаны Python-скриптом из GitHub API и файлов проекта, модель чисел не считала. Промпт: V1. Статус проверки: ЧЕРНОВИК: факты ещё не подтверждены человеком. Не отправлять без проверки._

## ⚠️ Выявленные риски

_Выделены правилами Python по фактам (не моделью): неуспешные запуски CI, упавшие тесты, открытые задачи безопасности, открытые дефекты, просроченные действия после инцидента, отсутствие закрытых задач, неполнота данных._

- ⚠️ Неуспешные запуски GitHub Actions за период: 1 шт. [F14]
  - [run 46851960872](https://github.com/kokanovaamina93/PetHome/actions/runs/46851960872) — PetHome AI Quality Report (LZ13) · 02.12.2026
- ⚠️ Открытые задачи безопасности (метка security): 3 шт. [F04]
  - [#37](https://github.com/kokanovaamina93/PetHome/issues/37) — [TECH] SEC-03: Проверка журнала аудита и истории изменений заявок
  - [#36](https://github.com/kokanovaamina93/PetHome/issues/36) — [TECH] SEC-02: Проверка защиты персональных данных PetHome
  - [#35](https://github.com/kokanovaamina93/PetHome/issues/35) — [TECH] SEC-01: Проверка авторизации и прав доступа в FastAPI
- ⚠️ Открытые дефекты в трекере ЛЗ 11: 1 шт. [F26]
  - PERF-001 — Медленный ответ каталога при 5000 животных · P1 · Требует анализа · владелец: Не назначен
- ⚠️ За период не закрыто ни одной задачи при 13 открытых (F03) [F02]
- ℹ️ Неполнота данных: 2 показателя(ей) без значения — F06 Задачи в работе на конец периода, F07 Заблокированные задачи на конец периода. Выводы по ним делать нельзя.

## 💡 Рекомендации для команды

_Сформулированы моделью; это предложения, а не решения. Решение принимает менеджер проекта._

- Предлагается провести дополнительное исследование состояния задач в GitHub Projects, чтобы восстановить информацию о задачах в работе и заблокированных задачах.
- Предлагается ввести систему для автоматического отслеживания статуса задач в GitHub Projects, чтобы избежать проблем с восстановлением информации.
- Предлагается улучшить документацию и инструкции по использованию GitHub API для получения информации о статусе задач, чтобы уменьшить трудоемкость восстановления данных.

## ✅ Статус проверки отчёта человеком

| Параметр | Значение |
|---|---|
| Статус | **черновик, не утверждён** |
| Утверждений в отчёте | 30 |
| Проверено человеком | 0 из 30 |
| Утверждений с автопометками | 1 |
| Замечаний к отчёту в целом | 1 |

<details><summary>Автопометки для проверяющего</summary>

- Превышение объёма: В черновике 274 слов при ограничении 200
- #23: Неуспешные автотесты (failed + error): [F23] 0 шт. — _возможно смешение языков_

</details>

## 📦 Файлы отчёта

Артефакт `pethome-quality-report-6` ([скачать в разделе Artifacts](https://github.com/kokanovaamina93/PetHome/actions/runs/46856088696#artifacts)):

- `SUMMARY.md`
- `auto_flags.json`
- `facts_W_20261130.json`
- `report_001_W_20261130_V1.docx`
- `report_001_W_20261130_V1.md`
- `report_meta.json`
