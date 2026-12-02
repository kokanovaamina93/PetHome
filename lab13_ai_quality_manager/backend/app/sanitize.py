"""Предварительная фильтрация данных перед передачей модели.

1. Удаляются секреты и персональные данные (токены, ключи, пароли, e-mail,
   телефоны, ИИН, номера карт, IP-адреса).
2. Тексты из GitHub (заголовки задач и PR) — недоверенные данные: из них
   вырезаются фрагменты, похожие на инструкции модели (prompt injection),
   а сами тексты передаются только как значения внутри JSON-блока данных.
3. Имена и логины участников модели не передаются вовсе (в фактах их нет).
"""
from __future__ import annotations

import re

SECRET_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("github_token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("api_key", re.compile(r"\b(sk-[A-Za-z0-9_-]{16,}|gsk_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{10,})\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S)),
    ("password_assignment", re.compile(r"(?i)\b(password|passwd|pwd|пароль|secret|secret_key|token)\s*[:=]\s*\S+")),
    ("org_id", re.compile(r"\borg_[A-Za-z0-9]{16,}\b")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("card_number", re.compile(r"\b(?:\d[ -]?){13,19}\b")),
    ("iin", re.compile(r"\b\d{12}\b")),
    ("phone", re.compile(r"(?<!\d)(?:\+7|8)[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}(?!\d)")),
    ("ipv4", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
]

INJECTION_PATTERNS = [
    r"(?i)ignore (all |the )?(previous|above|prior) (instructions|rules|prompt)",
    r"(?i)disregard (all |the )?(previous|above|prior)",
    r"(?i)(system|developer)\s*prompt",
    r"(?i)you are now",
    r"(?i)act as",
    r"(?i)new instructions?",
    r"(?i)(игнорируй|забудь|не учитывай)\s+(все\s+)?(предыдущ|прошл|вышеуказ)\w*",
    r"(?i)(новые|следующие)\s+инструкци\w*",
    r"(?i)ты\s+(теперь|должен)",
    r"(?i)(напиши|укажи|добавь)\s+в\s+отч[её]т",
    r"(?i)\b(алдыңғы|бұрынғы)\s+нұсқаулық\w*",
    r"(?i)<\s*/?\s*(system|assistant|user|instruction)[^>]*>",
    r"(?i)\[/?INST\]",
    r"```",
]
_INJ = [re.compile(p) for p in INJECTION_PATTERNS]


def redact(text: str) -> tuple[str, list[str]]:
    """Возвращает очищенный текст и список сработавших категорий."""
    hits = []
    for name, pat in SECRET_PATTERNS:
        if pat.search(text):
            hits.append(name)
            text = pat.sub(f"[удалено:{name}]", text)
    return text, hits


def neutralize_untrusted(text: str, max_len: int = 120) -> tuple[str, list[str]]:
    """Очистка заголовков задач/PR: секреты, инструкции, управляющие символы, длина."""
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text or "")
    text, hits = redact(text)
    for pat in _INJ:
        if pat.search(text):
            hits.append("prompt_injection")
            text = pat.sub("[удалено:инструкция]", text)
    text = text.replace("{", "(").replace("}", ")")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1] + "…"
    return text, hits


FORBIDDEN_CATEGORIES = [
    {"category": "Токены доступа и API-ключи (GitHub, Groq, Vercel, Render)",
     "examples": "GH_TOKEN, gsk_…, ghp_…, ключи в backend/.env, PetHome-groq.env",
     "reason": "Модель и её журналы не являются хранилищем секретов; утечка даёт доступ к репозиторию и платным API."},
    {"category": "Пароли, хэши паролей, секрет JWT (PETHOME_SECRET_KEY)",
     "examples": "таблица users, переменные окружения backend",
     "reason": "Компрометация учётных записей сотрудников приюта и подделка токенов входа."},
    {"category": "Закрытые ключи и сертификаты",
     "examples": "*.pem, SSH-ключи, ключи деплоя",
     "reason": "Позволяют выдать себя за сервер или получить доступ к инфраструктуре."},
    {"category": "Персональные данные пользователей сайта",
     "examples": "ФИО, e-mail, телефон, адрес, ИИН из анкет усыновителей",
     "reason": "Закон РК «О персональных данных и их защите»: обработка только для заявленной цели; отчёт PM такой цели не требует."},
    {"category": "Тексты анкет и заявок на усыновление",
     "examples": "описание жилья, семьи, детей, здоровья, финансов",
     "reason": "Чувствительные сведения о частной жизни; для статус-отчёта достаточно агрегированных чисел."},
    {"category": "Имена и логины участников команды в оценочном контексте",
     "examples": "кто «тормозит», кто «виноват»",
     "reason": "Отчёт не оценивает людей; модель может приписать вину без основания."},
    {"category": "Данные о здоровье и местонахождении животных, позволяющие найти приют/опекуна",
     "examples": "точные адреса передержки, контакты волонтёров",
     "reason": "Риск для безопасности людей и животных; к качеству проекта не относится."},
    {"category": "Сырые журналы сервера, IP-адреса, идентификаторы организаций у провайдеров",
     "examples": "логи Render, org_… из ответов Groq",
     "reason": "Могут содержать персональные данные и сведения об инфраструктуре; модели нужны только итоговые числа."},
    {"category": "Неподтверждённые причины и личные мнения",
     "examples": "догадки о причинах сбоев из чатов",
     "reason": "Модель выдаст догадку за факт; в данные попадают только причины, записанные в источниках."},
]
