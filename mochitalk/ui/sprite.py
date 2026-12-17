"""Procedural chibi used only when the companion portraits are missing."""

from __future__ import annotations

import math

import pygame

from mochitalk.themes import Theme
from mochitalk.ui.draw import Pen

SKIN = (255, 222, 204)
SKIN_SHADE = (236, 176, 156)
BLUSH = (255, 146, 164)
GOLD = (255, 206, 96)
WHITE = (255, 250, 252)
MOUTH = (92, 40, 52)


def draw_mochi(
    surf: pygame.Surface,
    scale: int,
    ox: float,
    oy: float,
    theme: Theme,
    phase: str,
    now: float,
    blink: bool,
) -> None:
    bob = math.sin(now * 2.6) * (2.0 if phase == "listening" else 1.3)
    shake = math.sin(now * 26) * 1.2 if phase == "error" else 0.0
    ground = Pen(surf, scale, ox, oy)
    ground.ellipse(theme.ground, 46, 126, 58, 12)
    pen = Pen(surf, scale, ox + shake, oy + bob)
    _ears(pen, theme)
    _tail(pen, theme)
    _hair_back(pen, theme)
    _body(pen, theme, phase)
    _face(pen, theme, phase, now, blink)
    _accessories(pen, theme, phase, now)


def _ears(pen: Pen, theme: Theme) -> None:
    pen.poly(theme.outline, [(22, 36), (10, 6), (38, 32)])
    pen.poly(theme.outline, [(70, 36), (84, 6), (54, 32)])
    pen.poly(theme.hair, [(24, 34), (14, 10), (36, 32)])
    pen.poly(theme.hair, [(68, 34), (80, 10), (56, 32)])
    pen.poly(BLUSH, [(26, 32), (18, 16), (34, 30)])
    pen.poly(BLUSH, [(66, 32), (76, 16), (58, 30)])


def _tail(pen: Pen, theme: Theme) -> None:
    pen.ellipse(theme.outline, 14, 108, 22, 16)
    pen.ellipse(theme.hair, 14, 107, 18, 12)
    pen.circle(WHITE, 6, 104, 3.4)


def _hair_back(pen: Pen, theme: Theme) -> None:
    pen.circle(theme.outline, 46, 54, 30)
    pen.circle(theme.hair, 46, 54, 28)
    pen.ellipse(theme.hair_hi, 40, 40, 16, 8)


def _body(pen: Pen, theme: Theme, phase: str) -> None:
    pen.poly(theme.outline, [(28, 78), (64, 78), (78, 118), (14, 118)])
    pen.poly(theme.cloth, [(30, 80), (62, 80), (74, 116), (18, 116)])
    pen.poly(theme.cloth_shade, [(46, 86), (72, 116), (46, 116)])
    pen.poly(WHITE, [(46, 80), (34, 96), (46, 90), (58, 96)])
    pen.circle(theme.outline, 46, 97, 4)
    pen.circle(GOLD, 46, 97, 3.2)
    pen.line(MOUTH, 46, 95, 46, 99, 1)
    _arms(pen, theme, phase)
    pen.ellipse(theme.outline, 30, 118, 16, 8)
    pen.ellipse(theme.outline, 62, 118, 16, 8)
    pen.ellipse(theme.cloth_shade, 30, 118, 14, 6)
    pen.ellipse(theme.cloth_shade, 62, 118, 14, 6)


def _arms(pen: Pen, theme: Theme, phase: str) -> None:
    if phase == "listening":
        pen.line(theme.cloth, 30, 90, 20, 46, 5)
        pen.circle(theme.outline, 18, 42, 5)
        pen.circle(SKIN, 18, 42, 4)
        pen.line(theme.cloth, 62, 90, 76, 104, 5)
        pen.circle(SKIN, 78, 106, 4)
        return
    if phase == "speaking":
        pen.line(theme.cloth, 30, 88, 12, 74, 5)
        pen.circle(SKIN, 10, 72, 4.2)
        pen.line(theme.cloth, 62, 90, 78, 96, 5)
        pen.circle(SKIN, 80, 98, 4)
        return
    if phase == "translating":
        pen.line(theme.cloth, 62, 88, 64, 74, 5)
        pen.circle(SKIN, 64, 72, 4.2)
        pen.line(theme.cloth, 30, 90, 18, 106, 5)
        pen.circle(SKIN, 16, 108, 4)
        return
    pen.line(theme.cloth, 30, 90, 16, 106, 5)
    pen.circle(SKIN, 14, 108, 4)
    pen.line(theme.cloth, 62, 90, 78, 106, 5)
    pen.circle(SKIN, 80, 108, 4)


