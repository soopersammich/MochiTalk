"""Integer-scaled drawing helpers. Coordinates are logical 320x170 pixels."""

from __future__ import annotations

import pygame


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lighten(color: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(channel + (255 - channel) * amount))) for channel in color)


def darken(color: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(channel * (1 - amount)))) for channel in color)


class Pen:
    """Draw in logical pixels, scaled by an integer so preview frames stay crisp."""

    def __init__(self, surf: pygame.Surface, scale: int, ox: float = 0, oy: float = 0) -> None:
        self.surf = surf
        self.s = max(1, scale)
        self.ox = ox
        self.oy = oy

    def px(self, value: float) -> int:
        return int(round((self.ox + value) * self.s))

    def py(self, value: float) -> int:
        return int(round((self.oy + value) * self.s))

    def n(self, value: float) -> int:
        return max(1, int(round(value * self.s)))

    def circle(self, color, cx: float, cy: float, radius: float, width: float = 0) -> None:
        pygame.draw.circle(
            self.surf,
            color,
            (self.px(cx), self.py(cy)),
            self.n(radius),
            0 if width == 0 else self.n(width),
        )

    def ellipse(self, color, cx: float, cy: float, w: float, h: float, width: float = 0) -> None:
        rect = pygame.Rect(
            self.px(cx - w / 2),
            self.py(cy - h / 2),
            max(1, int(round(w * self.s))),
            max(1, int(round(h * self.s))),
        )
        pygame.draw.ellipse(self.surf, color, rect, 0 if width == 0 else self.n(width))

    def poly(self, color, pts: list[tuple[float, float]], width: float = 0) -> None:
        mapped = [(self.px(x), self.py(y)) for x, y in pts]
        if len(mapped) >= 3:
            pygame.draw.polygon(self.surf, color, mapped, 0 if width == 0 else self.n(width))

    def line(self, color, x1: float, y1: float, x2: float, y2: float, width: float = 1) -> None:
        pygame.draw.line(
            self.surf,
            color,
            (self.px(x1), self.py(y1)),
            (self.px(x2), self.py(y2)),
            self.n(width),
        )

    def rect(
        self,
        color,
        x: float,
        y: float,
        w: float,
        h: float,
        width: float = 0,
        radius: float = 0,
    ) -> None:
        body = pygame.Rect(
            self.px(x),
            self.py(y),
            max(1, int(round(w * self.s))),
            max(1, int(round(h * self.s))),
        )
        rad = int(round(radius * self.s))
        limit = min(body.w, body.h) // 2
        pygame.draw.rect(
            self.surf,
            color,
            body,
            0 if width == 0 else self.n(width),
            border_radius=max(0, min(rad, limit)),
        )

    def arc(
        self,
        color,
        cx: float,
        cy: float,
        w: float,
        h: float,
        start: float,
        end: float,
        width: float = 1,
    ) -> None:
        rect = pygame.Rect(
            self.px(cx - w / 2),
            self.py(cy - h / 2),
            max(1, int(round(w * self.s))),
            max(1, int(round(h * self.s))),
        )
        pygame.draw.arc(self.surf, color, rect, start, end, self.n(width))


def fill_rect(
    surf: pygame.Surface,
    scale: int,
    x: float,
    y: float,
    w: float,
    h: float,
    color,
    width: float = 0,
    radius: float = 0,
) -> None:
    Pen(surf, scale).rect(color, x, y, w, h, width, radius)


def vgradient(
    surf: pygame.Surface,
    scale: int,
    x: float,
    y: float,
    w: float,
    h: float,
    top: tuple[int, int, int],
    bottom: tuple[int, int, int],
    steps: int = 18,
) -> None:
    steps = max(2, steps)
    for index in range(steps):
        t = index / (steps - 1)
        color = mix(top, bottom, t)
        y0 = int(round((y + h * index / steps) * scale))
        y1 = int(round((y + h * (index + 1) / steps) * scale))
        pygame.draw.rect(
            surf,
            color,
            pygame.Rect(int(round(x * scale)), y0, max(1, int(round(w * scale))), max(1, y1 - y0)),
        )


def alpha_rect(
    surf: pygame.Surface,
    scale: int,
    x: float,
    y: float,
    w: float,
    h: float,
    color: tuple[int, int, int],
    alpha: int,
    radius: float = 0,
    width: float = 0,
) -> None:
    rect = pygame.Rect(
        int(round(x * scale)),
        int(round(y * scale)),
        max(1, int(round(w * scale))),
        max(1, int(round(h * scale))),
    )
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    rad = min(int(round(radius * scale)), rect.w // 2, rect.h // 2)
    stroke = max(1, int(round(width * scale))) if width else 0
    pygame.draw.rect(layer, (*color, max(0, min(255, alpha))), layer.get_rect(), stroke, border_radius=rad)
    surf.blit(layer, rect.topleft)


_ORBS: dict[tuple, pygame.Surface] = {}


def soft_orb(
    surf: pygame.Surface,
    scale: int,
    cx: float,
    cy: float,
    radius: float,
    color: tuple[int, int, int],
    alpha: int,
) -> None:
    """A cheap radial glow. Cached, so the frame loop does not rebuild it."""
    diameter = max(4, int(round(radius * 2 * scale)))
    key = (diameter, color, int(alpha))
    blob = _ORBS.get(key)
    if blob is None:
        blob = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        center = diameter // 2
        steps = 8
        for step in range(steps, 0, -1):
            rad = max(1, int(center * step / steps))
            fade = int(alpha * (step / steps) ** 1.7)
            pygame.draw.circle(blob, (*color, fade), (center, center), rad)
        if len(_ORBS) > 24:
            _ORBS.clear()
        _ORBS[key] = blob
    surf.blit(blob, (int(round(cx * scale)) - diameter // 2, int(round(cy * scale)) - diameter // 2))
