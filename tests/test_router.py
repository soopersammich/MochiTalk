"""Backend router, demo phrasebook, and the stdlib HTTP body builder."""

from __future__ import annotations

import time

import pytest

from mochitalk.audio.wavutil import chime_wav, wav_duration
from mochitalk.backends.demo import DemoBackend
from mochitalk.backends.httpapi import encode_multipart
from mochitalk.backends.router import Router
from mochitalk.config import Config
from mochitalk.languages import LANGUAGES
from mochitalk.phrases import welcome
from mochitalk.pipeline import Job, Pipeline
from mochitalk.util import clean_translation, short_error, utf8_chunks


def test_demo_phrasebook_is_bidirectional() -> None:
    demo = DemoBackend()
    source, translated = welcome("en", "ja")
    assert demo.translate(source, "en", "ja") == translated
    assert demo.translate(translated, "ja", "en") == source
    assert demo.translate("Hello", "en", "es") == "Hola"
    assert demo.translate("xyzzy", "en", "fr") == "[fr] xyzzy"
    assert demo.translate("Same", "de", "de") == "Same"
    with pytest.raises(RuntimeError):
        demo.translate("   ", "en", "ja")
    assert len(LANGUAGES) >= 15


def test_router_selects_backends_without_network() -> None:
    config = Config(backend="demo")
    router = Router(config)
    assert router.current().id == "demo"
    assert "駅" in router.translate("Good morning! Where is the station?", "en", "ja")
    config.backend = "free"
    free = router.current()
    assert free.id == "free"
    assert free.status().ready is True
    assert router.get("openai").status().ready is False
    assert router.get("groq").status().ready is False
    offline = router.get("offline").status()
    assert offline.ready is False
    assert "Vosk" in offline.detail
    config.openai_api_key = "sk-test-value"
    config.groq_api_key = "gsk-test-value"
    assert router.get("openai").status().ready is True
    assert router.get("groq").status().ready is True
    assert "sk-test-value" not in router.get("openai").status().detail
    with pytest.raises(ValueError):
        router.get("nope")


def test_multipart_clean_and_chime() -> None:
    body, content_type = encode_multipart(
        {"model": "whisper-large-v3-turbo"},
        file_field="file",
        filename="speech.wav",
        content=b"RIFF-demo",
        mime="audio/wav",
    )
    assert b"whisper-large-v3-turbo" in body
    assert b"RIFF-demo" in body
    assert content_type.startswith("multipart/form-data")
    assert clean_translation("「こんにちは」") == "こんにちは"
    assert clean_translation('Translation: "Hello"') == "Hello"
    chunks = utf8_chunks("あ" * 200, 40)
    assert len(chunks) > 1
    assert all(len(chunk.encode("utf-8")) <= 40 for chunk in chunks)
    tone = chime_wav("hello")
    assert tone[:4] == b"RIFF"
    assert wav_duration(tone) > 0.2
    assert "sk-secret" not in short_error(RuntimeError("bad sk-secret key"), "sk-secret")


def test_pipeline_demo_translation() -> None:
    router = Router(Config(backend="demo"))
    pipeline = Pipeline(router)
    try:
        pipeline.submit(Job("text", 7, "en", "ja", text="Thank you"))
        result = None
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            result = pipeline.poll()
            if result is not None:
                break
            time.sleep(0.01)
        assert result is not None
        assert result.ok
        assert result.generation == 7
        assert result.translated_text == "ありがとう"
        assert result.audio is not None and result.audio[:4] == b"RIFF"
    finally:
        pipeline.close()
