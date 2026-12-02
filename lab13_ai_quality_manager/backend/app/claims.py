"""Разбиение черновика на утверждения и автоматические проверки-подсказки.

Автоматика только помечает подозрительные места (число не найдено в указанном
факте, нет ссылки, оценочное слово…). Вердикт по каждому утверждению ставит
проверяющий; вердикт сохраняется в журнале вместе с фактическим значением и
ссылкой на первичный источник.
"""
from __future__ import annotations

import json
import re

EVALUATIVE = [
    "отлично", "отличн", "успешно справ", "значительн", "существенн", "стабильн", "критичн", "критическ",
    "хорош", "плох", "эффективн", "высок", "низк", "впечатля", "заметн", "серьёзн", "серьезн",
    "к сожалению", "удачн", "неудачн", "активн", "продуктивн", "прогресс", "улучшен", "ухудшен",
    "проблемн", "всего лишь", "только", "целых",
]
ID_RE = re.compile(r"F\d{2}")
NUM_RE = re.compile(r"(?<![A-Za-zА-Яа-я#])\d+(?:[.,]\d+)?")
HASH_RE = re.compile(r"\b[0-9a-f]{7,40}\b")
DATE_RE = re.compile(r"\b\d{1,2}\.\d{1,2}(?:\.\d{2,4})?\b")

ERROR_TYPES = {
    "semantic": [
        "Придуманное число", "Неверное число", "Придуманная дата", "Придуманная причина",
        "Искажение смысла факта", "«Нет данных» заменено значением", "Рекомендация выдана за факт",
        "Догадка выдана за факт", "Пропущено ограничение факта",
    ],
    "stylistic": [
        "Оценочное слово", "Нет ссылки на факт", "Неверная ссылка на факт", "Нарушение формата",
        "Превышение объёма", "Дословный пересказ без обобщения", "Смешение языков", "Неудачная формулировка",
        "Повтор", "Число вычислено моделью",
    ],
}


def split_claims(text: str) -> list[dict]:
    """Строки-пункты списка и предложения абзацев с учётом раздела (## …)."""
    section = "Без раздела"
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            section = line.lstrip("#").strip() or section
            continue
        if re.match(r"^(\*\*|__)?(Раскрытие|Отчёт подготовлен)", line):
            continue
        line = re.sub(r"^([-*•]|\d+[.)])\s+", "", line)
        if line.startswith("|") or set(line) <= set("-|: "):
            continue
        parts = [line] if len(line) < 260 else re.split(r"(?<=[.!?])\s+(?=[А-ЯA-Z])", line)
        for part in parts:
            part = part.strip()
            if part:
                out.append({"section": section, "text": part})
    return out


def _numbers(s: str) -> list[str]:
    s = ID_RE.sub(" ", s)
    s = HASH_RE.sub(" ", s)
    return [n.replace(",", ".") for n in NUM_RE.findall(s)]


def _fact_text(f: dict) -> str:
    parts = [str(f.get("label", "")), str(f.get("value", "")), str(f.get("note", ""))]
    for it in f.get("items", []):
        parts += [str(v) for v in it.values()]
    return " ".join(parts)


def _num_in(n: str, text: str) -> bool:
    nums = {x.replace(",", ".") for x in NUM_RE.findall(HASH_RE.sub(" ", text))}
    if n in nums:
        return True
    try:
        v = float(n)
        return any(abs(float(x) - v) < 1e-9 for x in nums)
    except ValueError:
        return False


def auto_check(claim: dict, facts: list[dict]) -> dict:
    fid = ID_RE.findall(claim["text"])
    by_id = {f["id"]: f for f in facts}
    flags = []
    is_reco = "рекоменд" in claim["section"].lower()
    if not fid and not is_reco:
        flags.append("нет ссылки на факт")
    unknown = [i for i in fid if i not in by_id]
    if unknown:
        flags.append(f"несуществующий id: {', '.join(unknown)}")
    ref_text = " ".join(_fact_text(by_id[i]) for i in fid if i in by_id)
    all_text = " ".join(_fact_text(f) for f in facts)
    for n in _numbers(claim["text"]):
        if fid and not _num_in(n, ref_text):
            flags.append(f"число {n} не найдено в указанных фактах"
                         + (" (есть в других фактах)" if _num_in(n, all_text) else ""))
        elif not fid and not _num_in(n, all_text):
            flags.append(f"число {n} отсутствует в данных")
    low = claim["text"].lower()
    ev = [w for w in EVALUATIVE if w in low]
    if ev:
        flags.append("оценочные слова: " + ", ".join(ev))
    if is_reco and not low.startswith("предлагается"):
        flags.append("рекомендация не начинается с «Предлагается»")
    for i in fid:
        f = by_id.get(i)
        if f and f["value"] == "нет данных" and "нет данных" not in low:
            flags.append(f"{i} = «нет данных», а в утверждении этого нет")
    if re.search(r"[A-Za-z]{4,}", ID_RE.sub("", claim["text"])) and not re.search(
            r"(GitHub|Actions|CI|CD|Vercel|Deploy|pull|request|main|issues?|security|bug|pytest|feature|lab|dora|ADR|macro|F1|UAT|Projects|In Progress|Blocked|Kuma|Uptime|merged|Render|API|PetHome|csv|tracker|defect|backlog|action|baseline|Zero|Few|shot|commit|ci\.yml|Wiki)", claim["text"]):
        flags.append("возможно смешение языков")
    return {"fact_ids": fid, "flags": flags}


def report_level_checks(text: str) -> list[dict]:
    words = len(re.findall(r"\w+", ID_RE.sub("", text)))
    issues = []
    if words > 200:
        issues.append({"kind": "stylistic", "error_type": "Превышение объёма",
                       "description": f"В черновике {words} слов при ограничении 200"})
    if "## Факты" not in text and "Факты" not in text:
        issues.append({"kind": "stylistic", "error_type": "Нарушение формата",
                       "description": "Нет раздела «Факты»"})
    if "Рекомендац" not in text:
        issues.append({"kind": "stylistic", "error_type": "Нарушение формата",
                       "description": "Нет раздела «Рекомендации»"})
    return issues


def word_count(text: str) -> int:
    return len(re.findall(r"\w+", ID_RE.sub("", text)))


def dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False)
