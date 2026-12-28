"""Style recipes: load, look up, and turn into prompt language."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import io_utils as io

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent.parent
STYLES_PATH = SKILL_ROOT / "assets" / "style-library" / "styles.json"


@lru_cache(maxsize=1)
def _load() -> dict[str, Any]:
    if not STYLES_PATH.exists():
        raise FileNotFoundError(f"style library missing at {STYLES_PATH}")
    return json.loads(STYLES_PATH.read_text(encoding="utf-8"))


def all_styles() -> list[dict[str, Any]]:
    return list(_load().get("styles", []))


def style_keys() -> list[str]:
    return [s["key"] for s in all_styles()]


def get_style(key: str | None) -> dict[str, Any]:
    styles = all_styles()
    if not key:
        return styles[0]
    k = str(key).strip().lower()
    for s in styles:
        if s["key"].lower() == k or s["name"].lower() == k:
            return s
    # fuzzy: substring match
    for s in styles:
        if k in s["key"].lower() or k in s["name"].lower():
            return s
    raise KeyError(f"unknown style {key!r}. Known: {', '.join(style_keys())}")


def palette(key: str | None) -> dict[str, str]:
    return dict(get_style(key).get("palette", {}))


def materials(key: str | None) -> dict[str, str]:
    return dict(get_style(key).get("materials", {}))


def prompt_anchors(key: str | None) -> list[str]:
    return list(get_style(key).get("prompt_anchors", []))


def prompt_negatives(key: str | None) -> list[str]:
    return list(get_style(key).get("prompt_negatives", []))


def material_lines(key: str | None) -> list[str]:
    mats = materials(key)
    labels = [
        ("floor", "Floor"),
        ("wall", "Walls"),
        ("ceiling", "Ceiling"),
        ("joinery", "Joinery"),
        ("fabric", "Fabrics"),
        ("metal", "Metals"),
        ("accent", "Accent"),
    ]
    return [f"{label}: {mats[k]}" for k, label in labels if mats.get(k)]


def cost_index(key: str | None) -> float:
    try:
        return float(get_style(key).get("cost_index", 1.0))
    except (TypeError, ValueError):
        return 1.0


def describe(key: str | None) -> str:
    s = get_style(key)
    return f"{s['name']} — {s['tagline']}"