def _face(pen: Pen, theme: Theme, phase: str, now: float, blink: bool) -> None:
    pen.circle(theme.outline, 46, 60, 24)
    pen.circle(SKIN, 46, 60, 22)
    # Bangs sit just above the eyes.
    pen.ellipse(theme.hair, 46, 46, 46, 24)
    pen.poly(theme.hair, [(24, 48), (32, 58), (46, 50), (60, 58), (68, 48), (62, 42), (46, 40), (30, 42)])
    pen.poly(theme.hair, [(22, 52), (14, 92), (26, 90), (32, 58)])
    pen.poly(theme.hair, [(70, 52), (80, 92), (68, 90), (60, 58)])
    pen.poly(theme.hair, [(44, 28), (48, 10), (56, 30)])
    closed = blink or (phase == "speaking") or ((now % 3.6) < 0.12 and phase in ("idle", "listening", "translating"))
    _eye(pen, 34, 62, theme, phase, closed)
    _eye(pen, 58, 62, theme, phase, closed)
    pen.ellipse(BLUSH, 28, 72, 9, 5)
    pen.ellipse(BLUSH, 64, 72, 9, 5)
    _mouth(pen, phase)


def _eye(pen: Pen, x: float, y: float, theme: Theme, phase: str, closed: bool) -> None:
    if closed:
        pen.line(theme.outline, x - 7, y + 1, x, y - 4, 2)
        pen.line(theme.outline, x, y - 4, x + 7, y + 1, 2)
        return
    pen.ellipse(theme.outline, x, y, 16, 18)
    pen.ellipse(WHITE, x, y + 0.4, 14, 16)
    dy = -2.2 if phase == "translating" else 0.0
    pen.circle(theme.eye, x, y + 1 + dy, 5)
    pen.circle(theme.outline, x, y + 2 + dy, 2.5)
    pen.circle(WHITE, x - 3, y - 3 + dy, 1.8)
    pen.circle(WHITE, x + 2.2, y + 2 + dy, 0.9)
    pen.line(theme.outline, x - 7, y - 8, x + 6, y - 9, 1.4)


def _mouth(pen: Pen, phase: str) -> None:
    if phase == "speaking":
        pen.ellipse(MOUTH, 46, 76, 10, 8)
        pen.ellipse(BLUSH, 46, 78, 6, 3)
        return
    if phase == "error":
        pen.line(MOUTH, 40, 78, 46, 74, 1.6)
        pen.line(MOUTH, 46, 74, 52, 78, 1.6)
        return
    pen.line(MOUTH, 40, 74, 46, 78, 1.6)
    pen.line(MOUTH, 46, 78, 52, 74, 1.6)


def _accessories(pen: Pen, theme: Theme, phase: str, now: float) -> None:
    if phase == "listening":
        pen.arc(theme.accent, 46, 50, 64, 34, 0.2, math.pi - 0.2, 2.4)
        pen.ellipse(theme.outline, 78, 64, 14, 16)
        pen.ellipse(theme.accent, 78, 64, 11, 13)
        pen.ellipse(theme.bar, 78, 64, 5, 6)
        pen.line(theme.outline, 74, 70, 64, 78, 1.6)
        pen.circle(theme.accent, 63, 79, 2.1)
        return
    if phase == "speaking":
        pen.arc(theme.accent, 78, 68, 12, 12, -1.0, 1.0, 1.6)
        pen.arc(theme.accent_2, 86, 66, 8, 10, -0.8, 0.8, 1.4)
        return
    if phase == "translating":
        dots = int(now * 3) % 3
        for index in range(3):
            color = theme.accent if index <= dots else theme.text_soft
            pen.circle(color, 74 + index * 6, 40, 1.5)
        return
    if phase == "error":
        pen.poly((186, 224, 255), [(72, 46), (76, 60), (68, 60)])
        pen.line(theme.hair, 24, 50, 38, 46, 1.6)
        pen.line(theme.hair, 68, 50, 54, 46, 1.6)
