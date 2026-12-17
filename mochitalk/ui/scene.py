"""Midnight gradients and soft glows behind the portrait and the glass card."""

from __future__ import annotations

import pygame

from mochitalk.themes import Theme
from mochitalk.ui.draw import darken, soft_orb, vgradient

_GRIDS: dict[tuple, pygame.Surface] = {}


def draw_scene(surf: pygame.Surface, scale: int, theme: Theme) -> None:
    vgradient(surf, scale, 0, 0, 320, 170, theme.sky_top, theme.sky_bottom, steps=24)
    if theme.motif == "moon":
        soft_orb(surf, scale, 36, 48, 42, theme.accent, 70)
        soft_orb(surf, scale, 250, 120, 70, theme.accent_2, 36)
        soft_orb(surf, scale, 18, 24, 8, (255, 236, 210), 90)
    elif theme.motif == "grid":
        _grid(surf, scale, theme.accent)
        soft_orb(surf, scale, 40, 70, 48, theme.accent, 55)
        soft_orb(surf, scale, 230, 40, 56, theme.accent_2, 48)
    else:
        soft_orb(surf, scale, 70, 36, 36, (255, 196, 120), 80)
        soft_orb(surf, scale, 40, 110, 50, theme.accent_2, 50)
        soft_orb(surf, scale, 260, 130, 64, theme.accent, 40)
    # A quiet floor so the portrait and card sit on something.
    vgradient(surf, scale, 0, 146, 320, 24, darken(theme.sky_bottom, 0.15), darken(theme.bar, 0.2), steps=6)


def _grid(surf: pygame.Surface, scale: int, color: tuple[int, int, int]) -> None:
    key = (surf.get_width(), surf.get_height(), color)
    layer = _GRIDS.get(key)
    if layer is None:
        layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        ink = (*color, 26)
        step = max(6, 14 * scale)
        for y in range(18 * scale, surf.get_height(), step):
            pygame.draw.line(layer, ink, (0, y), (surf.get_width(), y), 1)
        for x in range(0, surf.get_width(), max(8, 18 * scale)):
            pygame.draw.line(layer, ink, (x, 16 * scale), (x, surf.get_height()), 1)
        if len(_GRIDS) > 4:
            _GRIDS.clear()
        _GRIDS[key] = layer
    surf.blit(layer, (0, 0))
