"""Grimdark HUD themes sized for a 1.9 inch panel."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    sky_top: tuple[int, int, int]
    sky_bottom: tuple[int, int, int]
    ground: tuple[int, int, int]
    bar: tuple[int, int, int]
    panel: tuple[int, int, int]
    panel_edge: tuple[int, int, int]
    accent: tuple[int, int, int]
    accent_2: tuple[int, int, int]
    text: tuple[int, int, int]
    text_dim: tuple[int, int, int]
    text_soft: tuple[int, int, int]
    warn: tuple[int, int, int]
    good: tuple[int, int, int]
    hair: tuple[int, int, int]
    hair_hi: tuple[int, int, int]
    cloth: tuple[int, int, int]
    cloth_shade: tuple[int, int, int]
    eye: tuple[int, int, int]
    outline: tuple[int, int, int]
    particle: str
    motif: str


DEFAULT_THEME = "obsidian_vigil"

# Older pastel theme ids still load, mapped onto the grimdark set.
_LEGACY = {
    "sakura_night": "obsidian_vigil",
    "cyber_neon": "crimson_nave",
    "shrine_sunset": "incense_ash",
}

THEMES: tuple[Theme, ...] = (
    Theme(
        id="obsidian_vigil",
        name="Obsidian Vigil",
        sky_top=(8, 7, 10),
        sky_bottom=(28, 22, 24),
        ground=(12, 10, 12),
        bar=(10, 8, 10),
        panel=(22, 18, 20),
        panel_edge=(196, 164, 92),
        accent=(212, 176, 96),
        accent_2=(168, 36, 42),
        text=(236, 228, 214),
        text_dim=(186, 172, 154),
        text_soft=(132, 120, 108),
        warn=(214, 72, 64),
        good=(168, 196, 132),
        hair=(214, 206, 196),
        hair_hi=(236, 230, 220),
        cloth=(48, 42, 46),
        cloth_shade=(28, 24, 26),
        eye=(72, 28, 32),
        outline=(12, 10, 12),
        particle="ash",
        motif="cathedral",
    ),
    Theme(
        id="crimson_nave",
        name="Crimson Nave",
        sky_top=(16, 6, 8),
        sky_bottom=(52, 14, 18),
        ground=(22, 8, 10),
        bar=(18, 6, 8),
        panel=(36, 12, 16),
        panel_edge=(214, 86, 72),
        accent=(232, 196, 120),
        accent_2=(196, 42, 48),
        text=(244, 230, 220),
        text_dim=(214, 168, 156),
        text_soft=(168, 112, 108),
        warn=(255, 120, 96),
        good=(196, 176, 112),
        hair=(196, 48, 52),
        hair_hi=(232, 120, 108),
        cloth=(92, 18, 24),
        cloth_shade=(52, 10, 14),
        eye=(96, 20, 24),
        outline=(18, 6, 8),
        particle="embers",
        motif="reliquary",
    ),
    Theme(
        id="incense_ash",
        name="Incense Ash",
        sky_top=(14, 13, 12),
        sky_bottom=(42, 38, 34),
        ground=(20, 18, 16),
        bar=(16, 14, 13),
        panel=(32, 28, 26),
        panel_edge=(214, 206, 190),
        accent=(220, 210, 188),
        accent_2=(176, 132, 72),
        text=(240, 234, 222),
        text_dim=(196, 186, 170),
        text_soft=(148, 138, 124),
        warn=(196, 96, 72),
        good=(176, 188, 148),
        hair=(186, 178, 166),
        hair_hi=(226, 220, 208),
        cloth=(64, 58, 52),
        cloth_shade=(36, 32, 28),
        eye=(64, 48, 36),
        outline=(16, 14, 12),
        particle="incense",
        motif="censer",
    ),
)

BY_ID: dict[str, Theme] = {theme.id: theme for theme in THEMES}
THEME_IDS: tuple[str, ...] = tuple(theme.id for theme in THEMES)


def normalize_theme(theme_id: str, default: str = DEFAULT_THEME) -> str:
    if theme_id in BY_ID:
        return theme_id
    mapped = _LEGACY.get(theme_id)
    if mapped:
        return mapped
    return default


def theme(theme_id: str) -> Theme:
    return BY_ID[normalize_theme(theme_id)]


def theme_index(theme_id: str) -> int:
    theme_id = normalize_theme(theme_id)
    for i, item in enumerate(THEMES):
        if item.id == theme_id:
            return i
    return 0
