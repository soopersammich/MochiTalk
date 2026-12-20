"""Still frames of the HUD for screenshots and headless tests."""

from __future__ import annotations

import os
from pathlib import Path

import pygame

from mochitalk.camera.samples import sample_at, sample_png
from mochitalk.models import View
from mochitalk.phrases import PHRASES, welcome
from mochitalk.ui.fonts import FontBook
from mochitalk.ui.layout import SCREEN_H, SCREEN_W
from mochitalk.ui.renderer import Renderer

SPEECH_BARS = [
    0.22, 0.48, 0.86, 0.55, 0.97, 0.72, 0.38, 0.9,
    0.6, 1.0, 0.5, 0.78, 0.34, 0.92, 0.64, 0.4, 0.7, 0.28,
]


def ensure_display() -> None:
    if not pygame.get_init():
        pygame.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((SCREEN_W, SCREEN_H))


def render_view(view: View, scale: int = 1, seed: int = 7, fonts: FontBook | None = None) -> pygame.Surface:
    ensure_display()
    surface = pygame.Surface((SCREEN_W * scale, SCREEN_H * scale))
    Renderer(fonts=fonts, seed=seed).draw(surface, view, scale)
    return surface


def scenes() -> list[tuple[str, View]]:
    source, translated = welcome("en", "ja")
    history = [
        (f"EN→JA", entry["en"], entry["ja"])
        for entry in PHRASES[:4]
    ]
    base = dict(
        source_lang="en",
        target_lang="ja",
        source_text=source,
        translated_text=translated,
        backend_short="DEMO",
        wifi="up",
        mic="sim",
        now=0.55,
        hint="TAB talk   S swap   P ally   H help",
        lang_index=1,
        companion_id="sister",
    )
    servo = {**base, "companion_id": "servo"}
    return [
        ("mochitalk-obsidian-idle-en-ja.png", View(theme_id="obsidian_vigil", phase="idle", mode="ptt", **base)),
        (
            "mochitalk-obsidian-listening.png",
            View(
                theme_id="obsidian_vigil",
                phase="listening",
                mode="ptt",
                waveform=list(SPEECH_BARS),
                hint="Release to send   ESC cancel",
                **{k: v for k, v in base.items() if k != "hint"},
            ),
        ),
        (
            "mochitalk-language-picker.png",
            View(
                theme_id="obsidian_vigil",
                phase="idle",
                mode="ptt",
                overlay="language",
                lang_side="target",
                **base,
            ),
        ),
        (
            "mochitalk-theme-picker.png",
            View(theme_id="obsidian_vigil", phase="idle", mode="ptt", overlay="theme", theme_index=0, **base),
        ),
        (
            "mochitalk-companion-picker.png",
            View(
                theme_id="obsidian_vigil",
                phase="idle",
                mode="ptt",
                overlay="companion",
                companion_index=0,
                **base,
            ),
        ),
        (
            "mochitalk-crimson-nave.png",
            View(theme_id="crimson_nave", phase="idle", mode="ptt", backend_short="FREE", **{k: v for k, v in base.items() if k != "backend_short"}),
        ),
        (
            "mochitalk-crimson-listening.png",
            View(
                theme_id="crimson_nave",
                phase="listening",
                mode="live",
                waveform=list(SPEECH_BARS),
                hint="Live mic   ESC cancel",
                backend_short="FREE",
                **{k: v for k, v in base.items() if k not in ("hint", "backend_short")},
            ),
        ),
        (
            "mochitalk-incense-speaking.png",
            View(theme_id="incense_ash", phase="speaking", mode="ptt", **base),
        ),
        (
            "mochitalk-history.png",
            View(
                theme_id="obsidian_vigil",
                phase="idle",
                mode="ptt",
                overlay="history",
                history_rows=history,
                history_index=0,
                **base,
            ),
        ),
        (
            "mochitalk-sister-idle.png",
            View(theme_id="obsidian_vigil", phase="idle", mode="ptt", **base),
        ),
        (
            "mochitalk-sister-listening.png",
            View(
                theme_id="obsidian_vigil",
                phase="listening",
                mode="ptt",
                waveform=list(SPEECH_BARS),
                hint="Release to send   ESC cancel",
                **{k: v for k, v in base.items() if k != "hint"},
            ),
        ),
        (
            "mochitalk-sister-speaking.png",
            View(theme_id="obsidian_vigil", phase="speaking", mode="ptt", **base),
        ),
        (
            "mochitalk-servo-idle.png",
            View(theme_id="obsidian_vigil", phase="idle", mode="ptt", **servo),
        ),
        (
            "mochitalk-servo-listening.png",
            View(
                theme_id="obsidian_vigil",
                phase="listening",
                mode="ptt",
                waveform=list(SPEECH_BARS),
                hint="Release to send   ESC cancel",
                **{k: v for k, v in servo.items() if k != "hint"},
            ),
        ),
        (
            "mochitalk-servo-speaking.png",
            View(theme_id="obsidian_vigil", phase="speaking", mode="ptt", **servo),
        ),
        (
            "mochitalk-type-mode.png",
            View(
                theme_id="obsidian_vigil",
                phase="idle",
                mode="type",
                draft="Excuse me, where is the station?",
                show_cursor=True,
                hint="ENTER send   TAB talk   CTRL+S swap",
                **{k: v for k, v in base.items() if k != "hint"},
            ),
        ),
        (
            "mochitalk-cam-viewfinder.png",
            View(
                theme_id="obsidian_vigil",
                phase="idle",
                mode="cam",
                hint="TAB  SPACE  ENTER snap",
                **{k: v for k, v in base.items() if k != "hint"},
            ),
        ),
        (
            "mochitalk-cam-ramen.png",
            View(
                theme_id="crimson_nave",
                phase="speaking",
                mode="cam",
                source_lang="ja",
                target_lang="en",
                photo_lang="ja",
                source_text=sample_at(0).source_text,
                translated_text=sample_at(0).translations["en"],
                thumb=sample_png(sample_at(0)),
                hint="TAB snap again   H history",
                backend_short="DEMO",
                wifi="up",
                mic="sim",
                now=0.62,
                companion_id="sister",
            ),
        ),
        (
            "mochitalk-cam-station.png",
            View(
                theme_id="incense_ash",
                phase="speaking",
                mode="cam",
                source_lang="ja",
                target_lang="en",
                photo_lang="ja",
                source_text=sample_at(1).source_text,
                translated_text=sample_at(1).translations["en"],
                thumb=sample_png(sample_at(1)),
                hint="TAB snap again   H history",
                backend_short="DEMO",
                wifi="up",
                mic="sim",
                now=0.7,
                companion_id="servo",
            ),
        ),
    ]


def render_previews(directory: Path, scale: int = 3) -> list[Path]:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    directory.mkdir(parents=True, exist_ok=True)
    ensure_display()
    fonts = FontBook()
    written: list[Path] = []
    for name, view in scenes():
        image = render_view(view, scale=scale, fonts=fonts)
        path = directory / name
        pygame.image.save(image, str(path))
        written.append(path)
    return written
