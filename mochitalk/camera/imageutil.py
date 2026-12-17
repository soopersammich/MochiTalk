"""Fit a still into a small JPEG and a HUD thumbnail.

The full frame is capped at 1280×720. The dialogue card keeps only the thumbnail.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pygame

MAX_W = 1280
MAX_H = 720
THUMB_W = 240
THUMB_H = 135


def ensure_pygame() -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    if not pygame.get_init():
        pygame.init()
    if not pygame.font.get_init():
        pygame.font.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((1, 1))


def load_surface(data: bytes) -> pygame.Surface:
    ensure_pygame()
    if data[:3] == b"\xff\xd8\xff":
        suffix = ".jpg"
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        suffix = ".png"
    else:
        suffix = ".bmp"
    fd, name = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    path = Path(name)
    try:
        path.write_bytes(data)
        return pygame.image.load(str(path)).convert()
    finally:
        path.unlink(missing_ok=True)


def encode_image(surface: pygame.Surface, suffix: str = ".jpg") -> bytes:
    ensure_pygame()
    fd, name = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    path = Path(name)
    try:
        pygame.image.save(surface, str(path))
        return path.read_bytes()
    finally:
        path.unlink(missing_ok=True)


def fit_frame(data: bytes, max_w: int = MAX_W, max_h: int = MAX_H) -> bytes:
    """Return a JPEG (or PNG) no larger than ``max_w`` × ``max_h``."""
    surface = load_surface(data)
    width, height = surface.get_size()
    scale = min(1.0, max_w / max(1, width), max_h / max(1, height))
    if scale < 0.999:
        surface = pygame.transform.smoothscale(
            surface,
            (max(1, int(width * scale)), max(1, int(height * scale))),
        )
    if scale >= 0.999 and data[:3] == b"\xff\xd8\xff" and len(data) < 900_000:
        return data
    try:
        encoded = encode_image(surface, ".jpg")
        if encoded[:3] == b"\xff\xd8\xff":
            return encoded
    except (pygame.error, OSError):
        pass
    return encode_image(surface, ".png")


def make_thumb(data: bytes, width: int = THUMB_W, height: int = THUMB_H) -> bytes:
    surface = load_surface(data)
    thumb = pygame.transform.smoothscale(surface, (max(1, width), max(1, height)))
    return encode_image(thumb, ".png")
