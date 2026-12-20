"""Camera mode: keys, capture backend, OCR routing, demo signs, and the HUD."""

from __future__ import annotations

from pathlib import Path

import pygame

from mochitalk.backends.demo import DemoBackend
from mochitalk.backends.router import Router
from mochitalk.camera.capture import CAPTURE_HEIGHT, CAPTURE_WIDTH, argv_for, select_capture
from mochitalk.camera.ocr import choose_route, parse_vision, resolve_tess_lang, tesseract_read, vision_payload
from mochitalk.camera.samples import SAMPLES, sample_at, sample_png
from mochitalk.camera.service import scan_sign
from mochitalk.config import Config
from mochitalk.inputmap import action_for
from mochitalk.pipeline import Job, Pipeline
from mochitalk.preview import render_view, scenes
from mochitalk.state import Session
from mochitalk.themes import theme
from mochitalk.ui.fonts import FontBook
from mochitalk.ui.layout import PANEL, SCREEN_H, SCREEN_W


def _empty_tools() -> dict[str, str]:
    return {name: "" for name in ("rpicam-still", "libcamera-still", "fswebcam", "ffmpeg", "imagesnap")}


def _scan(**overrides):
    values = dict(
        demo=True,
        image_path="",
        sample_index=0,
        source="ja",
        target="en",
        backend=DemoBackend(),
        openai_key="",
        groq_key="",
        backend_id="demo",
        platform="linux",
    )
    values.update(overrides)
    return scan_sign(**values)


def test_cam_cycle_shortcut_and_snap_keys() -> None:
    session = Session()
    assert action_for("k", typing=False, overlay=False, ctrl=False) == "camera"
    opened = session.on_key_down("camera", 0)
    assert opened.action == "changed"
    assert session.mode == "cam"

    for action in ("ptt", "confirm"):
        fresh = Session(mode="cam")
        intent = fresh.on_key_down(action, 0)
        assert intent.action == "capture"
        assert fresh.phase == "capturing"
        assert fresh.flash == 1.0
        assert fresh.on_key_up("ptt", 800).action == "none"
        assert fresh.on_key_down("ptt", 900).action == "none"

    blocked = Session(mode="cam")
    blocked.on_key_down("lang", 0)
    assert blocked.on_key_down("ptt", 0).action == "none"
    assert blocked.phase == "idle"


def test_snap_lands_in_history_and_escape_drops_a_stale_result() -> None:
    session = Session(mode="cam", source="ja", target="en")
    intent = session.on_key_down("ptt", 0)
    assert session.on_translated(
        "醤油ラーメン",
        "Shoyu ramen",
        b"wav",
        intent.generation,
        thumb=b"png-bytes",
        from_camera=True,
        source_lang="ja",
        target_lang="en",
    )
    assert session.phase == "speaking"
    assert session.history[-1].source_text == "醤油ラーメン"
    assert session.history[-1].translated_text == "Shoyu ramen"
    assert session.history[-1].source_lang == "ja"
    assert session.thumb == b"png-bytes"
    assert session.photo_lang == "ja"

    busy = Session(mode="cam")
    job = busy.on_key_down("confirm", 0)
    cancelled = busy.on_key_down("back", 20)
    assert cancelled.action == "cancel_listen"
    assert busy.phase == "idle"
    assert busy.on_translated("a", "b", b"x", job.generation, from_camera=True) is False
    assert busy.history == []


def test_camera_key_cancels_an_open_mic() -> None:
    session = Session()
    session.on_key_down("ptt", 0)
    intent = session.on_key_down("camera", 30)
    assert intent.action == "cancel_listen"
    assert session.mode == "cam"
    assert session.phase == "idle"

    scanning = Session(mode="cam")
    scanning.on_key_down("ptt", 0)
    switched = scanning.on_key_down("mode", 10)
    assert switched.action == "cancel_listen"
    assert scanning.mode == "ptt"
    assert scanning.phase == "idle"


