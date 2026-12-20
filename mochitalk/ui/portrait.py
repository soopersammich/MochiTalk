"""Grimdark companion portraits in a visual-novel frame.

The files in ``mochitalk/assets`` are 300×438. A ``--scale 3`` window is
960×510, and the frame is exactly 300×438 device pixels, so the portrait is
blitted 1:1. Any other scale uses ``smoothscale`` down or up from that master,
never a nearest-neighbor blow-up of the 320×170 frame.
"""

from __future__ import annotations

import math

import pygame

from mochitalk.companions import DEFAULT_COMPANION, normalize_companion, pose_files, pose_path
from mochitalk.themes import Theme
from mochitalk.ui.draw import Pen, alpha_rect, lighten, mix
from mochitalk.ui.layout import PORTRAIT

ASSET_SIZE = (300, 438)
POSE_FILES = pose_files()

_SOURCES: dict[tuple[str, str], pygame.Surface] = {}
_FRAMES: dict[tuple[str, str, int, int], pygame.Surface] = {}
_LOADED: set[str] = set()


def pose_for(phase: str) -> str:
    if phase in ("listening", "translating", "capturing"):
        return "listening"
    if phase == "speaking":
        return "speaking"
    return "idle"


def assets_ready(companion_id: str | None = None) -> bool:
    files = pose_files() if companion_id is None else pose_files(companion_id)
    return all(path.is_file() for path in files.values())


def _sources(companion_id: str) -> dict[str, pygame.Surface]:
    companion_id = normalize_companion(companion_id)
    if companion_id not in _LOADED:
        _LOADED.add(companion_id)
        for pose, path in pose_files(companion_id).items():
            if not path.is_file():
                continue
            try:
                _SOURCES[(companion_id, pose)] = pygame.image.load(str(path)).convert()
            except Exception:
                continue
    return {pose: _SOURCES[(companion_id, pose)] for pose in ("idle", "listening", "speaking") if (companion_id, pose) in _SOURCES}


def _cover(src: pygame.Surface, width: int, height: int) -> pygame.Surface:
    sw, sh = src.get_size()
    scale = max(width / sw, height / sh)
    tw = max(1, int(round(sw * scale)))
    th = max(1, int(round(sh * scale)))
    if (tw, th) == (sw, sh):
        scaled = src
    else:
        scaled = pygame.transform.smoothscale(src, (tw, th))
    x = max(0, (tw - width) // 2)
    y = max(0, int((th - height) * 0.12))
    if y + height > th:
        y = max(0, th - height)
    if x + width > tw:
        x = max(0, tw - width)
    return scaled.subsurface((x, y, width, height)).copy()


def _frame(companion_id: str, pose: str, width: int, height: int) -> pygame.Surface | None:
    key = (companion_id, pose, width, height)
    cached = _FRAMES.get(key)
    if cached is not None:
        return cached
    sources = _sources(companion_id)
    src = sources.get(pose) or sources.get("idle")
    if src is None:
        return None
    # 1:1 when the destination already matches the master asset.
    if (width, height) == src.get_size():
        photo = src.copy()
    else:
        photo = _cover(src, width, height)
    photo = photo.convert_alpha()
    vignette = pygame.Surface((width, height), pygame.SRCALPHA)
    start = int(height * 0.58)
    for y in range(start, height):
        t = (y - start) / max(1, height - start)
        alpha = int(188 * (t ** 1.25))
        pygame.draw.line(vignette, (8, 6, 8, alpha), (0, y), (width, y))
    photo.blit(vignette, (0, 0))
    radius = max(8, int(min(width, height) * 0.075))
    mask = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
    photo.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    if len(_FRAMES) > 24:
        _FRAMES.clear()
    _FRAMES[key] = photo
    return photo


def _rim(theme: Theme, phase: str, now: float) -> tuple[tuple[int, int, int], int]:
    attentive = phase in ("listening", "capturing")
    pulse = 0.5 + 0.5 * math.sin(now * (5.2 if attentive else 2.1))
    if phase == "error":
        return theme.warn, int(150 + 70 * pulse)
    if phase == "speaking":
        return mix(theme.accent_2, (255, 244, 224), 0.35 + 0.25 * pulse), int(120 + 90 * pulse)
    if phase == "translating":
        return mix(theme.accent, theme.accent_2, 0.35 + 0.45 * pulse), int(110 + 80 * pulse)
    if attentive:
        return mix(theme.accent, (255, 255, 255), 0.12 + 0.38 * pulse), int(130 + 100 * pulse)
    breathe = 0.45 + 0.15 * math.sin(now * 1.6)
    return mix(theme.accent, theme.accent_2, 0.3), int(70 + 50 * breathe)


def draw_portrait(
    surf: pygame.Surface,
    scale: int,
    theme: Theme,
    phase: str,
    now: float,
    companion_id: str = DEFAULT_COMPANION,
) -> bool:
    """Draw the framed portrait. Returns False when the art is missing."""
    companion_id = normalize_companion(companion_id)
    if not _sources(companion_id):
        return False
    pose = pose_for(phase)
    x, y, w, h = PORTRAIT
    bob = math.sin(now * 1.7) * (1.15 if phase in ("listening", "capturing") else 0.85)
    shake = math.sin(now * 26) * 0.7 if phase == "error" else 0.0
    y += bob
    x += shake
    color, alpha = _rim(theme, phase, now)
    alpha_rect(surf, scale, x - 2.2, y - 2.2, w + 4.4, h + 4.4, color, alpha // 3, radius=12)
    alpha_rect(surf, scale, x - 0.8, y - 0.8, w + 1.6, h + 1.6, color, alpha, radius=10, width=1.6)
    width = max(1, int(round(w * scale)))
    height = max(1, int(round(h * scale)))
    frame = _frame(companion_id, pose, width, height)
    if frame is None:
        return False
    surf.blit(frame, (int(round(x * scale)), int(round(y * scale))))
    pen = Pen(surf, scale)
    pen.rect(lighten(color, 0.25), x + 0.7, y + 0.7, w - 1.4, h - 1.4, width=1, radius=8)
    return True


def default_pose_path(pose: str = "idle"):
    return pose_path(DEFAULT_COMPANION, pose)
