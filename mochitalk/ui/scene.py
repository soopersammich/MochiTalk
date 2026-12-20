"""Obsidian gradients, candle glow, and gothic motifs behind the HUD."""

from __future__ import annotations

import pygame

from mochitalk.themes import Theme
from mochitalk.ui.draw import Pen, darken, mix, soft_orb, vgradient

_ARCHES: dict[tuple, pygame.Surface] = {}


def draw_scene(surf: pygame.Surface, scale: int, theme: Theme) -> None:
    vgradient(surf, scale, 0, 0, 320, 170, theme.sky_top, theme.sky_bottom, steps=24)
    if theme.motif == "cathedral":
        _arches(surf, scale, theme)
        soft_orb(surf, scale, 28, 52, 18, theme.accent, 70)
        soft_orb(surf, scale, 42, 118, 22, theme.accent_2, 40)
        soft_orb(surf, scale, 250, 36, 28, theme.accent, 28)
    elif theme.motif == "reliquary":
        _arches(surf, scale, theme)
        soft_orb(surf, scale, 36, 44, 26, theme.accent_2, 64)
        soft_orb(surf, scale, 248, 128, 48, theme.accent, 36)
        soft_orb(surf, scale, 18, 28, 8, theme.accent, 80)
    else:
        soft_orb(surf, scale, 34, 40, 22, theme.accent, 50)
        soft_orb(surf, scale, 52, 120, 36, theme.accent_2, 42)
        soft_orb(surf, scale, 260, 48, 40, theme.accent, 28)
        _censer(surf, scale, theme)
    # A quiet floor so the portrait and card sit on something.
    vgradient(surf, scale, 0, 146, 320, 24, darken(theme.sky_bottom, 0.15), darken(theme.bar, 0.2), steps=6)


def _arches(surf: pygame.Surface, scale: int, theme: Theme) -> None:
    key = (surf.get_width(), surf.get_height(), theme.id, theme.accent)
    layer = _ARCHES.get(key)
    if layer is None:
        layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        ink = (*mix(theme.accent, theme.sky_bottom, 0.55), 48)
        pen = Pen(layer, scale)
        for x in (18, 70, 250, 302):
            pen.line(ink[:3], x, 28, x, 150, 1.2)
            pen.arc(ink[:3], x, 36, 28, 28, 3.4, 6.0, 1.2)
        if len(_ARCHES) > 6:
            _ARCHES.clear()
        _ARCHES[key] = layer
    surf.blit(layer, (0, 0))


def _censer(surf: pygame.Surface, scale: int, theme: Theme) -> None:
    pen = Pen(surf, scale)
    pen.line(theme.accent_2, 36, 18, 36, 46, 1.1)
    pen.ellipse(theme.accent, 36, 52, 14, 10, width=1.2)
    pen.circle(theme.accent_2, 36, 52, 2.2)
