"""Draw one 320x170 frame of the MochiTalk HUD."""

from __future__ import annotations

import math

import pygame

from mochitalk.languages import LANGUAGES, language
from mochitalk.models import View
from mochitalk.themes import THEMES, Theme, theme
from mochitalk.ui.draw import Pen, alpha_rect, darken, fill_rect, lighten, mix, vgradient
from mochitalk.ui.text import draw_lines, render_line, text_width, wrap_text
from mochitalk.ui.fonts import FontBook
from mochitalk.ui.layout import BAR_H, CHAR, PANEL, PORTRAIT, SCREEN_W, WAVE
from mochitalk.ui.particles import ParticleField
from mochitalk.ui.portrait import draw_portrait
from mochitalk.ui.scene import draw_scene
from mochitalk.ui.sprite import draw_mochi

_PHASE = {
    "idle": "IDLE",
    "listening": "LISTEN",
    "translating": "THINK",
    "speaking": "SPEAK",
    "error": "ERROR",
}


class Renderer:
    def __init__(self, fonts: FontBook | None = None, seed: int = 1) -> None:
        self.fonts = fonts
        self.particles = ParticleField(seed=seed)

    def draw(self, surf: pygame.Surface, view: View, scale: int = 1) -> None:
        if self.fonts is None:
            self.fonts = FontBook()
        palette = theme(view.theme_id)
        self.particles.set_kind(palette.particle)
        draw_scene(surf, scale, palette)
        self.particles.draw(surf, scale, palette, front=False)
        if not draw_portrait(surf, scale, palette, view.phase, view.now):
            draw_mochi(surf, scale, CHAR[0], CHAR[1], palette, view.phase, view.now, view.blink)
        self.particles.draw(surf, scale, palette, front=True)
        _panel(surf, scale, palette, view)
        _dialogue(surf, scale, palette, view, self.fonts)
        _chip(surf, scale, palette, view, self.fonts)
        _bar(surf, scale, palette, view, self.fonts)
        if view.overlay != "none":
            _overlay(surf, scale, palette, view, self.fonts)


_GLASS: dict[tuple, pygame.Surface] = {}


def _panel(surf: pygame.Surface, scale: int, palette: Theme, view: View) -> None:
    x, y, w, h = PANEL
    edge = palette.panel_edge
    if view.phase == "listening":
        pulse = 0.5 + 0.5 * math.sin(view.now * 5.0)
        edge = mix(palette.panel_edge, (255, 255, 255), 0.18 + 0.4 * pulse)
    elif view.phase == "speaking":
        edge = mix(palette.panel_edge, palette.accent_2, 0.35)
    alpha_rect(surf, scale, x + 1.5, y + 2.5, w, h, (0, 0, 0), 70, radius=9)
    _glass(surf, scale, palette)
    pen = Pen(surf, scale)
    pen.rect(edge, x, y, w, h, width=1.25, radius=8)
    pen.line(lighten(edge, 0.45), x + 10, y + 1.5, x + w - 10, y + 1.5, 1)
    _corners(surf, scale, x, y, w, h, edge)