def test_capture_backend_priority_and_messages() -> None:
    assert select_capture(platform="linux", demo=True, image_path="").kind == "demo"
    assert select_capture(platform="darwin", demo=True, image_path="menu.jpg").kind == "file"

    linux = _empty_tools()
    linux.update(
        {
            "rpicam-still": "/usr/bin/rpicam-still",
            "libcamera-still": "/usr/bin/libcamera-still",
            "fswebcam": "/usr/bin/fswebcam",
            "ffmpeg": "/usr/bin/ffmpeg",
        }
    )
    assert select_capture(platform="linux", demo=False, image_path="", tools=linux).kind == "rpicam"
    linux["rpicam-still"] = ""
    assert select_capture(platform="linux", demo=False, image_path="", tools=linux).kind == "libcamera"
    linux["libcamera-still"] = ""
    assert select_capture(platform="linux", demo=False, image_path="", tools=linux).kind == "fswebcam"
    linux["fswebcam"] = ""
    assert select_capture(platform="linux", demo=False, image_path="", tools=linux).kind == "ffmpeg_v4l2"
    linux["ffmpeg"] = ""
    missing = select_capture(platform="linux", demo=False, image_path="", tools=linux)
    assert missing.kind == "missing"
    assert "rpicam" in missing.message

    mac = _empty_tools()
    mac["ffmpeg"] = "/opt/homebrew/bin/ffmpeg"
    mac["imagesnap"] = "/opt/homebrew/bin/imagesnap"
    assert select_capture(platform="darwin", demo=False, image_path="", tools=mac).kind == "ffmpeg_avfoundation"
    mac["ffmpeg"] = ""
    assert select_capture(platform="darwin", demo=False, image_path="", tools=mac).kind == "imagesnap"
    mac["imagesnap"] = ""
    absent = select_capture(platform="darwin", demo=False, image_path="", tools=mac)
    assert absent.kind == "missing"
    assert "ffmpeg" in absent.message
    assert "imagesnap" in absent.message
    assert "Camera" in absent.message

    for kind in ("rpicam", "libcamera", "fswebcam", "ffmpeg_v4l2", "ffmpeg_avfoundation"):
        argv = argv_for(kind, "/tmp/snap.jpg")
        assert "/tmp/snap.jpg" in argv
        if kind != "imagesnap":
            assert str(CAPTURE_WIDTH) in " ".join(argv)
            assert str(CAPTURE_HEIGHT) in argv or f"{CAPTURE_WIDTH}x{CAPTURE_HEIGHT}" in argv
    assert "avfoundation" in argv_for("ffmpeg_avfoundation", "shot.jpg")
    assert "v4l2" in argv_for("ffmpeg_v4l2", "shot.jpg")


def test_route_and_tesseract_language_fallback() -> None:
    assert choose_route(demo=True, has_sample=True, openai_key="sk", groq_key="gsk", backend_id="free") == "demo"
    assert choose_route(demo=True, has_sample=False, openai_key="sk", groq_key="", backend_id="openai") == "tesseract"
    assert choose_route(demo=False, has_sample=False, openai_key="", groq_key="", backend_id="free") == "tesseract"
    assert choose_route(demo=False, has_sample=False, openai_key="sk", groq_key="gsk", backend_id="free") == "vision-openai"
    assert choose_route(demo=False, has_sample=False, openai_key="sk", groq_key="gsk", backend_id="groq") == "vision-groq"
    assert choose_route(demo=False, has_sample=False, openai_key="", groq_key="gsk", backend_id="free") == "vision-groq"

    assert resolve_tess_lang("ja", {"eng", "jpn", "osd"}) == ("jpn", "")
    code, note = resolve_tess_lang("ja", {"eng", "osd"})
    assert code == "eng"
    assert "jpn" in note
    assert "tesseract-ocr-jpn" in note
    auto, auto_note = resolve_tess_lang("ko", {"fra"})
    assert auto == ""
    assert "kor" in auto_note
    assert resolve_tess_lang("zh", set()) == ("chi_sim", "")


def test_vision_payload_and_parser() -> None:
    payload = vision_payload(b"\xff\xd8\xff" + b"jpeg", "ja", "en", "gpt-4o-mini")
    content = payload["messages"][0]["content"]
    assert payload["model"] == "gpt-4o-mini"
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    source, translated = parse_vision("SOURCE:\n醤油ラーメン\nTRANSLATION:\nShoyu ramen\n")
    assert source == "醤油ラーメン"
    assert translated == "Shoyu ramen"
    source, translated = parse_vision('{"source": "東京", "translation": "Tokyo"}')
    assert source == "東京"
    assert translated == "Tokyo"


def test_demo_samples_cycle_without_network(monkeypatch) -> None:
    def boom(*_args, **_kwargs):
        raise AssertionError("vision should not run in demo")

    monkeypatch.setattr("mochitalk.camera.service.vision_read", boom)
    monkeypatch.setattr("mochitalk.camera.service.tesseract_read", boom)
    ids = [sample_at(index).id for index in range(len(SAMPLES) + 1)]
    assert ids == ["ramen", "station", "cafe", "korean", "ramen"]

    ramen = _scan(sample_index=0, openai_key="sk-secret")
    assert ramen.route == "demo"
    assert ramen.source_lang == "ja"
    assert "醤油" in ramen.source_text
    assert ramen.translated_text.startswith("Shoyu ramen")
    assert ramen.thumb[:8] == b"\x89PNG\r\n\x1a\n"

    cafe = _scan(sample_index=2, target="ja")
    assert cafe.source_lang == "es"
    assert "カフェオレ" in cafe.translated_text
    assert sample_png(sample_at(0)) != sample_png(sample_at(1))


