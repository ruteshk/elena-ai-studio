"""Optional LLM helper for any OpenAI-compatible endpoint (xAI Grok, OpenAI, local Ollama...).

If no endpoint is configured every feature falls back to offline templates, so the
studio works at zero cost.
"""
from __future__ import annotations

import os

import requests


def available() -> bool:
    return bool(os.getenv("LLM_BASE_URL") and os.getenv("LLM_MODEL"))


def chat(system: str, user: str, temperature: float = 0.8, timeout: int = 60) -> str:
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    headers = {"Content-Type": "application/json"}
    if os.getenv("LLM_API_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['LLM_API_KEY']}"
    resp = requests.post(
        f"{base}/chat/completions",
        headers=headers,
        json={
            "model": os.environ["LLM_MODEL"],
            "temperature": temperature,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
        },
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()
