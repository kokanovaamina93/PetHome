"""SQLite: отчёты, утверждения (журнал проверки), замеры времени, настройки."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  period_id TEXT NOT NULL,
  period_json TEXT NOT NULL,
  prompt_version TEXT NOT NULL,
  model TEXT, model_digest TEXT, ollama_version TEXT,
  temperature REAL, seed INTEGER,
  system_prompt TEXT, user_prompt TEXT,
  facts_json TEXT NOT NULL,
  raw_output TEXT NOT NULL,
  draft_text TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft',          -- draft | reviewed | approved
  reviewer TEXT, approved_at TEXT,
  gen_seconds REAL, review_seconds REAL DEFAULT 0, fix_seconds REAL DEFAULT 0,
  prompt_tokens INTEGER, output_tokens INTEGER,
  experiment INTEGER DEFAULT 0,
  origin TEXT DEFAULT 'ui',                       -- ui | experiment | schedule
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claims (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  report_id INTEGER NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
  idx INTEGER NOT NULL,
  section TEXT,
  text TEXT NOT NULL,
  fact_ids TEXT,
  auto_flags TEXT,
  verdict TEXT DEFAULT 'pending',   -- pending | correct | semantic | stylistic
  error_type TEXT, actual TEXT, source TEXT, fix TEXT,
  checked_by TEXT, checked_at TEXT,
  human_confirmed INTEGER DEFAULT 0, confirmed_by TEXT, confirmed_at TEXT
);
CREATE TABLE IF NOT EXISTS report_issues (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  report_id INTEGER NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
  kind TEXT NOT NULL,            -- semantic | stylistic
  error_type TEXT NOT NULL, description TEXT, actual TEXT, source TEXT, fix TEXT, checked_by TEXT
);
CREATE TABLE IF NOT EXISTS time_entries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,            -- manual | dev
  label TEXT, minutes REAL NOT NULL, entry_date TEXT, note TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def conn():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(config.DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init() -> None:
    with conn() as c:
        c.executescript(SCHEMA)


def rows(sql: str, args: tuple = ()) -> list[dict]:
    with conn() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def one(sql: str, args: tuple = ()) -> dict | None:
    r = rows(sql, args)
    return r[0] if r else None


def execute(sql: str, args: tuple = ()) -> int:
    with conn() as c:
        cur = c.execute(sql, args)
        return cur.lastrowid


def get_setting(key: str, default=None):
    r = one("SELECT value FROM settings WHERE key=?", (key,))
    return json.loads(r["value"]) if r else default


def set_setting(key: str, value) -> None:
    execute("INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value, ensure_ascii=False)))
