"""Companion selection in config, keys, and the session menu."""

from __future__ import annotations

from pathlib import Path

from mochitalk.companions import DEFAULT_COMPANION, normalize_companion
from mochitalk.config import Config, apply_overrides, load_config, save_config
from mochitalk.inputmap import action_for
from mochitalk.state import Session
from mochitalk.themes import DEFAULT_THEME, normalize_theme
from mochitalk.viewbuild import build_view


def test_default_companion_and_theme() -> None:
    cfg = Config()
    cfg.validate()
    assert cfg.theme == DEFAULT_THEME
    assert cfg.companion == DEFAULT_COMPANION
    session = Session()
    assert session.theme == "obsidian_vigil"
    assert session.companion == "sister"


def test_normalize_unknown_companion() -> None:
    assert normalize_companion("nope") == "sister"
    assert normalize_companion("servo") == "servo"
    broken = Config(companion="nope", theme="sakura_night")
    broken.validate()
    assert broken.companion == "sister"
    assert broken.theme == "obsidian_vigil"
    assert normalize_theme("cyber_neon") == "crimson_nave"


def test_companion_menu_keeps_and_restores() -> None:
    session = Session()
    session.on_key_down("companion", 0)
    assert session.overlay == "companion"
    session.on_key_down("down", 0)
    assert session.companion == "servo"
    closed = session.on_key_down("companion", 0)
    assert closed.action == "changed"
    assert session.companion == "servo"
    assert session.overlay == "none"

    session.on_key_down("companion", 0)
    session.on_key_down("down", 0)
    session.on_key_down("back", 0)
    assert session.companion == "servo"
    assert session.overlay == "none"

    fresh = Session()
    fresh.on_key_down("companion", 0)
    fresh.on_key_down("down", 0)
    fresh.on_key_down("back", 0)
    assert fresh.companion == "sister"


def test_companion_hotkey_and_ctrl() -> None:
    assert action_for("p", typing=False, overlay=False, ctrl=False) == "companion"
    assert action_for("p", typing=True, overlay=False, ctrl=False) is None
    assert action_for("p", typing=True, overlay=False, ctrl=True) == "companion"


def test_config_roundtrip_and_cli_override(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    original = Config(companion="servo", theme="incense_ash")
    save_config(original, path)
    loaded = load_config(path)
    assert loaded.companion == "servo"
    assert loaded.theme == "incense_ash"
    apply_overrides(loaded, companion="sister")
    assert loaded.companion == "sister"


def test_view_carries_companion() -> None:
    session = Session(companion="servo")
    view = build_view(session, [], "test", 0.4)
    assert view.companion_id == "servo"
    assert view.companion_index == 1
