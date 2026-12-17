"""Three original anime HUD themes sized for a 1.9 inch panel."""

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


THEMES: tuple[Theme, ...] = (
    Theme(
        id="sakura_night",
        name="Sakura Night",
        sky_top=(14, 8, 32),
        sky_bottom=(72, 24, 78),
        ground=(24, 12, 40),
        bar=(16, 8, 30),
        panel=(36, 16, 52),
        panel_edge=(255, 176, 206),
        accent=(255, 150, 196),
        accent_2=(255, 214, 148),
        text=(255, 246, 252),
        text_dim=(214, 176, 198),
        text_soft=(168, 140, 168),
        warn=(255, 120, 140),
        good=(176, 240, 196),
        hair=(255, 128, 186),
        hair_hi=(255, 196, 220),
        cloth=(176, 140, 255),
        cloth_shade=(124, 96, 196),
        eye=(92, 36, 78),
        outline=(42, 20, 40),
        particle="sakura",
        motif="moon",
    ),
    Theme(
        id="cyber_neon",
        name="Cyber Neon",
        sky_top=(2, 6, 18),
        sky_bottom=(14, 8, 40),
        ground=(4, 10, 22),
        bar=(4, 8, 18),
        panel=(6, 14, 30),
        panel_edge=(0, 240, 255),
        accent=(0, 240, 255),
        accent_2=(255, 46, 214),
        text=(232, 255, 255),
        text_dim=(150, 196, 210),
        text_soft=(96, 130, 150),
        warn=(255, 80, 130),
        good=(80, 255, 190),
        hair=(0, 214, 236),
        hair_hi=(180, 255, 255),
        cloth=(255, 46, 214),
        cloth_shade=(150, 20, 130),
        eye=(0, 70, 90),
        outline=(8, 16, 32),
        particle="stars",
        motif="grid",
    ),
    Theme(
        id="shrine_sunset",
        name="Shrine Sunset",
        sky_top=(46, 14, 28),
        sky_bottom=(112, 36, 40),
        ground=(42, 14, 26),
        bar=(52, 16, 28),
        panel=(58, 18, 32),
        panel_edge=(255, 196, 140),
        accent=(255, 214, 164),
        accent_2=(255, 92, 72),
        text=(255, 246, 234),
        text_dim=(255, 214, 186),
        text_soft=(230, 170, 150),
        warn=(255, 210, 120),
        good=(255, 228, 160),
        hair=(92, 28, 48),
        hair_hi=(186, 72, 86),
        cloth=(196, 48, 52),
        cloth_shade=(122, 24, 36),
        eye=(72, 24, 32),
        outline=(48, 16, 24),
        particle="embers",
        motif="torii",
    ),
)

BY_ID: dict[str, Theme] = {theme.id: theme for theme in THEMES}
THEME_IDS: tuple[str, ...] = tuple(theme.id for theme in THEMES)


def normalize_theme(theme_id: str, default: str = "sakura_night") -> str:
    if theme_id in BY_ID:
        return theme_id
    return default


def theme(theme_id: str) -> Theme:
    return BY_ID[normalize_theme(theme_id)]


def theme_index(theme_id: str) -> int:
    theme_id = normalize_theme(theme_id)
    for i, item in enumerate(THEMES):
        if item.id == theme_id:
            return i
    return 0
