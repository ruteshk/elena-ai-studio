"""Video prompt generation for image-to-video tools (Grok Imagine, Veo, Kling, Runway...)."""
from __future__ import annotations

from .character import Character

QUALITY_RULES = [
    "Realistic human anatomy.",
    "Physically accurate movement.",
    "Natural breathing and facial expressions.",
    "Consistent clothing and background.",
    "No distorted hands or extra fingers.",
    "No identity changes.",
    "No artificial body morphing.",
]


def build_video_prompt(char: Character, category: str, location: str, outfit: str,
                       movement: str, seconds: str = "8-10") -> str:
    label = category.replace("_", " ")
    return "\n".join([
        f"Create a photorealistic vertical Instagram {char.niche} Reel ({label})",
        f"featuring the adult female AI {char.niche} model {char.name}.",
        "",
        "IDENTITY",
        char.identity_block(),
        "",
        "SCENE",
        f"{location[0].upper()}{location[1:]}.",
        "",
        "OUTFIT",
        f"{outfit[0].upper()}{outfit[1:]}.",
        "",
        "MOVEMENT",
        f"{char.name} {movement}.",
        "",
        "CAMERA",
        "Full-body composition.",
        "Slow cinematic camera movement.",
        "Natural smartphone fitness photography.",
        "",
        "QUALITY",
        *QUALITY_RULES,
        "",
        "FORMAT",
        "9:16 vertical.",
        f"{seconds} seconds.",
        "No text, music, logos or watermark.",
    ])
