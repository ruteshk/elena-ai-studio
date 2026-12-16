"""Captions and hashtags. The AI disclosure line is always appended and cannot be removed."""
from __future__ import annotations

import random

from . import llm
from .character import Character

HOOKS = {
    "yoga": ["Two minutes to reset your whole body.", "Your hips will thank you for this one."],
    "gym": ["Form first, ego last.", "Slow reps, real results."],
    "fitness_fashion": ["Outfit check before the session.", "Dress for the workout you want."],
    "morning_routine": ["How my mornings start.", "Small habits, big energy."],
    "outdoor_running": ["Easy miles count too.", "Fresh air is the best pre-workout."],
    "luxury_lifestyle": ["Recovery is part of the plan.", "Rest days done right."],
}


def ensure_disclosure(caption: str, char: Character) -> str:
    if char.ai_disclosure_line not in caption:
        caption = f"{caption.rstrip()}\n\n{char.ai_disclosure_line}"
    return caption


def hashtags_for(char: Character, category: str, limit: int = 12) -> list[str]:
    tags = list(dict.fromkeys(char.hashtags.get("core", []) + char.hashtags.get(category, [])))
    return tags[:limit]


def make_caption(char: Character, category: str, movement: str, seed: int | None = None) -> str:
    rng = random.Random(seed)
    tags = " ".join(hashtags_for(char, category))
    if llm.available():
        body = llm.chat(
            system=(f"You write Instagram captions for {char.name}, a clearly-disclosed AI "
                    f"virtual {char.niche} creator. Tone: {char.voice.get('tone')}. "
                    "Max 3 short lines. No hashtags. No health or medical claims. "
                    "Never pretend to be a real human."),
            user=f"Category: {category}. In the video she {movement}. Write the caption.",
        )
    else:
        hook = rng.choice(HOOKS.get(category, ["New session, new energy."]))
        cta = rng.choice(char.voice.get("call_to_action", ["Follow for more."]))
        body = f"{hook}\n{cta}"
    return ensure_disclosure(f"{body}\n\n{tags}", char)
