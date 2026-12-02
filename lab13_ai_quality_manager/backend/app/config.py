"""Общие настройки PetHome AI Quality Manager.

Секреты (GH_TOKEN) читаются только из переменных окружения или из файла .env
в корне модуля, который исключён из git. В коде секретов нет.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
CACHE = DATA / "cache"
SOURCES = DATA / "sources"
REPORTS_DIR = ROOT / "reports"
DB_PATH = DATA / "quality_manager.db"
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def _load_dotenv() -> None:
    env = ROOT / ".env"
    if not env.is_file():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()

GITHUB_OWNER = os.getenv("PETHOME_GH_OWNER", "kokanovaamina93")
GITHUB_REPO = os.getenv("PETHOME_GH_REPO", "PetHome")
GITHUB_API = "https://api.github.com"
REPO_URL = f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
LLM_SEED = int(os.getenv("LLM_SEED", "42"))

# Часовой пояс команды: коммиты в репозитории записаны с +05:00.
TEAM_TZ = timezone(timedelta(hours=5))


def gh_token() -> str | None:
    """Токен GitHub (необязателен: репозиторий публичный)."""
    return os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN") or None


@dataclass(frozen=True)
class Period:
    id: str
    title: str
    start: date  # включительно
    end: date  # включительно
    note: str

    @property
    def start_dt(self) -> datetime:
        return datetime(self.start.year, self.start.month, self.start.day, tzinfo=TEAM_TZ)

    @property
    def end_dt(self) -> datetime:
        e = self.end + timedelta(days=1)
        return datetime(e.year, e.month, e.day, tzinfo=TEAM_TZ)

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "note": self.note,
        }


PERIOD_NOTE = (
    "В репозитории PetHome спринты (milestones) не заведены. Отчётный период — "
    "двухнедельное окно с понедельника по воскресенье по времени команды (UTC+5)."
)

# Два последних завершённых двухнедельных периода на дату выполнения ЛЗ 13 (30.11.2026).
PERIODS: list[Period] = [
    Period("S1", "Период 1: 02.11–15.11.2026", date(2026, 11, 2), date(2026, 11, 15), PERIOD_NOTE),
    Period("S2", "Период 2: 16.11–29.11.2026", date(2026, 11, 16), date(2026, 11, 29), PERIOD_NOTE),
]


def period_by_id(pid: str) -> Period:
    for p in PERIODS:
        if p.id == pid:
            return p
    raise KeyError(pid)


def custom_period(start: str, end: str) -> Period:
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    if e < s:
        raise ValueError("Дата окончания раньше даты начала")
    return Period(f"C_{s:%Y%m%d}_{e:%Y%m%d}", f"Период {s:%d.%m}–{e:%d.%m.%Y}", s, e, PERIOD_NOTE)


def week_to_date(today: date | None = None) -> Period:
    """Текущая неделя с понедельника по день запуска (по пятницам — пн–пт).

    Используется при запуске по расписанию GitHub Actions.
    """
    today = today or datetime.now(TEAM_TZ).date()
    start = today - timedelta(days=today.weekday())
    return Period(
        f"W_{start:%Y%m%d}",
        f"Неделя {start:%d.%m}–{today:%d.%m.%Y}",
        start,
        today,
        "Еженедельный отчёт: с понедельника по день запуска (UTC+5).",
    )
