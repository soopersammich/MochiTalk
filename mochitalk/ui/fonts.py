"""Font chain for Latin, Cyrillic, CJK, Arabic, Devanagari, and Thai.

Only the faces needed for the active scripts are opened. A CJK face is loaded
once and reused at each pixel size. On macOS the chain continues into Hiragino
Sans, PingFang, and Apple SD Gothic Neo so Japanese, Korean, and Chinese draw
without a separate font install.
"""

from __future__ import annotations

import os
from pathlib import Path

import pygame

LATIN_MATCH = (
    "notosans",
    "dejavusans",
    "liberationsans",
    "freesans",
    "helveticaneue",
    "helvetica",
    "arial",
)
CJK_MATCH = (
    "wenquanyimicrohei",
    "droidsansfallback",
    "notosanscjkjp",
    "notosanscjksc",
    "notosansjp",
    "hiraginosans",
    "hiraginokakugothicpro",
    "hiraginokakugothicpron",
    "pingfangsc",
    "pingfangtc",
    "pingfanghk",
    "applesdgothicneo",
    "stheitisc",
    "songtisc",
    "arialunicodems",
)
# Real files shipped with macOS. pygame's name matcher misses some of these.
MAC_CJK_FILES = (
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
    "/System/Library/Fonts/Supplemental/PingFang.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
)
MAC_FONT_ROOTS = (
    "/System/Library/Fonts",
    "/System/Library/Fonts/Supplemental",
    "/Library/Fonts",
)
_FONT_NEEDLES = ("hiragino", "ヒラギノ", "pingfang", "applesdgothic", "stheiti", "songti", "arial unicode")


def _match(names: tuple[str, ...], bold: bool = False) -> str | None:
    for name in names:
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return path
    return None


def first_existing(paths: tuple[str, ...]) -> str | None:
    for path in paths:
        if path and os.path.isfile(path):
            return path
    return None


def scan_font_dirs(roots: tuple[str, ...]) -> str | None:
    """Pick the best CJK face from a shallow directory list. Skips font asset caches."""
    found: list[tuple[int, str]] = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        try:
            names = os.listdir(root)
        except OSError:
            continue
        for name in names:
            lower = name.lower()
            if not lower.endswith((".ttc", ".ttf", ".otf")):
                continue
            if not any(needle in lower or needle in name for needle in _FONT_NEEDLES):
                continue
            if "hiragino" in lower or "ヒラギノ角ゴ" in name:
                rank = 0
            elif "pingfang" in lower:
                rank = 1
            elif "gothic" in lower:
                rank = 2
            else:
                rank = 3
            found.append((rank, os.path.join(root, name)))
    if not found:
        return None
    found.sort()
    return found[0][1]


def cjk_font_path() -> str | None:
    matched = _match(CJK_MATCH)
    if matched:
        return matched
    return first_existing(MAC_CJK_FILES) or scan_font_dirs(MAC_FONT_ROOTS)


def script_role(ch: str) -> str:
    code = ord(ch)
    if code < 128 or 0x00C0 <= code <= 0x024F or 0x0400 <= code <= 0x052F or 0x1E00 <= code <= 0x1EFF:
        return "latin"
    if 0x0600 <= code <= 0x06FF or 0x0750 <= code <= 0x077F or 0x08A0 <= code <= 0x08FF:
        return "ar"
    if 0x0900 <= code <= 0x097F:
        return "hi"
    if 0x0E00 <= code <= 0x0E7F:
        return "th"
    return "cjk"


class FontBook:
    def __init__(self) -> None:
        pygame.font.init()
        self.paths: dict[str, str | None] = {
            "latin": _match(LATIN_MATCH),
            "latin_bold": _match(("notosans", "dejavusans", "liberationsans", "helveticaneue", "helvetica", "arial"), bold=True)
            or _match(("helveticaneue", "helvetica", "arial")),
            "cjk": cjk_font_path(),
            "ar": _match(("notonaskharabic", "notosansarabic", "geeza", "damascus")),
            "hi": _match(("notosansdevanagari", "devanagarimt", "kohinoordevanagari")),
            "th": _match(("notosansthai", "notoloopedthai", "ayuthaya", "thonburi")),
        }
        self._fonts: dict[tuple[str, int], pygame.font.Font] = {}
        self._ok: dict[tuple[int, str], bool] = {}
        self._missing: dict[int, pygame.Surface] = {}

    @property
    def has_cjk(self) -> bool:
        return bool(self.paths.get("cjk"))

    def describe(self) -> str:
        names = []
        for role in ("latin", "cjk"):
            path = self.paths.get(role)
            if path:
                names.append(Path(path).stem.replace("-Regular", "").replace("Bold", " Bold"))
        return " + ".join(names) if names else "built-in"

    def get(self, role: str, size: int) -> pygame.font.Font:
        size = max(8, int(size))
        key = (role, size)
        cached = self._fonts.get(key)
        if cached is not None:
            return cached
        path = self.paths.get(role) or self.paths.get("latin")
        if path:
            font = pygame.font.Font(path, size)
        else:
            font = pygame.font.Font(None, size + 4)
        self._fonts[key] = font
        return font

    def font_for(self, ch: str, size: int, bold: bool = False) -> pygame.font.Font:
        role = script_role(ch)
        if role == "latin" and bold and self.paths.get("latin_bold"):
            candidate = self.get("latin_bold", size)
            if self.supports(candidate, ch):
                return candidate
        candidate = self.get(role, size)
        if self.supports(candidate, ch):
            return candidate
        for fallback in ("cjk", "latin", "ar", "hi", "th"):
            alt = self.get(fallback, size)
            if self.supports(alt, ch):
                return alt
        return candidate

    def supports(self, font: pygame.font.Font, ch: str) -> bool:
        key = (id(font), ch)
        cached = self._ok.get(key)
        if cached is not None:
            return cached
        metrics = font.metrics(ch)
        if not metrics or metrics[0] is None:
            self._ok[key] = False
            return False
        missing = self._missing_surface(font)
        rendered = font.render(ch, True, (255, 255, 255))
        ok = rendered.get_size() != missing.get_size() or rendered.get_buffer().raw != missing.get_buffer().raw
        self._ok[key] = ok
        return ok

    def _missing_surface(self, font: pygame.font.Font) -> pygame.Surface:
        key = id(font)
        cached = self._missing.get(key)
        if cached is None:
            cached = font.render("\uffff", True, (255, 255, 255))
            self._missing[key] = cached
        return cached
