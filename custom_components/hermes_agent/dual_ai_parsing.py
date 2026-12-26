"""Pure parsing helpers and constants for Hermes Agent System 1 pre-routing."""

from __future__ import annotations

import re
from typing import Any

VALID_DOMAINS: frozenset[str] = frozenset(
    {
        "light",
        "switch",
        "climate",
        "fan",
        "cover",
        "media_player",
        "script",
        "scene",
        "weather",
    }
)

ACTION_SERVICE_MAP: dict[str, str] = {
    "TURN_ON": "turn_on",
    "TURN_OFF": "turn_off",
    "TOGGLE": "toggle",
    "OPEN": "open_cover",
    "CLOSE": "close_cover",
    "EXECUTE": "turn_on",
}

COLOR_TEMP_PRESETS_KELVIN: dict[str, int] = {
    "warm white": 2700,
    "soft white": 3000,
    "neutral white": 4000,
    "daylight": 4500,
    "cool white": 5500,
}

RGB_COLOR_PRESETS: dict[str, tuple[int, int, int]] = {
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "yellow": (255, 255, 0),
    "orange": (255, 165, 0),
    "purple": (128, 0, 128),
    "pink": (255, 105, 180),
    "cyan": (0, 255, 255),
    "teal": (0, 128, 128),
    "magenta": (255, 0, 255),
    "white": (255, 255, 255),
}


def normalize_text(text: str) -> str:
    """Normalize curly quotes/apostrophes and whitespace."""
    return (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .strip()
    )


def extract_light_attributes(user_text: str) -> dict[str, Any]:
    """Extract brightness_pct, color_temp_kelvin, and rgb_color from user text."""
    lower = normalize_text(user_text).lower()
    attrs: dict[str, Any] = {}
    pct_match = re.search(r"\b(\d{1,3})\s*(?:%|percent\b|prozent\b)", lower)
    if pct_match:
        attrs["brightness_pct"] = max(0, min(100, int(pct_match.group(1))))
    for preset_name, kelvin in COLOR_TEMP_PRESETS_KELVIN.items():
        if preset_name in lower:
            attrs["color_temp_kelvin"] = kelvin
            break
    if "color_temp_kelvin" not in attrs:
        for color_name, rgb in RGB_COLOR_PRESETS.items():
            if re.search(rf"\b{re.escape(color_name)}\b", lower):
                attrs["rgb_color"] = list(rgb)
                break
    return attrs
