"""Event loop for the Cardputer Zero and for desktop preview."""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from pathlib import Path

from mochitalk import __version__
from mochitalk.audio.capture import Microphone, mic_present, net_status
from mochitalk.audio.playback import Speaker
from mochitalk.audio.vad import EnergyVAD
from mochitalk.audio.wavutil import chime_wav
from mochitalk.backends.router import Router
from mochitalk.config import apply_overrides, default_config_path, load_config, save_config
from mochitalk.inputmap import from_pygame
from mochitalk.models import Turn
from mochitalk.phrases import welcome
from mochitalk.pipeline import Job, Pipeline
from mochitalk.state import Session
from mochitalk.companions import COMPANION_IDS
from mochitalk.themes import THEME_IDS
from mochitalk.ui.layout import SCREEN_H, SCREEN_W
from mochitalk.viewbuild import build_view

log = logging.getLogger("mochitalk")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="mochitalk",
        description="Grimdark real-time translator for the M5Stack Cardputer Zero",
    )
    parser.add_argument("--demo", action="store_true", help="Simulated translations, no mic or network")
    parser.add_argument("--windowed", action="store_true", help="Open a desktop window")
    parser.add_argument("--fullscreen", action="store_true", help="Use the device display")
    parser.add_argument("--scale", type=int, default=0, help="Integer scale. Try 3 for a desktop preview")
    parser.add_argument("--backend", choices=["free", "openai", "groq", "offline", "demo"])
    parser.add_argument("--source", help="Source language code, for example en")
    parser.add_argument("--target", help="Target language code, for example ja")
    parser.add_argument("--theme", choices=list(THEME_IDS))
    parser.add_argument("--companion", choices=list(COMPANION_IDS))
    parser.add_argument("--mode", choices=["ptt", "live", "type", "cam"])
    parser.add_argument("--image", metavar="PATH", help="Translate this photo instead of opening the camera")
    parser.add_argument("--config", help="Config JSON path")
    parser.add_argument("--render-previews", metavar="DIR", help="Write HUD screenshots and exit")
    parser.add_argument("--preview-scale", type=int, default=3)
    parser.add_argument("--version", action="version", version=f"MochiTalk {__version__}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.render_previews:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        from mochitalk.preview import render_previews

        paths = render_previews(Path(args.render_previews), max(1, args.preview_scale))
        for path in paths:
            log.info("wrote %s", path)
        return 0

    if sys.platform == "darwin":
        # Keep --scale 3 at 960x510 points. Otherwise Retina stretches the window.
        os.environ.setdefault("SDL_VIDEO_HIGHDPI_DISABLED", "1")
    path = Path(args.config).expanduser() if args.config else default_config_path()
    config = load_config(path)
    backend_before_demo = config.backend
    apply_overrides(
        config,
        backend=args.backend,
        source=args.source,
        target=args.target,
        theme=args.theme,
        companion=args.companion,
        mode=args.mode,
        demo=args.demo,
    )
    if args.image and not args.mode:
        config.mode = "cam"
    try:
        return run(config, args, path, backend_before_demo if args.demo else None)
    except KeyboardInterrupt:
        return 0


def run(config, args, path: Path, restore_backend: str | None = None) -> int:
    import pygame

    pygame.init()
    screen, scale = open_screen(pygame, args)
    pygame.display.set_caption("MochiTalk")
    pygame.key.set_repeat(380, 70)
    session = Session(
        mode=config.mode,
        source=config.source_lang,
        target=config.target_lang,
        theme=config.theme,
        companion=config.companion,
        backend=config.backend,
        hold_ms=config.ptt_hold_ms,
        history_limit=config.history_limit,
    )
    demo = config.backend == "demo"
    if demo:
        source, translated = welcome(session.source_lang, session.target_lang)
        session.source_text = source
        session.translated_text = translated
        session.history.append(
            Turn(source, translated, session.source_lang, session.target_lang, chime_wav(translated))
        )
        session.wifi = "up"
        session.mic = "sim"
    else:
        session.mic = "ok" if mic_present() else "no"
        session.wifi = net_status()

    router = Router(config)
    pipeline = Pipeline(router)
    speaker = Speaker()
    mic = Microphone(config.sample_rate)
    vad = EnergyVAD(
        sample_rate=config.sample_rate,
        threshold=config.vad_threshold,
        silence_ms=config.vad_silence_ms,
        max_ms=int(config.max_utterance_s * 1000),
    )
    from mochitalk.ui.fonts import FontBook
    from mochitalk.ui.renderer import Renderer

    fonts = FontBook()
    renderer = Renderer(fonts=fonts, seed=3)
    log.info("MochiTalk %s backend=%s font=%s", __version__, config.backend, fonts.describe())
    clock = pygame.time.Clock()
    frame = pygame.Surface((SCREEN_W * scale, SCREEN_H * scale))
    audio = bytearray()
    listen_mark = 0.0
    speak_mark = 0.0
    live_mark = time.monotonic()
    net_mark = 0.0
    running = True
    image_path = str(Path(args.image).expanduser()) if getattr(args, "image", None) else ""
    sample_index = 0
    auto_snap = bool(image_path) and session.mode == "cam"
    snap_at = 0.0
    held_result = None

    def save_settings() -> None:
        # --demo is a one-shot preview. Don't overwrite a saved cloud or free backend.
        if restore_backend is not None and session.backend == "demo":
            config.backend = restore_backend
        else:
            config.backend = session.backend
        config.source_lang = session.source_lang
        config.target_lang = session.target_lang
        config.mode = session.mode
        config.theme = session.theme
        config.companion = session.companion
        try:
            save_config(config, path)
        except OSError as exc:
            log.warning("could not save config: %s", exc)

    def apply(intent) -> bool:
        nonlocal listen_mark, speak_mark, audio, sample_index, snap_at
        if intent.action in ("", "none", "navigate", "home"):
            return True
        if intent.action == "quit":
            save_settings()
            return False
        if intent.action == "start_listen":
            speaker.stop()
            vad.reset()
            audio = bytearray()
            listen_mark = time.monotonic()
            if not demo and not mic.open and not mic.start():
                session.on_error(mic.error or "No microphone. Press M for TYPE mode.")
            return True
        if intent.action == "stop_listen":
            pcm = bytes(audio)
            audio = bytearray()
            if not demo and session.mode != "live":
                mic.stop()
            minimum = int(config.sample_rate * 2 * 0.25)
            if not demo and len(pcm) < minimum:
                session.on_error("Too short. Hold TAB a little longer.", intent.generation)
                return True
            pipeline.submit(
                Job(
                    "audio",
                    intent.generation,
                    session.source_lang,
                    session.target_lang,
                    pcm=pcm,
                    sample_rate=config.sample_rate,
                )
            )
            return True
        if intent.action == "cancel_listen":
            audio = bytearray()
            speaker.stop()
            if not demo and session.mode != "live":
                mic.stop()
            return True
        if intent.action == "translate":
            pipeline.submit(
                Job("text", intent.generation, session.source_lang, session.target_lang, text=intent.text)
            )
            return True
        if intent.action == "capture":
            speaker.stop()
            snap_at = time.monotonic()
            pipeline.submit(
                Job(
                    "image",
                    intent.generation,
                    session.source_lang,
                    session.target_lang,
                    demo=demo,
                    image_path=image_path,
                    sample_index=sample_index,
                )
            )
            sample_index += 1
            return True
        if intent.action in ("replay", "replay_history"):
            _replay(intent)
            return True
        if intent.action == "changed":
            save_settings()
        return True

    def _apply_result(result, now_s: float) -> None:
        nonlocal speak_mark
        if result.ok and result.kind == "replay":
            if session.on_replay_ready(result.audio, result.generation, result.note):
                if result.audio:
                    speaker.play(result.audio)
                    speak_mark = now_s
            return
        if result.ok:
            applied = session.on_translated(
                result.source_text,
                result.translated_text,
                result.audio,
                result.generation,
                result.note,
                result_source(session, result),
                result_target(session, result),
                thumb=result.thumb,
                from_camera=result.kind == "image",
            )
            if applied and result.audio:
                speaker.play(result.audio)
                speak_mark = now_s
            return
        session.on_error(result.error, result.generation)

    def _replay(intent) -> None:
        nonlocal speak_mark
        if not session.history:
            return
        index = intent.history_index
        if index < 0 or index >= len(session.history):
            index = len(session.history) - 1
        turn = session.history[index]
        session.history_index = index
        if turn.audio:
            speaker.play(turn.audio)
            session.phase = "speaking"
            speak_mark = time.monotonic()
            return
        pipeline.submit(
            Job(
                "replay",
                intent.generation,
                turn.source_lang,
                turn.target_lang,
                text=turn.translated_text,
                speak_lang=turn.target_lang,
            )
        )

    try:
        while running:
            dt = clock.tick(30) / 1000
            now = time.monotonic()
            now_ms = int(now * 1000)
            typing = session.typing
            overlay = session.overlay != "none"
            if typing:
                pygame.key.start_text_input()
            else:
                pygame.key.stop_text_input()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.KEYDOWN:
                    action = from_pygame(event.key, event.mod, typing=typing, overlay=overlay)
                    if event.unicode == "?" and not typing and not (event.mod & pygame.KMOD_CTRL):
                        action = "help"
                    if action == "ptt" and event.repeat:
                        continue
                    if event.repeat and action not in ("backspace", "up", "down", "left", "right", None):
                        continue
                    if action:
                        if not apply(session.on_key_down(action, now_ms)):
                            running = False
                            break
                    elif typing and event.unicode and event.unicode.isprintable() and not (event.mod & pygame.KMOD_CTRL):
                        apply(session.on_key_down("char", now_ms, event.unicode))
                elif event.type == pygame.KEYUP:
                    action = from_pygame(event.key, event.mod, typing=typing, overlay=overlay)
                    if action == "ptt":
                        apply(session.on_key_up("ptt", now_ms))
                elif event.type == pygame.TEXTINPUT and any(ord(ch) > 127 for ch in event.text):
                    apply(session.on_key_down("char", now_ms, event.text))
            if not running:
                break

            ptt_owned = session.ptt_latched or session._ptt_down_at is not None
            if demo and session.phase == "listening":
                session.on_level(0.7, demo_bars(now))
            if demo and session.mode == "live" and session.overlay == "none":
                if session.phase in ("idle", "error") and now - live_mark > 4.2:
                    apply(session.on_vad(True, now_ms))
                    live_mark = now
                elif session.phase == "listening" and now - live_mark > 1.7:
                    apply(session.on_vad(False, now_ms))
                    live_mark = now
            elif not demo and session.mode == "live" and not ptt_owned and session.overlay == "none":
                chunk = mic.read() if mic.open else b""
                if chunk and session.phase == "listening":
                    levels = _levels(chunk)
                    session.on_level(max(levels) if levels else 0.0, levels)
                for event_vad in vad.feed(chunk):
                    if event_vad.kind == "start":
                        audio = bytearray()
                        apply(session.on_vad(True, now_ms))
                    elif event_vad.kind == "end":
                        audio = bytearray(event_vad.pcm)
                        apply(session.on_vad(False, now_ms))
            elif not demo and session.phase == "listening":
                chunk = mic.read()
                if chunk:
                    audio.extend(chunk)
                    levels = _levels(chunk)
                    session.on_level(max(levels) if levels else 0.0, levels)

            if (
                session.phase == "listening"
                and listen_mark
                and now - listen_mark > config.max_utterance_s
            ):
                apply(session.force_stop())

            if not demo and session.mode == "live" and not mic.open:
                if not mic.start():
                    session.note = mic.error or "No microphone. Press M for TYPE mode."

            if auto_snap and session.phase == "idle" and session.overlay == "none":
                auto_snap = False
                if not apply(session.on_key_down("confirm", now_ms)):
                    running = False
                    break

            result = pipeline.poll()
            if result is not None and result.kind == "image" and now - snap_at < 0.32:
                held_result = result
                result = None
            if held_result is not None and result is None and now - snap_at >= 0.32:
                result = held_result
                held_result = None
            if result is not None:
                _apply_result(result, now)

            if session.flash:
                session.flash = max(0.0, session.flash - dt * 1.35)

            if session.phase == "speaking" and speak_mark and not speaker.busy() and now - speak_mark > 0.35:
                session.on_speak_done()

            if not demo and now - net_mark > 5:
                session.wifi = net_status()
                session.mic = "ok" if mic.open or mic_present() else "no"
                net_mark = now

            renderer.particles.update(dt)
            rows = _rows(router)
            frame.fill((0, 0, 0))
            renderer.draw(frame, build_view(session, rows, fonts.describe(), now), scale)
            x = (screen.get_width() - frame.get_width()) // 2
            y = (screen.get_height() - frame.get_height()) // 2
            if x or y:
                screen.fill((0, 0, 0))
            screen.blit(frame, (x, y))
            pygame.display.flip()
    finally:
        save_settings()
        pipeline.close()
        speaker.stop()
        mic.stop()
        pygame.quit()
    return 0


def choose_display(platform: str, windowed: bool, fullscreen: bool, has_desktop: bool, scale: int) -> tuple[str, int]:
    """Pick a window or the device framebuffer, and the integer HUD scale."""
    if windowed and fullscreen:
        windowed = False
    if not windowed and not fullscreen:
        if platform == "darwin" or has_desktop:
            windowed = True
        else:
            fullscreen = True
    if windowed:
        if scale <= 0 and platform == "darwin":
            scale = 3
        return "window", max(1, scale or 1)
    return "fullscreen", max(1, scale)


def open_screen(pygame, args):
    has_desktop = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    mode, scale = choose_display(sys.platform, args.windowed, args.fullscreen, has_desktop, args.scale)
    if mode == "window":
        screen = pygame.display.set_mode((SCREEN_W * scale, SCREEN_H * scale))
        return screen, scale
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.mouse.set_visible(False)
    width, height = screen.get_size()
    fitted = max(1, min(4, width // SCREEN_W, height // SCREEN_H))
    if args.scale <= 0:
        scale = fitted
    return screen, max(1, scale)


def _levels(pcm: bytes) -> list[float]:
    from mochitalk.audio.wavutil import chunk_levels

    return chunk_levels(pcm)


def _rows(router: Router) -> list[tuple[str, str, str]]:
    return [(item.id, item.label, item.detail) for item in router.statuses()]


def result_source(session: Session, result) -> str:
    return result.source_lang or session.source_lang


def result_target(session: Session, result) -> str:
    return result.target_lang or session.target_lang


def demo_bars(now: float) -> list[float]:
    import math

    return [0.25 + 0.75 * abs(math.sin(now * 6.0 + index * 0.55)) for index in range(18)]
