"""A few drifting ash, embers, and incense wisps. Counts stay tiny on a 1 GHz CPU."""

from __future__ import annotations

import random
from dataclasses import dataclass

import pygame

from mochitalk.themes import Theme
from mochitalk.ui.draw import lighten


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    tint: int
    spin: float
    front: bool


class ParticleField:
    def __init__(self, kind: str = "ash", seed: int = 1, count: int = 18) -> None:
        self.kind = kind
        self.count = count
        self.rng = random.Random(seed)
        self.parts = [self._make(True, index) for index in range(count)]
        self._petals: dict[tuple, pygame.Surface] = {}
        self._glows: dict[tuple, pygame.Surface] = {}

    def set_kind(self, kind: str) -> None:
        if kind == self.kind:
            return
        self.kind = kind
        self.parts = [self._make(True, index) for index in range(self.count)]

    def update(self, dt: float) -> None:
        dt = max(0.0, min(0.1, dt))
        for part in self.parts:
            part.x += part.vx * dt
            part.y += part.vy * dt
            part.spin += dt * (1.4 if part.front else 0.4)
            if self.kind in ("embers", "incense"):
                if part.y < 12 or part.x < -6 or part.x > 326:
                    self._place(part, False)
            elif part.y > 174 or part.x < -8 or part.x > 328:
                self._place(part, False)

    def draw(self, surf: pygame.Surface, scale: int, theme: Theme, *, front: bool) -> None:
        for part in self.parts:
            if part.front != front:
                continue
            if front and (part.x > 94 or self._on_face(part)):
                continue
            self._draw_one(surf, scale, theme, part)

    def _draw_one(self, surf: pygame.Surface, scale: int, theme: Theme, part: Particle) -> None:
        if part.front and self.kind in ("ash", "sakura"):
            color = theme.accent if part.tint == 0 else theme.text_dim
            if self.kind == "ash":
                color = theme.text_soft if part.tint == 0 else theme.accent
            base = self._petal(scale, color)
            angle = (part.spin * 40 + part.tint * 30) % 360
            image = pygame.transform.rotate(base, angle)
            surf.blit(
                image,
                (int(part.x * scale) - image.get_width() // 2, int(part.y * scale) - image.get_height() // 2),
            )
            return
        if self.kind == "incense":
            color = theme.text_dim if part.tint == 0 else theme.accent
        elif self.kind == "ash":
            color = theme.text_soft if part.tint == 0 else theme.accent
        else:
            color = theme.accent if part.tint == 0 else (theme.accent_2 if self.kind != "stars" else (255, 255, 255))
        diameter = max(4, int(part.size * scale * (2.8 if self.kind == "incense" and not part.front else (2.4 if not part.front else 1.2))))
        glow = self._glow(diameter, color, 70 if self.kind != "incense" else 48)
        surf.blit(
            glow,
            (int(part.x * scale) - diameter // 2, int(part.y * scale) - diameter // 2),
            special_flags=pygame.BLEND_ADD,
        )

    def _petal(self, scale: int, color: tuple[int, int, int]) -> pygame.Surface:
        key = (scale, color)
        cached = self._petals.get(key)
        if cached is not None:
            return cached
        w = max(3, int(4.4 * scale))
        h = max(5, int(7.0 * scale))
        image = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(image, (*color, 220), (0, 0, w, h))
        hi = lighten(color, 0.4)
        pygame.draw.ellipse(image, (*hi, 230), (int(w * 0.28), int(h * 0.12), max(1, int(w * 0.38)), max(1, int(h * 0.36))))
        self._petals[key] = image
        return image

    def _glow(self, diameter: int, color: tuple[int, int, int], alpha: int) -> pygame.Surface:
        key = (diameter, color, alpha)
        cached = self._glows.get(key)
        if cached is not None:
            return cached
        image = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        center = diameter // 2
        pygame.draw.circle(image, (*color, alpha // 4), (center, center), center)
        pygame.draw.circle(image, (*color, alpha // 2), (center, center), max(1, int(diameter * 0.28)))
        pygame.draw.circle(image, (255, 255, 255, alpha), (center, center), max(1, diameter // 10))
        if len(self._glows) > 32:
            self._glows.clear()
        self._glows[key] = image
        return image

    def _on_face(self, part: Particle) -> bool:
        return 22 <= part.x <= 78 and 32 <= part.y <= 116

    def _make(self, initial: bool, index: int) -> Particle:
        part = Particle(0, 0, 0, 0, 2, 0, 0, front=index % 4 == 0)
        self._place(part, initial)
        return part

    def _place(self, part: Particle, initial: bool) -> None:
        rng = self.rng
        part.tint = rng.randrange(2)
        part.spin = rng.random() * 6
        if part.front:
            part.x = rng.uniform(4, 18) if rng.random() < 0.5 else rng.uniform(80, 94)
        else:
            part.x = rng.uniform(4, 312)
        if self.kind == "stars":
            part.y = rng.uniform(18, 150) if initial else rng.uniform(16, 28)
            part.vx = rng.uniform(-2.0, 2.0)
            part.vy = rng.uniform(2.0, 7.0)
            part.size = rng.uniform(2.2, 5.5) if not part.front else rng.uniform(1.2, 2.2)
        elif self.kind == "embers":
            part.y = rng.uniform(40, 160) if initial else rng.uniform(150, 168)
            part.vx = rng.uniform(-6, 6)
            part.vy = rng.uniform(-16, -6)
            part.size = rng.uniform(1.6, 3.4)
        elif self.kind == "incense":
            part.y = rng.uniform(50, 158) if initial else rng.uniform(148, 166)
            part.vx = rng.uniform(-4, 4)
            part.vy = rng.uniform(-10, -3)
            part.size = rng.uniform(2.4, 4.8) if not part.front else rng.uniform(1.6, 2.6)
        elif self.kind == "ash":
            if part.front and initial:
                part.y = rng.uniform(18, 40) if rng.random() < 0.5 else rng.uniform(118, 152)
            else:
                part.y = rng.uniform(16, 160) if initial else rng.uniform(14, 22)
            part.vx = rng.uniform(-5, 6)
            part.vy = rng.uniform(6, 14)
            part.size = rng.uniform(1.05, 1.7)
        else:
            if part.front and initial:
                part.y = rng.uniform(18, 40) if rng.random() < 0.5 else rng.uniform(118, 152)
            else:
                part.y = rng.uniform(16, 160) if initial else rng.uniform(14, 22)
            part.vx = rng.uniform(-8, 10)
            part.vy = rng.uniform(8, 18)
            part.size = rng.uniform(1.15, 1.8)
