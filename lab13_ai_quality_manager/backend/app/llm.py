"""Обращение к локальной модели через Ollama (http://localhost:11434)."""
from __future__ import annotations

import time

import requests

from . import config


def load_prompt(version: str) -> tuple[str, str]:
    text = (config.PROMPTS_DIR / f"{version.lower()}.txt").read_text("utf-8")
    system, user = text.split("### USER", 1)
    return system.replace("### SYSTEM", "").strip(), user.strip()


def available_prompts() -> list[str]:
    return sorted(p.stem.upper() for p in config.PROMPTS_DIR.glob("v*.txt"))


def status(model: str | None = None) -> dict:
    model = model or config.OLLAMA_MODEL
    try:
        r = requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=5)
        models = r.json().get("models", [])
        ver = requests.get(f"{config.OLLAMA_URL}/api/version", timeout=5).json().get("version")
        m = next((x for x in models if x["name"] == model), None)
        return {"ok": True, "url": config.OLLAMA_URL, "version": ver, "model": model,
                "model_installed": m is not None, "digest": m["digest"][:12] if m else None,
                "details": m.get("details") if m else None,
                "models": [x["name"] for x in models]}
    except requests.RequestException as exc:
        return {"ok": False, "url": config.OLLAMA_URL, "error": str(exc)[:200], "model": model}


def generate(prompt_version: str, facts_json: str, model: str | None = None,
             temperature: float | None = None, seed: int | None = None) -> dict:
    model = model or config.OLLAMA_MODEL
    temperature = config.LLM_TEMPERATURE if temperature is None else temperature
    seed = config.LLM_SEED if seed is None else seed
    system, user_tpl = load_prompt(prompt_version)
    user = user_tpl.replace("{facts}", facts_json)
    t0 = time.perf_counter()
    r = requests.post(f"{config.OLLAMA_URL}/api/chat", timeout=900, json={
        "model": model, "stream": False,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "options": {"temperature": temperature, "seed": seed, "num_predict": 1500, "num_ctx": 8192},
    })
    r.raise_for_status()
    body = r.json()
    wall = time.perf_counter() - t0
    st = status(model)
    return {
        "text": body["message"]["content"].strip(),
        "model": model, "digest": st.get("digest"), "ollama_version": st.get("version"),
        "temperature": temperature, "seed": seed, "prompt_version": prompt_version.upper(),
        "system_prompt": system, "user_prompt": user,
        "gen_seconds": round(wall, 2),
        "prompt_tokens": body.get("prompt_eval_count"), "output_tokens": body.get("eval_count"),
    }
