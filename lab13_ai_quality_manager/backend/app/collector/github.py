"""Сбор данных из GitHub API и из локального клона репозитория PetHome.

Сырые ответы API сохраняются в data/cache/github/ (вместе со временем загрузки),
чтобы любую цифру отчёта можно было перепроверить по сохранённому ответу.
Если лимит запросов исчерпан или нет сети, используется последний кэш,
и это явно отмечается в метаданных.
"""
from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from .. import config

CACHE = config.CACHE / "github"
REPO_DIR = config.RAW / "repo"
WIKI_DIR = config.RAW / "wiki"


def _headers(etag: str | None = None) -> dict:
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
         "User-Agent": "pethome-ai-quality-manager"}
    tok = config.gh_token()
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    if etag:
        h["If-None-Match"] = etag
    return h


def _cache_path(name: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    return CACHE / f"{name}.json"


def _read_cache(name: str) -> dict | None:
    p = _cache_path(name)
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def _write_cache(name: str, url: str, data, etag: str | None) -> dict:
    rec = {"url": url, "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "etag": etag, "data": data}
    _cache_path(name).write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def fetch(name: str, path: str, params: dict | None = None, paginate: bool = True,
          offline: bool = False) -> dict:
    """GET с пагинацией и кэшем. Возвращает {data, fetched_utc, from_cache, error}."""
    cached = _read_cache(name)
    if offline and cached:
        return {**cached, "from_cache": True, "error": None}
    url = f"{config.GITHUB_API}/repos/{config.GITHUB_OWNER}/{config.GITHUB_REPO}{path}"
    params = dict(params or {})
    if paginate:
        params.setdefault("per_page", 100)
    items: list | dict = []
    etag = None
    next_url: str | None = url
    first = True
    try:
        while next_url:
            r = requests.get(next_url, headers=_headers(cached.get("etag") if (cached and first) else None),
                             params=params if first else None, timeout=30)
            if r.status_code == 304 and cached:
                return {**cached, "from_cache": True, "error": None, "not_modified": True}
            if r.status_code in (403, 429) and cached:
                return {**cached, "from_cache": True,
                        "error": f"GitHub API {r.status_code}: лимит запросов, использован кэш"}
            r.raise_for_status()
            body = r.json()
            if first:
                etag = r.headers.get("ETag")
            first = False
            if not paginate:
                items = body
                break
            if isinstance(body, dict):
                # /actions/runs возвращает {"total_count", "workflow_runs"}
                key = next(k for k, v in body.items() if isinstance(v, list))
                items = (items or []) + body[key]  # type: ignore[operator]
            else:
                items = (items or []) + body  # type: ignore[operator]
            next_url = r.links.get("next", {}).get("url")
    except (requests.RequestException, StopIteration) as exc:
        if cached:
            return {**cached, "from_cache": True, "error": f"{type(exc).__name__}: {exc}"[:300]}
        raise
    rec = _write_cache(name, url, items, etag)
    return {**rec, "from_cache": False, "error": None}


def rate_limit() -> dict:
    try:
        r = requests.get(f"{config.GITHUB_API}/rate_limit", headers=_headers(), timeout=15)
        core = r.json()["resources"]["core"]
        return {"ok": True, "limit": core["limit"], "remaining": core["remaining"],
                "reset_utc": datetime.fromtimestamp(core["reset"], timezone.utc).isoformat(),
                "authenticated": bool(config.gh_token())}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:200], "authenticated": bool(config.gh_token())}


# ------------------------------------------------------------------ git clone
def _git(*args: str, cwd: Path = REPO_DIR) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def sync_clone() -> dict:
    """Клонирует или обновляет локальную копию репозитория и Wiki (только чтение)."""
    out = {}
    for d, url in ((REPO_DIR, f"{config.REPO_URL}.git"), (WIKI_DIR, f"{config.REPO_URL}.wiki.git")):
        try:
            if (d / ".git").is_dir():
                _git("fetch", "-q", "--all", "--prune", cwd=d)
                if d == WIKI_DIR:
                    _git("reset", "-q", "--hard", "origin/HEAD", cwd=d)
            else:
                d.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(["git", "clone", "-q", url, str(d)], check=True, capture_output=True)
            out[d.name] = "ok"
        except subprocess.CalledProcessError as exc:
            out[d.name] = f"ошибка: {exc.stderr[:200] if exc.stderr else exc}"
    return out


def main_commits(since: datetime, until: datetime) -> list[dict]:
    """Коммиты первой линии main (слияния и прямые коммиты) в периоде."""
    fmt = "%H%x1f%h%x1f%cI%x1f%an%x1f%s"
    raw = _git("log", "--first-parent", "origin/main", f"--since={since.isoformat()}",
               f"--until={until.isoformat()}", f"--format={fmt}")
    res = []
    for line in raw.strip().splitlines():
        sha, short, ci, author, subj = line.split("\x1f")
        res.append({"sha": sha, "short": short, "committed": ci, "author": author, "subject": subj,
                    "url": f"{config.REPO_URL}/commit/{sha}"})
    return res


def all_commits(since: datetime, until: datetime) -> list[dict]:
    fmt = "%H%x1f%h%x1f%cI%x1f%an%x1f%s"
    raw = _git("log", "--all", f"--since={since.isoformat()}", f"--until={until.isoformat()}",
               f"--format={fmt}")
    res = []
    for line in raw.strip().splitlines():
        sha, short, ci, author, subj = (line.split("\x1f") + [""] * 5)[:5]
        res.append({"sha": sha, "short": short, "committed": ci, "author": author, "subject": subj})
    return res


