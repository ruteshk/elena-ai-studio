"""Loading of studio configuration and .env values."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import yaml

ROOT = Path.cwd()
DEFAULT_CONFIG = Path("config/studio.yaml")
EXAMPLE_CONFIG = Path("config/studio.example.yaml")


def load_env(path: Path = Path(".env")) -> None:
    """Minimal .env loader (no extra dependency). Existing env vars win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_config(path: Path = DEFAULT_CONFIG) -> dict:
    if not path.exists():
        if EXAMPLE_CONFIG.exists():
            path = EXAMPLE_CONFIG
        else:
            raise FileNotFoundError("No config found. Run `ai-studio init` first.")
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}
    cfg.setdefault("workspace", "workspace")
    cfg.setdefault("video", {})
    cfg.setdefault("publishing", {})
    # Human approval is a safety requirement and cannot be switched off.
    cfg["publishing"]["require_human_approval"] = True
    return cfg


def workspace(cfg: dict) -> Path:
    ws = Path(cfg["workspace"])
    for sub in ("inbox", "edited", "prompts", "reviews", "audio"):
        (ws / sub).mkdir(parents=True, exist_ok=True)
    return ws


def init_project() -> Path:
    DEFAULT_CONFIG.parent.mkdir(exist_ok=True)
    if not DEFAULT_CONFIG.exists() and EXAMPLE_CONFIG.exists():
        shutil.copy(EXAMPLE_CONFIG, DEFAULT_CONFIG)
    if not Path(".env").exists() and Path(".env.example").exists():
        shutil.copy(".env.example", ".env")
    cfg = load_config()
    return workspace(cfg)
