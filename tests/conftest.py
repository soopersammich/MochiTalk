"""Headless SDL for UI tests, and a clean config environment."""

from __future__ import annotations

import os

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pytest


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "OPENAI_API_KEY",
        "GROQ_API_KEY",
        "MOCHITALK_CONFIG",
        "MOCHITALK_BACKEND",
        "MOCHITALK_SOURCE",
        "MOCHITALK_TARGET",
        "MOCHITALK_THEME",
        "MOCHITALK_COMPANION",
        "MOCHITALK_MODE",
        "MOCHITALK_VOSK_MODEL",
        "MOCHITALK_PIPER_MODEL",
    ):
        monkeypatch.delenv(name, raising=False)