def test_tesseract_and_vision_are_routed(monkeypatch) -> None:
    monkeypatch.setattr(
        "mochitalk.camera.service.tesseract_read",
        lambda _image, source: ("Café con leche", "eng fallback" if source == "es" else ""),
    )
    monkeypatch.setattr(
        "mochitalk.camera.service.vision_read",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("vision")),
    )
    png = sample_png(sample_at(2))
    import tempfile

    seen: dict[str, str] = {}

    def fake_vision(image, *, source, target, api, key, model):
        del image, source, target, key
        seen["api"] = api
        seen["model"] = model
        return "東京", "Tokyo"

    with tempfile.TemporaryDirectory() as tmp:
        photo = Path(tmp) / "board.png"
        photo.write_bytes(png)
        read = _scan(
            demo=False,
            image_path=str(photo),
            source="es",
            target="en",
            backend_id="free",
            backend=DemoBackend(),
        )
        assert read.route == "tesseract"
        assert read.source_text == "Café con leche"
        assert "Café con leche" in read.translated_text
        assert read.note == "eng fallback"

        monkeypatch.setattr("mochitalk.camera.service.vision_read", fake_vision)
        vision = _scan(
            demo=False,
            image_path=str(photo),
            openai_key="sk-test",
            backend_id="free",
            source="ja",
            target="en",
        )
        assert vision.route == "vision-openai"
        assert seen["api"] == "openai"
        assert vision.translated_text == "Tokyo"
        assert "sk-test" not in vision.note

        groq = _scan(
            demo=False,
            image_path=str(photo),
            groq_key="gsk-test",
            backend_id="groq",
            source="ja",
            target="en",
        )
        assert groq.route == "vision-groq"
        assert seen["api"] == "groq"


def test_missing_image_and_tesseract_hint(monkeypatch) -> None:
    monkeypatch.setattr("mochitalk.camera.ocr.tesseract_installed", lambda: False)
    try:
        tesseract_read(b"\x89PNG\r\n\x1a\n", "ja")
    except RuntimeError as exc:
        assert "tesseract-ocr" in str(exc)
    else:
        raise AssertionError("expected tesseract hint")

    try:
        _scan(demo=False, image_path="/no/such/sign.jpg", backend_id="free")
    except RuntimeError as exc:
        assert "Image not found" in str(exc)
    else:
        raise AssertionError("expected missing file")


def test_pipeline_speaks_a_demo_sign() -> None:
    router = Router(Config(backend="demo"))
    pipeline = Pipeline(router)
    try:
        result = pipeline._image(Job("image", 1, "ja", "en", demo=True, sample_index=1), router.current())
    finally:
        pipeline.close()
    assert result.ok
    assert result.source_lang == "ja"
    assert "Tokyo" in result.translated_text
    assert result.thumb
    assert result.audio


def test_camera_hud_for_each_theme() -> None:
    fonts = FontBook()
    named = {name: view for name, view in scenes()}
    idle = render_view(named["mochitalk-obsidian-idle-en-ja.png"], fonts=fonts)
    finder = render_view(named["mochitalk-cam-viewfinder.png"], fonts=fonts)
    ramen = render_view(named["mochitalk-cam-ramen.png"], fonts=fonts)
    station = render_view(named["mochitalk-cam-station.png"], fonts=fonts)
    assert finder.get_size() == (SCREEN_W, SCREEN_H)
    assert ramen.get_size() == (SCREEN_W, SCREEN_H)
    assert _diff(idle, finder, PANEL) > 20
    assert _diff(finder, ramen, PANEL) > 20
    assert _diff(ramen, station, PANEL) > 10
    flashed = render_view(
        pygame_view_flash(named["mochitalk-cam-viewfinder.png"]),
        fonts=fonts,
    )
    assert _diff(finder, flashed, PANEL) > 10
    cyber = render_view(named["mochitalk-cam-ramen.png"], fonts=fonts)
    shrine = render_view(named["mochitalk-cam-station.png"], fonts=fonts)
    sakura = render_view(named["mochitalk-cam-viewfinder.png"], fonts=fonts)
    assert sakura.get_at((4, 4))[:3] == theme("obsidian_vigil").bar
    assert cyber.get_at((4, 4))[:3] == theme("crimson_nave").bar
    assert shrine.get_at((4, 4))[:3] == theme("incense_ash").bar


def test_docs_mention_camera_install() -> None:
    root = Path(__file__).resolve().parents[1]
    installer = (root / "install_cardputer_zero.sh").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "tesseract-ocr" in installer
    assert "rpicam" in installer
    assert "tesseract-ocr-jpn" in installer
    assert "CAM" in readme
    assert "--image" in readme
    assert "rpicam-still" in readme


def pygame_view_flash(view):
    from dataclasses import replace

    return replace(view, phase="capturing", flash=1.0)


def _diff(left: pygame.Surface, right: pygame.Surface, rect: tuple[int, int, int, int]) -> int:
    x, y, w, h = rect
    changes = 0
    for yy in range(y, y + h, 3):
        for xx in range(x, x + w, 3):
            if left.get_at((xx, yy)) != right.get_at((xx, yy)):
                changes += 1
    return changes
