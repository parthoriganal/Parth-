"""Color themes for scenes, chrome and subtitles."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

RGB = Tuple[int, int, int]


@dataclass(frozen=True)
class Theme:
    name: str
    bg: RGB          # base background
    bg_alt: RGB      # background accent (grid / gradient)
    fg: RGB          # primary text
    dim: RGB         # secondary text
    accent: RGB      # highlights, bars, active words
    accent2: RGB     # secondary highlight
    panel: RGB       # card / code panel fill
    border: RGB      # panel borders, rules
    danger: RGB      # warnings / negatives
    ok: RGB          # positives


THEMES: Dict[str, Theme] = {
    "dark": Theme(
        name="dark",
        bg=(11, 13, 18), bg_alt=(16, 19, 26),
        fg=(232, 236, 242), dim=(138, 148, 165),
        accent=(88, 166, 255), accent2=(163, 113, 247),
        panel=(20, 24, 32), border=(45, 53, 68),
        danger=(248, 81, 73), ok=(63, 185, 80),
    ),
    "paper": Theme(
        name="paper",
        bg=(247, 245, 240), bg_alt=(232, 228, 220),
        fg=(28, 30, 36), dim=(105, 110, 120),
        accent=(26, 115, 232), accent2=(120, 72, 200),
        panel=(255, 255, 255), border=(214, 209, 198),
        danger=(200, 48, 40), ok=(24, 138, 72),
    ),
    "neon": Theme(
        name="neon",
        bg=(6, 6, 12), bg_alt=(14, 14, 26),
        fg=(240, 244, 255), dim=(120, 130, 155),
        accent=(0, 229, 255), accent2=(255, 61, 168),
        panel=(14, 16, 28), border=(38, 46, 72),
        danger=(255, 77, 109), ok=(57, 255, 158),
    ),
}


def get_theme(name: str) -> Theme:
    key = (name or "dark").lower()
    if key not in THEMES:
        raise KeyError(f"unknown theme '{name}' - choose from: {', '.join(sorted(THEMES))}")
    return THEMES[key]