def last_main_commit_before(until: datetime) -> str | None:
    raw = _git("rev-list", "-1", f"--before={until.isoformat()}", "origin/main").strip()
    return raw or None


def branches_with_commits(since: datetime, until: datetime) -> list[dict]:
    """Удалённые ветки и их последний коммит внутри периода."""
    out = []
    refs = _git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin").split()
    for ref in refs:
        if ref in ("origin/HEAD", "origin"):
            continue
        sha = _git("rev-list", "-1", f"--since={since.isoformat()}", f"--before={until.isoformat()}", ref).strip()
        if sha:
            out.append({"name": ref.removeprefix("origin/"), "sha": sha})
    return out


def tests_differ(sha_a: str, sha_b: str) -> bool:
    r = subprocess.run(["git", "diff", "--quiet", sha_a, sha_b, "--", "tests"], cwd=REPO_DIR)
    return r.returncode == 1


def is_merged_before(sha: str, until: datetime) -> bool:
    main_at = last_main_commit_before(until)
    if not main_at:
        return False
    r = subprocess.run(["git", "merge-base", "--is-ancestor", sha, main_at], cwd=REPO_DIR)
    return r.returncode == 0


def commit_statuses(shas: list[str], offline: bool = False) -> dict:
    """Статусы коммитов (контекст Vercel = развёртывание сайта)."""
    res = {}
    for sha in shas:
        cached = _read_cache(f"status_{sha[:12]}")
        if cached:  # статус старого коммита не меняется — повторно не запрашиваем
            res[sha] = {**cached, "from_cache": True, "error": None}
            continue
        try:
            res[sha] = fetch(f"status_{sha[:12]}", f"/commits/{sha}/status", paginate=False, offline=offline)
        except Exception as exc:  # noqa: BLE001 — лимит API/нет сети: статус неизвестен
            res[sha] = {"data": None, "error": str(exc)[:200]}
        time.sleep(0.05)
    return res


def collect_all(offline: bool = False) -> dict:
    """Загружает все нужные коллекции. Возвращает метаданные загрузки."""
    meta: dict = {"started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "authenticated": bool(config.gh_token()), "items": {}}
    if not offline:
        meta["clone"] = sync_clone()
    jobs = {
        "issues": ("/issues", {"state": "all"}),
        "pulls": ("/pulls", {"state": "all"}),
        "issue_events": ("/issues/events", {}),
        "issue_comments": ("/issues/comments", {}),
        "actions_runs": ("/actions/runs", {}),
        "deployments": ("/deployments", {}),
        "milestones": ("/milestones", {"state": "all"}),
        "labels": ("/labels", {}),
        "releases": ("/releases", {}),
    }
    for name, (path, params) in jobs.items():
        try:
            r = fetch(name, path, params, offline=offline)
            meta["items"][name] = {"count": len(r["data"]), "fetched_utc": r["fetched_utc"],
                                   "from_cache": r.get("from_cache", False), "error": r.get("error")}
        except Exception as exc:  # noqa: BLE001
            meta["items"][name] = {"count": None, "error": str(exc)[:300]}
    if config.gh_token() and not offline:
        meta["project_status"] = fetch_project_statuses()
    meta["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (CACHE / "_collect_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
    return meta


def load(name: str) -> dict:
    c = _read_cache(name)
    if c is None:
        raise FileNotFoundError(f"Нет кэша GitHub для «{name}». Запустите сбор данных.")
    return c


# --------------------------------------------------- GitHub Projects (GraphQL)
PROJECT_QUERY = """
query($owner:String!, $repo:String!, $after:String) {
  repository(owner:$owner, name:$repo) {
    issues(first:100, after:$after) {
      pageInfo { hasNextPage endCursor }
      nodes { number title state
        projectItems(first:5) { nodes { project { title }
          fieldValueByName(name:"Status") { ... on ProjectV2ItemFieldSingleSelectValue { name updatedAt } } } } }
    }
  }
}"""


def fetch_project_statuses() -> dict:
    """Текущие значения колонки Status на доске GitHub Projects.

    Работает только с токеном (публичный REST API скрывает значения статуса).
    История значений через API недоступна, поэтому это состояние «на момент загрузки».
    """
    tok = config.gh_token()
    if not tok:
        return {"ok": False, "error": "нет токена"}
    result, after = [], None
    try:
        while True:
            r = requests.post(f"{config.GITHUB_API}/graphql", timeout=30,
                              headers={"Authorization": f"Bearer {tok}"},
                              json={"query": PROJECT_QUERY, "variables": {
                                  "owner": config.GITHUB_OWNER, "repo": config.GITHUB_REPO, "after": after}})
            body = r.json()
            if "errors" in body:
                return {"ok": False, "error": json.dumps(body["errors"], ensure_ascii=False)[:300]}
            iss = body["data"]["repository"]["issues"]
            for n in iss["nodes"]:
                for it in n["projectItems"]["nodes"]:
                    fv = it.get("fieldValueByName") or {}
                    result.append({"number": n["number"], "state": n["state"], "project": it["project"]["title"],
                                   "status": fv.get("name"), "status_updated": fv.get("updatedAt")})
            if not iss["pageInfo"]["hasNextPage"]:
                break
            after = iss["pageInfo"]["endCursor"]
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:300]}
    if not result:
        # Встроенный GITHUB_TOKEN не видит пользовательскую доску Projects v2 и возвращает
        # пустой список без ошибки. Пустой ответ ≠ «0 задач в работе» — считаем доску недоступной.
        return {"ok": False, "error": "элементы доски Projects не видны токену (нужен scope read:project)"}
    _write_cache("project_status", "graphql", result, None)
    return {"ok": True, "count": len(result)}
