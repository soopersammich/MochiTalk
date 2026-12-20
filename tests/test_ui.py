"""Headless 320x170 renders of the grimdark HUD."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pygame

from mochitalk.preview import render_previews, render_view, scenes
from mochitalk.themes import theme
from mochitalk.ui.fonts import FontBook
from mochitalk.ui.layout import PANEL, SCREEN_H, SCREEN_W, WAVE
from mochitalk.ui.text import text_width, wrap_text


def _diff(left: pygame.Surface, right: pygame.Surface, rect: tuple[int, int, int, int]) -> int:
    x, y, w, h = rect
    changes = 0
    for yy in range(y, y + h, 3):
        for xx in range(x, x + w, 3):
            if left.get_at((xx, yy)) != right.get_at((xx, yy)):
                changes += 1
    return changes


def _named(name: str):
    for filename, view in scenes():
        if filename == name:
            return view
    raise AssertionError(name)


def test_native_and_scaled_sizes() -> None:
    fonts = FontBook()
    idle = _named("mochitalk-obsidian-idle-en-ja.png")
    native = render_view(idle, scale=1, fonts=fonts)
    preview = render_view(idle, scale=3, fonts=fonts)
    assert native.get_size() == (SCREEN_W, SCREEN_H)
    assert preview.get_size() == (SCREEN_W * 3, SCREEN_H * 3)
    assert native.get_at((4, 4))[:3] == theme("obsidian_vigil").bar
    colors = {native.get_at((x, y))[:3] for y in range(0, SCREEN_H, 4) for x in range(0, SCREEN_W, 4)}
    assert len(colors) > 30


def test_themes_listening_and_overlays_change_pixels() -> None:
    fonts = FontBook()
    idle = render_view(_named("mochitalk-obsidian-idle-en-ja.png"), fonts=fonts)
    crimson = render_view(_named("mochitalk-crimson-nave.png"), fonts=fonts)
    incense = render_view(_named("mochitalk-incense-speaking.png"), fonts=fonts)
    listening = render_view(_named("mochitalk-obsidian-listening.png"), fonts=fonts)
    languages = render_view(_named("mochitalk-language-picker.png"), fonts=fonts)
    themes = render_view(_named("mochitalk-theme-picker.png"), fonts=fonts)
    companions = render_view(_named("mochitalk-companion-picker.png"), fonts=fonts)
    assert idle.get_at((4, 4))[:3] != crimson.get_at((4, 4))[:3]
    assert crimson.get_at((4, 4))[:3] == theme("crimson_nave").bar
    assert incense.get_at((4, 4))[:3] == theme("incense_ash").bar
    assert _diff(idle, listening, WAVE) > 15
    assert _diff(idle, languages, (20, 20, 280, 130)) > 40
    assert _diff(idle, themes, (20, 20, 280, 130)) > 40
    assert _diff(idle, companions, (20, 20, 280, 130)) > 40
    view = _named("mochitalk-obsidian-idle-en-ja.png")
    other = render_view(replace(view, translated_text="The vox answers"), fonts=fonts)
    assert _diff(idle, other, PANEL) > 8


def test_companion_portraits_change_the_left_stage() -> None:
    fonts = FontBook()
    sister = render_view(_named("mochitalk-sister-idle.png"), fonts=fonts)
    servo = render_view(_named("mochitalk-servo-idle.png"), fonts=fonts)
    sister_listen = render_view(_named("mochitalk-sister-listening.png"), fonts=fonts)
    sister_speak = render_view(_named("mochitalk-sister-speaking.png"), fonts=fonts)
    servo_listen = render_view(_named("mochitalk-servo-listening.png"), fonts=fonts)
    servo_speak = render_view(_named("mochitalk-servo-speaking.png"), fonts=fonts)
    stage = (2, 18, 100, 146)
    assert _diff(sister, servo, stage) > 40
    assert _diff(sister, sister_listen, stage) > 20
    assert _diff(sister, sister_speak, stage) > 20
    assert _diff(sister_listen, sister_speak, stage) > 20
    assert _diff(servo, servo_listen, stage) > 20
    assert _diff(servo, servo_speak, stage) > 20
    assert _diff(servo_listen, servo_speak, stage) > 20


def test_wrap_latin_and_cjk() -> None:
    book = FontBook()
    wrapped = wrap_text(book, "hello " * 30, 16, 90, 4)
    assert 1 < len(wrapped) <= 4
    assert all(text_width(book, line, 16) <= 90 or line.endswith("…") for line in wrapped)
    cjk = wrap_text(book, "駅" * 40, 16, 64, 3)
    assert len(cjk) >= 2
    if book.has_cjk:
        assert book.supports(book.get("cjk", 16), "駅")
        assert book.supports(book.get("cjk", 16), "한")


def test_preview_files(tmp_path: Path) -> None:
    paths = render_previews(tmp_path, scale=1)
    assert len(paths) >= 8
    for path in paths:
        assert path.suffix == ".png"
        assert path.stat().st_size > 2000
