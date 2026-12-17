"""Word wrap that breaks CJK per character and Latin per word."""

from __future__ import annotations

import pygame

from mochitalk.ui.fonts import FontBook, script_role

_CACHE: dict[tuple, pygame.Surface] = {}


def _groups(book: FontBook, text: str, size: int, bold: bool) -> list[tuple[pygame.font.Font, str]]:
    groups: list[tuple[pygame.font.Font, str]] = []
    for ch in text:
        font = book.font_for(ch, size, bold=bold and script_role(ch) == "latin")
        if groups and groups[-1][0] is font:
            groups[-1] = (font, groups[-1][1] + ch)
        else:
            groups.append((font, ch))
    return groups


def text_width(book: FontBook, text: str, size: int, bold: bool = False) -> int:
    if not text:
        return 0
    width = 0
    for font, chunk in _groups(book, text, size, bold):
        width += font.size(chunk)[0]
    return width


def render_line(book: FontBook, text: str, size: int, color: tuple[int, int, int], bold: bool = False) -> pygame.Surface:
    key = (text, size, color, bold)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached
    groups = _groups(book, text, size, bold)
    if not groups:
        surface = pygame.Surface((1, size), pygame.SRCALPHA)
        _CACHE[key] = surface
        return surface
    pieces = [font.render(chunk, True, color) for font, chunk in groups]
    width = sum(piece.get_width() for piece in pieces)
    height = max(piece.get_height() for piece in pieces)
    surface = pygame.Surface((max(1, width), max(1, height)), pygame.SRCALPHA)
    x = 0
    for piece in pieces:
        surface.blit(piece, (x, height - piece.get_height()))
        x += piece.get_width()
    if len(_CACHE) > 240:
        _CACHE.clear()
    _CACHE[key] = surface
    return surface


def _tokens(text: str) -> list[str]:
    tokens: list[str] = []
    buf = ""
    for ch in text:
        role = script_role(ch)
        if ch == " " or role != "latin":
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
        else:
            buf += ch
    if buf:
        tokens.append(buf)
    return tokens


def wrap_text(
    book: FontBook,
    text: str,
    size: int,
    max_width: int,
    max_lines: int,
    bold: bool = False,
) -> list[str]:
    if not text or max_lines <= 0:
        return []
    lines: list[str] = []
    truncated = False
    paragraphs = text.splitlines() or [""]
    for para_index, para in enumerate(paragraphs):
        if para_index and len(lines) >= max_lines:
            truncated = True
            break
        if not para:
            lines.append("")
            continue
        current = ""
        for token in _tokens(para):
            trial = current + token
            if current and text_width(book, trial, size, bold) > max_width:
                lines.append(current.rstrip())
                current = token.lstrip() if token == " " else token
                if len(lines) >= max_lines:
                    truncated = True
                    current = ""
                    break
            else:
                current = trial
        if truncated:
            break
        if current:
            lines.append(current.rstrip())
            if len(lines) > max_lines:
                truncated = True
                break
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        truncated = True
    if truncated and lines:
        last = lines[-1]
        while last and text_width(book, last + "…", size, bold) > max_width:
            last = last[:-1]
        lines[-1] = (last.rstrip() or last) + "…"
    elif len(lines) >= 2 and len(lines[-1]) <= 2 and len(lines[-2]) > 6:
        # Keep a trailing punctuation mark from sitting on a line by itself.
        previous = lines[-2]
        take = max(2, min(6, len(previous) // 3))
        if len(previous) - take >= 4:
            lines[-2] = previous[:-take].rstrip()
            lines[-1] = previous[-take:] + lines[-1]
    return lines[:max_lines]


def draw_lines(
    surf: pygame.Surface,
    book: FontBook,
    lines: list[str],
    color: tuple[int, int, int],
    x: float,
    y: float,
    size: int,
    scale: int,
    bold: bool = False,
    gap: int = 1,
) -> float:
    """Draw logical-pixel lines. `size` is the logical font size. Returns the height used."""
    pixel_size = max(8, int(size * scale))
    cursor = y
    for line in lines:
        if not line:
            cursor += size + gap
            continue
        image = render_line(book, line, pixel_size, color, bold)
        surf.blit(image, (int(round(x * scale)), int(round(cursor * scale))))
        cursor += image.get_height() / scale + gap
    return cursor - y
