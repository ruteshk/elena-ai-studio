"""Content planning: turn the content mix into a concrete day-by-day plan."""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta

from .character import Character
from .prompts import build_video_prompt


@dataclass
class PlannedItem:
    day: str
    category: str
    location: str
    outfit: str
    movement: str
    prompt: str


def allocate(mix: dict, n: int) -> list[str]:
    """Largest-remainder allocation of n slots across categories by percentage."""
    raw = {k: v * n / 100 for k, v in mix.items()}
    counts = {k: int(v) for k, v in raw.items()}
    leftovers = sorted(raw, key=lambda k: (raw[k] - counts[k], mix[k]), reverse=True)
    for k in leftovers[: n - sum(counts.values())]:
        counts[k] += 1
    return [k for k, c in counts.items() for _ in range(c)]


def plan(char: Character, days: int, start: date | None = None, seed: int | None = None,
         validation: bool = False) -> list[PlannedItem]:
    """Create `days` items.

    validation=True forces every item to use a different category/outfit/location where
    possible - ideal for the recommended "7 test videos before automating" phase.
    """
    rng = random.Random(seed)
    start = start or date.today()
    if validation:
        cats = list(char.content_mix)
        cats = (cats * (days // len(cats) + 1))[:days]
    else:
        cats = allocate(char.content_mix, days)
    rng.shuffle(cats)

    outfits = char.outfits[:]
    rng.shuffle(outfits)
    used: dict[str, int] = {}
    items = []
    for i, cat in enumerate(cats):
        idx = used.get(cat, 0)
        used[cat] = idx + 1
        loc = char.locations[cat][idx % len(char.locations[cat])]
        mov = char.movements[cat][(idx + rng.randrange(len(char.movements[cat]))) % len(char.movements[cat])]
        outfit = outfits[i % len(outfits)]
        items.append(PlannedItem(
            day=(start + timedelta(days=i)).isoformat(),
            category=cat, location=loc, outfit=outfit, movement=mov,
            prompt=build_video_prompt(char, cat, loc, outfit, mov),
        ))
    return items
