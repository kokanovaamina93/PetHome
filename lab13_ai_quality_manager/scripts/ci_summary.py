"""Markdown-страница для GitHub Actions Summary ($GITHUB_STEP_SUMMARY).

python scripts/ci_summary.py reports/ci/<дата>  >> "$GITHUB_STEP_SUMMARY"

Берёт только файлы, созданные weekly_status.py в этом запуске:
report_meta.json, facts_<период>.json, report_*.md, auto_flags.json.
Ничего не досчитывает «на глаз»: каждое число — значение факта Fxx с источником.
Если показателя нет — выводится «нет данных» и причина из словаря фактов.
Риски выделяются явными правилами по фактам (не моделью), правила перечислены в RISK_RULES.
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TZ = timezone(timedelta(hours=5))  # часовой пояс команды (UTC+5), как в config.TEAM_TZ
NO_DATA = "нет данных"


def esc(text) -> str:
    """Текст из GitHub/модели — данные: экранируем разметку таблиц и HTML."""
    s = "" if text is None else str(text)
    return s.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ")


def fmt_val(f: dict) -> str:
    v = f["value"]
    if v == NO_DATA or v is None:
        return f"**{NO_DATA}**"
    if isinstance(v, float):
        v = f"{v:.1f}".replace(".", ",")
    unit = f.get("unit") or ""
    return f"**{v}** {unit}".strip()


def fmt_dt(iso: str | None) -> str:
    if not iso:
        return NO_DATA
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return f"{d.astimezone(TZ):%d.%m.%Y %H:%M} (UTC+5) · {d.astimezone(timezone.utc):%H:%M} UTC"


def fact_table(facts: list[dict]) -> list[str]:
    out = ["| ID | Показатель | Значение | Достоверность | Источник |", "|---|---|---|---|---|"]
    for f in facts:
        note = f" — {esc(f['note'])}" if f.get("note") else ""
        out.append(f"| {f['id']} | {esc(f['label'])}{note} | {fmt_val(f)} | {esc(f.get('reliability'))} "
                   f"| [ссылка]({f['source']}) |")
    return out


def item_list(f: dict, limit: int = 15) -> list[str]:
    items = f.get("items") or []
    out = []
    for it in items[:limit]:
        ref = esc(it.get("ref"))
        ref = f"[{ref}]({it['url']})" if it.get("url") else ref
        date = f" · {esc(it['date'])}" if it.get("date") else ""
        out.append(f"  - {ref} — {esc(it.get('title'))}{date}")
    if len(items) > limit:
        out.append(f"  - … ещё {len(items) - limit} (полный список — в facts JSON артефакта)")
    return out


def details(title: str, lines: list[str]) -> list[str]:
    if not lines:
        return []
    return ["", f"<details><summary>{esc(title)}</summary>", "", *lines, "", "</details>"]


def num(f: dict | None):
    if not f:
        return None
    v = f["value"]
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


# Правило: (id факта, условие, текст риска). Риск выводится только при выполнении условия.
RISK_RULES = [
    ("F14", lambda v, F: v and v > 0, "Неуспешные запуски GitHub Actions за период: {v}"),
    ("F23", lambda v, F: v and v > 0, "Неуспешные автотесты PetHome на конец периода: {v}"),
    ("F04", lambda v, F: v and v > 0, "Открытые задачи безопасности (метка security): {v}"),
    ("F26", lambda v, F: v and v > 0, "Открытые дефекты в трекере ЛЗ 11: {v}"),
    ("F27", lambda v, F: v and v > 0, "Действия после инцидента со сроком в периоде: {v}"),
    ("F02", lambda v, F: v == 0 and (num(F.get("F03")) or 0) > 0,
     "За период не закрыто ни одной задачи при {open} открытых (F03)"),
]


def risks(F: dict) -> list[str]:
    out = []
    for fid, cond, text in RISK_RULES:
        f = F.get(fid)
        v = num(f)
        if f is None or v is None or not cond(v, F):
            continue
        line = f"- ⚠️ {text.format(v=fmt_val(f).replace('**', ''), open=num(F.get('F03')))} [{fid}]"
        out.append(line)
        out.extend(item_list(f, limit=8))
    gaps = [f for f in F.values() if f["value"] == NO_DATA]
    if gaps:
        out.append(f"- ℹ️ Неполнота данных: {len(gaps)} показателя(ей) без значения — "
                   + ", ".join(f"{f['id']} {esc(f['label'])}" for f in gaps)
                   + ". Выводы по ним делать нельзя.")
    return out


def demote(md: str) -> str:
    """Заголовки отчёта модели опускаем на 2 уровня, HTML экранируем."""
    lines = []
    for ln in md.splitlines():
        ln = ln.replace("<", "&lt;").replace(">", "&gt;")
        lines.append("##" + ln if ln.startswith("#") else ln)
    return "\n".join(lines)


def section(md: str, name: str) -> list[str]:
    m = re.search(rf"^##\s*{name}\s*$(.*?)(?=^##\s|^---\s*$|\Z)", md, re.S | re.M)
    return [ln.strip() for ln in m.group(1).splitlines() if ln.strip().startswith("-")] if m else []


def build(out_dir: Path) -> str:
    meta = json.loads((out_dir / "report_meta.json").read_text("utf-8"))
    fdoc = json.loads(next(out_dir.glob("facts_*.json")).read_text("utf-8"))
    report_md = next(out_dir.glob("report_*.md")).read_text("utf-8")
    flags = json.loads((out_dir / "auto_flags.json").read_text("utf-8"))
    F = {f["id"]: f for f in fdoc["facts"]}
    by_group: dict[str, list] = {}
    for f in fdoc["facts"]:
        by_group.setdefault(f["group"], []).append(f)

    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    repo = os.environ.get("GITHUB_REPOSITORY")
    run_id = os.environ.get("GITHUB_RUN_ID")
    run_url = f"{server}/{repo}/actions/runs/{run_id}" if repo and run_id else None
    p = meta["period"]
    st = meta.get("stats") or {}
    approved = meta.get("status") == "approved"

    L = ["# 🐾 PetHome AI Quality Report", ""]
    if approved:
        L += ["> ✅ **Отчёт утверждён человеком.**", ""]
    else:
        L += ["> [!WARNING]",
              "> **Черновик — не проверен человеком.** Числа рассчитаны Python-скриптом из GitHub API и файлов "
              "проекта; текст сформулирован моделью. Перед отправкой ответственный проверяет каждое утверждение "
              "по ссылкам и утверждает отчёт в PetHome AI Quality Manager.", ""]

    L += ["| Параметр | Значение |", "|---|---|",
          f"| Отчётный период | **{esc(p['title'])}** ({p['start']} — {p['end']}, UTC+5) |",
          f"| Дата генерации | {fmt_dt(meta.get('generated_utc'))} |",
          f"| Данные GitHub загружены | {fmt_dt(fdoc.get('github_fetched_utc'))} |",
          f"| Модель Ollama | `{esc(meta.get('model'))}` · digest `{esc(meta.get('model_digest'))}` · "
          f"Ollama {esc(meta.get('ollama_version') or NO_DATA)} · temperature {meta.get('temperature')} · seed {meta.get('seed')} |",
          f"| Промпт | {esc(meta.get('prompt_version'))} |",
          f"| Время генерации | {meta.get('gen_seconds')} с · {meta.get('word_count')} слов |",
          f"| Репозиторий | {fdoc.get('repo')} |"]
    if run_url:
        L.append(f"| Запуск | [{run_id}]({run_url}) · файлы — в разделе [Artifacts]({run_url}#artifacts) |")
    if meta.get("collect_errors"):
        L.append(f"| Предупреждения сбора | {esc(json.dumps(meta['collect_errors'], ensure_ascii=False))} |")

    # Ключевые показатели одной строкой
    def v(fid):
        return fmt_val(F[fid]).replace("**", "") if fid in F else NO_DATA
    L += ["", "## Ключевые показатели", "",
          "| Задачи открыто / закрыто | PR открыто / слито / открытых | Автотесты | CI success | Дефекты (трекер) |",
          "|---|---|---|---|---|",
          f"| {v('F03')} / {v('F02')} | {v('F09')} / {v('F10')} / {v('F11')} | "
          f"{v('F22')} из {v('F21')} ({v('F24')}) | {v('F15')} | {v('F26')} |"]

    sections = [("📋 Задачи", "Задачи", ["F03", "F04"]),
                ("🔀 Pull Requests", "Pull requests", ["F09", "F10", "F11"]),
                ("🧪 Результаты тестирования", "Тестирование", []),
                ("🐞 Дефекты", "Дефекты", ["F26"]),
                ("⚙️ CI/CD", "CI/CD", ["F14"]),
                ("🚀 Развёртывания", "Развёртывания", ["F18"])]
    used = set()
    for title, group, with_items in sections:
        facts = by_group.get(group, [])
        used.add(group)
        if not facts:
            continue
        L += ["", f"## {title}", "", *fact_table(facts)]
        for fid in with_items:
            if fid in F and F[fid].get("items"):
                L += details(f"{fid}: {F[fid]['label']}", item_list(F[fid]))
        if group == "Тестирование":
            t = fdoc.get("tests") or {}
            if t:
                cases = [f"| {esc(c['name'])} | {esc(c['file'])} | {c['status']} | {c['time_s']} |" for c in t.get("cases", [])]
                L += ["", f"Прогон pytest на коммите [`{t['sha'][:7]}`]({t.get('source')}) · Python {t.get('python')} · "
                          f"exit code {t.get('exit_code')} · passed {t.get('passed')}, failed {t.get('failed')}, "
                          f"errors {t.get('errors')}, skipped {t.get('skipped')}"]
                L += details("Тест-кейсы", ["| Тест | Файл | Результат | Время, с |", "|---|---|---|---|", *cases])
    rest = [f for g, fs in by_group.items() if g not in used for f in fs]
    if rest:
        L += ["", "## Прочие показатели", "", *fact_table(rest)]

    L += ["", "## 🤖 Полный текст отчёта, сгенерированного ИИ", "",
          f"_Модель `{esc(meta.get('model'))}`, промпт {esc(meta.get('prompt_version'))}. Текст приведён без изменений (понижены только уровни заголовков)._", "",
          demote(report_md)]

    rk = risks(F)
    L += ["", "## ⚠️ Выявленные риски", "",
          "_Выделены правилами Python по фактам (не моделью): неуспешные запуски CI, упавшие тесты, открытые задачи "
          "безопасности, открытые дефекты, просроченные действия после инцидента, отсутствие закрытых задач, "
          "неполнота данных._", ""]
    L += rk if rk else ["Правилами рисков не выявлено: 0."]

    recs = section(report_md, "Рекомендации")
    L += ["", "## 💡 Рекомендации для команды", "",
          "_Сформулированы моделью; это предложения, а не решения. Решение принимает менеджер проекта._", ""]
    L += recs if recs else [f"Модель не дала рекомендаций ({NO_DATA})."]

    issues = flags.get("report_issues") or []
    claims_f = flags.get("claims") or []
    L += ["", "## ✅ Статус проверки отчёта человеком", "",
          "| Параметр | Значение |", "|---|---|",
          f"| Статус | **{'утверждён' if approved else 'черновик, не утверждён'}** |",
          f"| Утверждений в отчёте | {st.get('claims', NO_DATA)} |",
          f"| Проверено человеком | {st.get('human_confirmed', 0)} из {st.get('claims', NO_DATA)} |",
          f"| Утверждений с автопометками | {meta.get('auto_flagged_claims', len(claims_f))} |",
          f"| Замечаний к отчёту в целом | {len(issues)} |"]
    auto = [f"- {esc(i.get('error_type'))}: {esc(i.get('description'))}" for i in issues]
    auto += [f"- #{c['idx']}: {esc(c['text'])} — _{esc('; '.join(c['flags']))}_" for c in claims_f]
    L += details("Автопометки для проверяющего", auto)

    L += ["", "## 📦 Файлы отчёта", "",
          f"Артефакт `pethome-quality-report-{os.environ.get('GITHUB_RUN_NUMBER', 'N')}`"
          + (f" ([скачать в разделе Artifacts]({run_url}#artifacts))" if run_url else "") + ":", ""]
    L += [f"- `{p.name}`" for p in sorted(out_dir.iterdir()) if p.is_file()]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    dirs = [Path(a) for a in sys.argv[1:]] or sorted(Path("reports/ci").glob("*/"))
    sys.stdout.write(build(dirs[-1]))
