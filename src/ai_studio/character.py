"""Character profiles: the single source of truth for an AI creator's identity."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

REQUIRED_IDENTITY = ("face", "eyes", "skin", "hair", "build")


class CharacterError(ValueError):
    pass


@dataclass
class Character:
    name: str
    handle: str
    age: int
    niche: str
    ai_disclosure_line: str
    identity: dict
    voice: dict
    content_mix: dict
    locations: dict
    outfits: list
    movements: dict
    hashtags: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path: str | Path) -> "Character":
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        char = cls(**{k: data.get(k) for k in cls.__dataclass_fields__ if k in data})
        char.validate()
        return char

    def validate(self) -> None:
        if not isinstance(self.age, int) or self.age < 18:
            raise CharacterError("Characters must be fictional adults (age 18+).")
        if not self.ai_disclosure_line or "ai" not in self.ai_disclosure_line.lower():
            raise CharacterError("ai_disclosure_line must clearly say the creator is AI-generated.")
        missing = [k for k in REQUIRED_IDENTITY if not self.identity.get(k)]
        if missing:
            raise CharacterError(f"identity is missing: {', '.join(missing)}")
        total = sum(self.content_mix.values())
        if total != 100:
            raise CharacterError(f"content_mix must add up to 100 (got {total}).")
        for cat in self.content_mix:
            if not self.locations.get(cat) or not self.movements.get(cat):
                raise CharacterError(f"category '{cat}' needs at least one location and movement.")
        if not self.outfits:
            raise CharacterError("At least one outfit is required.")

    def identity_block(self) -> str:
        i = self.identity
        return (
            f"Preserve the reference character's facial structure ({i['face']}), "
            f"{i['eyes']}, {i['skin']}, {i['hair']} and {i['build']}.\n"
            "Maintain a consistent identity throughout the video."
        )
