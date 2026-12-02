"""Архитектуралық схема: docs/img/architecture.png"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "docs" / "img" / "architecture.png"
fig, ax = plt.subplots(figsize=(13, 7.2), dpi=160)
ax.set_xlim(0, 130)
ax.set_ylim(0, 72)
ax.axis("off")


def box(x, y, w, h, title, lines, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=2", fc=color, ec="#334155", lw=1.2))
    ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="top", fontsize=10.5, weight="bold", color="#0f172a")
    ax.text(x + w / 2, y + h - 7.2, "\n".join(lines), ha="center", va="top", fontsize=8.4, color="#1e293b", linespacing=1.35)


def arrow(x1, y1, x2, y2, label=""):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.4))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 1.3, label, ha="center", fontsize=7.6, color="#334155")


box(2, 48, 26, 21, "Дереккөздер", ["GitHub API: issues, PR,", "events, Actions, statuses", "git клон + Wiki", "ЛЗ 11: UAT, инциденттер", "ЛЗ 12: evals метрикалары"], "#dbeafe")
box(36, 48, 27, 21, "Python: деректер жинау", ["collector/github.py (кэш, ETag)", "tests_runner.py (pytest", "коммиттерде, worktree)", "local.py (CSV/JSON)"], "#e0e7ff")
box(71, 48, 27, 21, "Python: фактілер сөздігі", ["facts.py — БАРЛЫҚ сандар", "F01…Fnn + дереккөз + әдіс", "«нет данных» + себебі", "verify_primary.py — тәуелсіз", "қайта есептеу"], "#ede9fe")
box(104, 48, 24, 21, "Сүзгі", ["sanitize.py:", "құпиялар, ДЖД", "prompt injection", "аты-жөндер берілмейді"], "#fee2e2")
box(104, 18, 24, 21, "Ollama (localhost)", ["qwen2.5:3b", "temperature 0.2, seed 42", "Промпт V1 / V2", "тек мәтін құрастырады"], "#dcfce7")
box(71, 18, 27, 21, "Тексеру", ["claims.py: бекітулерге бөлу,", "автобелгілер", "Error Journal: үкім, түрі,", "дереккөз, түзету", "Адам растайды"], "#fef9c3")
box(36, 18, 27, 21, "FastAPI + SQLite", ["reports, claims,", "report_issues, time_entries", "Word (python-docx)", "Excel (openpyxl)"], "#e2e8f0")
box(2, 18, 26, 21, "React дашборд", ["Vite + Tailwind + Recharts", "8 бет: Overview … Settings", "START_MAC.command", "http://127.0.0.1:8010"], "#cffafe")
box(10, 1.5, 110, 11, "GitHub Actions: weekly-status.yml",
    ["жұма 10:00 UTC + workflow_dispatch · Ollama CI ішінде немесе self-hosted runner · артефакт: md, docx, facts.json"], "#f1f5f9")
arrow(28, 58.5, 36, 58.5, "сұраулар")
arrow(63, 58.5, 71, 58.5)
arrow(98, 58.5, 104, 58.5, "JSON")
arrow(116, 48, 116, 39, "тек фактілер")
arrow(104, 28.5, 98, 28.5, "черновик")
arrow(71, 28.5, 63, 28.5)
arrow(36, 28.5, 28, 28.5, "REST /api")
arrow(65, 12.5, 65, 18)
OUT.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(OUT, bbox_inches="tight", facecolor="white")
print(OUT)