def _glass(surf: pygame.Surface, scale: int, palette: Theme) -> None:
    x, y, w, h = PANEL
    key = (scale, palette.id, palette.panel)
    layer = _GLASS.get(key)
    if layer is None:
        pw = max(1, int(round(w * scale)))
        ph = max(1, int(round(h * scale)))
        layer = pygame.Surface((pw, ph), pygame.SRCALPHA)
        radius = min(int(round(8 * scale)), pw // 2, ph // 2)
        fill = (*darken(palette.panel, 0.12), 214)
        pygame.draw.rect(layer, fill, layer.get_rect(), border_radius=radius)
        sheen_h = max(1, int(7 * scale))
        for row in range(min(sheen_h, ph)):
            fade = int(26 * (1 - row / sheen_h))
            pygame.draw.line(layer, (255, 255, 255, fade), (radius, row + 1), (pw - radius, row + 1))
        if len(_GLASS) > 8:
            _GLASS.clear()
        _GLASS[key] = layer
    surf.blit(layer, (int(round(x * scale)), int(round(y * scale))))


def _corners(surf, scale, x, y, w, h, color) -> None:
    pen = Pen(surf, scale)
    length = 9
    pen.line(color, x + 2, y + 2, x + 2 + length, y + 2, 1.6)
    pen.line(color, x + 2, y + 2, x + 2, y + 2 + length, 1.6)
    pen.line(color, x + w - 2, y + 2, x + w - 2 - length, y + 2, 1.6)
    pen.line(color, x + w - 2, y + 2, x + w - 2, y + 2 + length, 1.6)
    pen.line(color, x + 2, y + h - 2, x + 2 + length, y + h - 2, 1.6)
    pen.line(color, x + 2, y + h - 2, x + 2, y + h - 2 - length, 1.6)
    pen.line(color, x + w - 2, y + h - 2, x + w - 2 - length, y + h - 2, 1.6)
    pen.line(color, x + w - 2, y + h - 2, x + w - 2, y + h - 2 - length, 1.6)


def _dialogue(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    x, y, w, h = PANEL
    left = x + 8
    width = w - 16
    cursor = y + 8
    if view.phase == "listening":
        cursor = _label(surf, scale, fonts, "LISTENING", left, cursor, palette.accent)
        _waveform(surf, scale, WAVE, view.waveform or _auto_bars(view.now), palette)
        cursor = WAVE[1] + WAVE[3] + 6
        message = "Live mic is open" if view.mode == "live" else (
            "Tap TAB again to send" if view.ptt_latched else "Release TAB to send"
        )
        _paragraph(surf, scale, fonts, message, left, cursor, width, 13, palette.text, 2)
        _hint(surf, scale, fonts, view.hint or "ESC cancel", palette)
        return
    if view.phase == "translating":
        source = view.source_text or "Hearing you"
        cursor = _label(surf, scale, fonts, _you_label(view), left, cursor, palette.text_dim)
        cursor += _paragraph(surf, scale, fonts, source, left, cursor, width, 13, palette.text_dim, 2)
        cursor += 4
        _rule(surf, scale, left, cursor, width, palette)
        cursor += 6
        dots = "." * (int(view.now * 3) % 3 + 1)
        cursor = _label(surf, scale, fonts, _mochi_label(view), left, cursor, palette.accent)
        _paragraph(surf, scale, fonts, "Translating" + dots, left, cursor, width, 15, palette.text, 2, bold=True)
        return
    if view.phase == "error":
        cursor = _label(surf, scale, fonts, "ERROR", left, cursor, palette.warn)
        _paragraph(surf, scale, fonts, view.error or "Something went wrong", left, cursor, width, 14, palette.warn, 4)
        _hint(surf, scale, fonts, view.hint or "ESC back", palette)
        return
    if view.mode == "type" and view.draft and view.phase in ("idle", "speaking"):
        cursor = _label(surf, scale, fonts, "DRAFT", left, cursor, palette.accent_2)
        shown = view.draft + ("|" if view.show_cursor else "")
        cursor += _paragraph(surf, scale, fonts, shown, left, cursor, width, 14, palette.text, 3, bold=True)
        if view.translated_text:
            cursor += 3
            _rule(surf, scale, left, cursor, width, palette)
            cursor += 5
            _paragraph(surf, scale, fonts, view.translated_text, left, cursor, width, 13, palette.text_dim, 2)
        _hint(surf, scale, fonts, view.hint, palette)
        return
    if view.source_text or view.translated_text:
        cursor = _label(surf, scale, fonts, _you_label(view), left, cursor, palette.text_dim)
        cursor += _paragraph(surf, scale, fonts, view.source_text, left, cursor, width, 13, palette.text_dim, 2)
        cursor += 3
        _rule(surf, scale, left, cursor, width, palette)
        cursor += 5
        cursor = _label(surf, scale, fonts, _mochi_label(view), left, cursor, palette.accent)
        _paragraph(
            surf, scale, fonts, view.translated_text, left, cursor, width, 15, palette.text, 3, bold=True
        )
        _hint(surf, scale, fonts, view.note or view.hint, palette)
        return
    prompt = {
        "live": "Listening for a voice.",
        "type": "Type a line, then press Enter.",
    }.get(view.mode, "Hold TAB to talk, or tap it.")
    cursor = _label(surf, scale, fonts, "MOCHI", left, cursor, palette.accent)
    _paragraph(surf, scale, fonts, prompt, left, cursor, width, 15, palette.text, 3, bold=True)
    _hint(surf, scale, fonts, view.hint, palette)


def _you_label(view: View) -> str:
    return f"YOU  {language(view.source_lang).code.upper()}"


def _mochi_label(view: View) -> str:
    return f"MOCHI  {language(view.target_lang).code.upper()}"


def _label(surf, scale, fonts, text, x, y, color) -> float:
    draw_lines(surf, fonts, [text], color, x, y, 11, scale, bold=True)
    return y + 13


def _paragraph(surf, scale, fonts, text, x, y, width, size, color, lines, bold=False) -> float:
    pixel = max(8, int(size * scale))
    wrapped = wrap_text(fonts, text, pixel, int(width * scale), lines, bold)
    if not wrapped:
        return size
    return draw_lines(surf, fonts, wrapped, color, x, y, size, scale, bold=bold, gap=0)


def _rule(surf, scale, x, y, width, palette: Theme) -> None:
    pen = Pen(surf, scale)
    steps = 8
    for index in range(steps):
        t = index / max(1, steps - 1)
        fade = abs(t - 0.5) * 2
        color = mix(palette.accent, palette.panel, 0.15 + 0.75 * fade)
        pen.line(color, x + width * index / steps, y, x + width * (index + 1) / steps, y, 1)


def _hint(surf, scale, fonts, text, palette: Theme) -> None:
    if not text:
        return
    x, y, w, h = PANEL
    pixel = max(8, 10 * scale)
    wrapped = wrap_text(fonts, text, pixel, int((w - 16) * scale), 1)
    if not wrapped:
        return
    draw_lines(surf, fonts, wrapped, palette.text_soft, x + 8, y + h - 14, 10, scale)


def _waveform(surf, scale, rect, bins: list[float], palette: Theme) -> None:
    x, y, w, h = rect
    count = max(1, len(bins))
    gap = 2.2
    bar_w = max(2.2, (w - gap * (count - 1)) / count)
    radius = bar_w * 0.48
    pen = Pen(surf, scale)
    track = mix(palette.panel, palette.accent, 0.28)
    for index, value in enumerate(bins):
        bx = x + index * (bar_w + gap)
        pen.rect(track, bx, y, bar_w, h, radius=radius)
        height = max(3, h * max(0.08, min(1.0, value)))
        color = mix(palette.accent, palette.accent_2, index / max(1, count - 1))
        pen.rect(color, bx, y + h - height, bar_w, height, radius=radius)


def _auto_bars(now: float) -> list[float]:
    return [0.25 + 0.75 * abs(math.sin(now * 6 + index * 0.55)) for index in range(18)]


def _chip(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    label = _PHASE.get(view.phase, "IDLE")
    px, py, pw, ph = PORTRAIT
    chip_w = 68
    chip_h = 14
    chip_x = px + (pw - chip_w) / 2
    chip_y = py + ph - chip_h - 3
    if view.phase == "error":
        bg, fg, alpha = palette.warn, palette.outline, 235
    elif view.phase == "listening":
        bg, fg, alpha = palette.accent, palette.outline, 235
    elif view.phase == "speaking":
        bg, fg, alpha = palette.accent_2, palette.outline, 235
    elif view.phase == "translating":
        bg, fg, alpha = mix(palette.accent, palette.accent_2, 0.5), palette.outline, 230
    else:
        bg, fg, alpha = palette.bar, palette.accent, 210
    alpha_rect(surf, scale, chip_x, chip_y, chip_w, chip_h, bg, alpha, radius=5)
    size = max(8, 10 * scale)
    image = render_line(fonts, label, size, fg, True)
    x = int((chip_x + chip_w / 2) * scale - image.get_width() / 2)
    surf.blit(image, (x, int((chip_y + 2) * scale)))


def _bar(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    fill_rect(surf, scale, 0, 0, SCREEN_W, BAR_H, palette.bar)
    Pen(surf, scale).line(palette.accent, 0, BAR_H - 1, SCREEN_W, BAR_H - 1, 1)
    src = language(view.source_lang).code.upper()
    dst = language(view.target_lang).code.upper()
    pair = f"{src}  ↔  {dst}"
    pair_w = 10 + text_width(fonts, pair, max(8, 11 * scale), True) / scale
    alpha_rect(surf, scale, 8, 2, pair_w, 12, mix(palette.bar, palette.accent, 0.35), 230, radius=4)
    draw_lines(surf, fonts, [pair], palette.text, 12, 2, 11, scale, bold=True)
    mode = view.mode.upper()
    mode_x = max(86, 8 + pair_w + 4)
    mode_w = 8 + text_width(fonts, mode, max(8, 10 * scale), True) / scale
    fill_rect(surf, scale, mode_x, 2, mode_w, 12, mix(palette.bar, palette.accent, 0.45), radius=4)
    draw_lines(surf, fonts, [mode], palette.text, mode_x + 4, 2, 10, scale, bold=True)
    draw_lines(surf, fonts, [view.backend_short], palette.accent_2, mode_x + mode_w + 6, 2, 10, scale, bold=True)
    draw_lines(surf, fonts, ["MOCHI"], palette.text_dim, 168, 2, 11, scale, bold=True)
    _status_icons(surf, scale, palette, view)


def _status_icons(surf, scale, palette: Theme, view: View) -> None:
    if view.wifi == "up":
        wifi_color = palette.good
    elif view.wifi == "eth":
        wifi_color = palette.accent_2
    else:
        wifi_color = palette.text_soft
    mic_color = palette.good if view.mic == "ok" else palette.accent if view.mic == "sim" else palette.text_soft
    pen = Pen(surf, scale)
    for index, height in enumerate((3, 5, 7, 9)):
        pen.rect(wifi_color, 278 + index * 3.2, 13 - height, 2.2, height, radius=0.4)
    pen.rect(mic_color, 300, 3, 6, 7, radius=2)
    pen.rect(mic_color, 301.4, 9.2, 3.2, 2)
    pen.line(mic_color, 299, 12, 307, 12, 1.2)
    if view.wifi == "down":
        pen.line(palette.warn, 278, 12, 290, 3, 1.3)
    if view.mic == "no":
        pen.line(palette.warn, 299, 12, 308, 3, 1.3)


def _overlay(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    dim = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 150))
    surf.blit(dim, (0, 0))
    fill_rect(surf, scale, 8, 8, 304, 154, palette.panel, radius=8)
    fill_rect(surf, scale, 8, 8, 304, 154, palette.panel_edge, width=1.4, radius=8)
    if view.overlay == "language":
        _language_menu(surf, scale, palette, view, fonts)
    elif view.overlay == "theme":
        _theme_menu(surf, scale, palette, view, fonts)
    elif view.overlay == "settings":
        _settings_menu(surf, scale, palette, view, fonts)
    elif view.overlay == "history":
        _history_menu(surf, scale, palette, view, fonts)
    else:
        _help_menu(surf, scale, palette, view, fonts)


def _language_menu(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    side = "TARGET" if view.lang_side == "target" else "SOURCE"
    title = f"Set {side}   {view.lang_index + 1}/{len(LANGUAGES)}"
    draw_lines(surf, fonts, [title], palette.accent, 16, 14, 14, scale, bold=True)
    visible = 6
    start = max(0, min(view.lang_index - 2, len(LANGUAGES) - visible))
    row_h = 16
    for offset in range(visible):
        index = start + offset
        if index >= len(LANGUAGES):
            break
        lang = LANGUAGES[index]
        y = 34 + offset * row_h
        if index == view.lang_index:
            fill_rect(surf, scale, 14, y - 1, 292, row_h - 1, mix(palette.panel, palette.accent, 0.28), radius=3)
        native = lang.native if lang.native != lang.name else lang.name
        draw_lines(surf, fonts, [native], palette.text, 18, y, 13, scale, bold=index == view.lang_index)
        if lang.native != lang.name:
            draw_lines(surf, fonts, [lang.name], palette.text_dim, 118, y + 1, 11, scale)
        _badge(surf, scale, fonts, "SRC", 232, y, palette, lang.code == view.source_lang)
        _badge(surf, scale, fonts, "TGT", 266, y, palette, lang.code == view.target_lang)
    draw_lines(surf, fonts, ["F X move    Z C side    OK keep    ESC undo"], palette.text_soft, 16, 146, 10, scale)


def _badge(surf, scale, fonts, text, x, y, palette: Theme, lit: bool) -> None:
    bg = palette.accent if lit else mix(palette.panel, palette.text_dim, 0.25)
    fg = palette.outline if lit else palette.text_dim
    fill_rect(surf, scale, x, y, 28, 13, bg, radius=3)
    draw_lines(surf, fonts, [text], fg, x + 4, y + 1, 9, scale, bold=True)


def _theme_menu(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    draw_lines(surf, fonts, ["Themes"], palette.accent, 16, 14, 14, scale, bold=True)
    for index, item in enumerate(THEMES):
        y = 36 + index * 38
        selected = index == view.theme_index
        fill_rect(surf, scale, 16, y, 288, 34, mix(palette.panel, item.panel, 0.55), radius=6)
        if selected:
            fill_rect(surf, scale, 16, y, 288, 34, palette.accent, width=1.6, radius=6)
        vgradient(surf, scale, 22, y + 6, 36, 22, item.sky_top, item.sky_bottom, steps=8)
        fill_rect(surf, scale, 22, y + 6, 36, 22, item.accent, width=1, radius=2)
        draw_lines(surf, fonts, [item.name], palette.text if not selected else item.accent, 68, y + 8, 15, scale, bold=True)
        if selected:
            draw_lines(surf, fonts, ["showing"], item.accent_2, 230, y + 10, 11, scale, bold=True)
    draw_lines(surf, fonts, ["F X choose    OK keep    ESC undo"], palette.text_soft, 16, 146, 10, scale)


def _settings_menu(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    draw_lines(surf, fonts, ["Backend"], palette.accent, 16, 14, 14, scale, bold=True)
    rows = view.settings_rows or [("free", "Free online", "no key")]
    for index, row in enumerate(rows[:5]):
        label = row[1]
        detail = row[2]
        y = 36 + index * 20
        if index == view.settings_index:
            fill_rect(surf, scale, 14, y - 2, 292, 18, mix(palette.panel, palette.accent, 0.28), radius=3)
        draw_lines(surf, fonts, [label], palette.text, 18, y, 13, scale, bold=index == view.settings_index)
        pixel = max(8, 10 * scale)
        short = wrap_text(fonts, detail, pixel, int(150 * scale), 1)
        if short:
            draw_lines(surf, fonts, short, palette.text_dim, 150, y + 1, 10, scale)
    draw_lines(surf, fonts, ["F X choose    OK keep    ESC undo"], palette.text_soft, 16, 146, 10, scale)


def _history_menu(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    draw_lines(surf, fonts, ["History"], palette.accent, 16, 14, 14, scale, bold=True)
    rows = view.history_rows
    if not rows:
        draw_lines(surf, fonts, ["No translations yet."], palette.text_dim, 18, 48, 14, scale)
    visible = 5
    start = max(0, min(view.history_index - 2, len(rows) - visible))
    for offset in range(min(visible, len(rows))):
        index = start + offset
        pair, _source, translated = rows[index]
        y = 34 + offset * 20
        if index == view.history_index:
            fill_rect(surf, scale, 14, y - 2, 292, 18, mix(palette.panel, palette.accent, 0.28), radius=3)
        draw_lines(surf, fonts, [pair], palette.accent_2, 18, y, 11, scale, bold=True)
        pixel = max(8, 12 * scale)
        line = wrap_text(fonts, translated, pixel, int(230 * scale), 1)
        if line:
            draw_lines(surf, fonts, line, palette.text, 70, y, 12, scale)
    draw_lines(surf, fonts, ["F X move    OK replay    ESC back"], palette.text_soft, 16, 146, 10, scale)


def _help_menu(surf, scale, palette: Theme, view: View, fonts: FontBook) -> None:
    del view
    draw_lines(surf, fonts, ["MochiTalk keys"], palette.accent, 16, 14, 14, scale, bold=True)
    left = (
        ("TAB", "Talk"),
        ("SPC", "Talk / space"),
        ("S", "Swap"),
        ("M", "PTT live type"),
        ("L", "Languages"),
        ("T", "Themes"),
    )
    right = (
        ("B", "Backend"),
        ("H", "Help"),
        ("R", "Replay"),
        ("OK", "Send / confirm"),
        ("ESC", "Back"),
        ("FZXC", "Move"),
    )
    for index, (key, desc) in enumerate(left):
        y = 34 + index * 16
        draw_lines(surf, fonts, [key], palette.accent_2, 16, y, 11, scale, bold=True)
        draw_lines(surf, fonts, [desc], palette.text, 62, y, 11, scale)
    for index, (key, desc) in enumerate(right):
        y = 34 + index * 16
        draw_lines(surf, fonts, [key], palette.accent_2, 168, y, 11, scale, bold=True)
        draw_lines(surf, fonts, [desc], palette.text, 210, y, 11, scale)
    draw_lines(surf, fonts, ["WASD in menus. CTRL+key while typing."], palette.text_soft, 16, 146, 10, scale)
