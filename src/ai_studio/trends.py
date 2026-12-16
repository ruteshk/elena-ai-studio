"""Trend notes.

Scraping Instagram breaks its Terms of Use, so the studio does NOT scrape. Instead you
(or a teammate) log trends you see in the app into workspace/trends.yaml, and the
studio turns them into content ideas - optionally with an LLM.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from . import llm
from .character import Character

TEMPLATE = {
    "updated": "YYYY-MM-DD",
    "formats": ["slow-motion transition between two outfits", "'day in my life' 3-clip sequence"],
    "hooks": ["POV: you finally stuck to your routine"],
    "audio_notes": ["Note trending sounds here, then add them in the Instagram app before posting"],
}


def trends_file(ws: Path) -> Path:
    path = ws / "trends.yaml"
    if not path.exists():
        path.write_text(yaml.safe_dump(TEMPLATE, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def ideas(char: Character, ws: Path) -> str:
    data = yaml.safe_load(trends_file(ws).read_text(encoding="utf-8")) or {}
    if not llm.available():
        lines = ["Trend notes (edit workspace/trends.yaml):"]
        for key in ("formats", "hooks", "audio_notes"):
            for v in data.get(key, []):
                lines.append(f"  - [{key}] {v}")
        lines.append("Tip: set LLM_BASE_URL/LLM_MODEL in .env to turn these into tailored ideas.")
        return "\n".join(lines)
    return llm.chat(
        system=(f"You are a content strategist for {char.name}, a disclosed AI {char.niche} creator. "
                f"Categories: {', '.join(char.content_mix)}."),
        user=("Using these trend notes, propose 3 Reel concepts (category, scene, movement, hook). "
              f"Keep them realistic for an 8-10 second AI video.\n\n{yaml.safe_dump(data)}"),
    )
