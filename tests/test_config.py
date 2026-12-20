"""Config load, save, and secret handling."""

from __future__ import annotations

import json
from pathlib import Path

from mochitalk.config import Config, load_config, save_config


def test_roundtrip_and_invalid_values(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    original = Config(
        backend="demo",
        source_lang="fr",
        target_lang="de",
        mode="live",
        theme="crimson_nave",
        companion="servo",
        history_limit=12,
    )
    save_config(original, path)
    loaded = load_config(path)
    assert loaded.backend == "demo"
    assert loaded.source_lang == "fr"
    assert loaded.target_lang == "de"
    assert loaded.mode == "live"
    assert loaded.theme == "crimson_nave"
    assert loaded.companion == "servo"
    assert loaded.history_limit == 12

    broken = Config(backend="nope", theme="nope", mode="nope", source_lang="zz", target_lang="en")
    broken.validate()
    assert broken.backend == "free"
    assert broken.theme == "obsidian_vigil"
    assert broken.mode == "ptt"
    assert broken.source_lang == "en"
    assert broken.target_lang == "ja"


def test_corrupt_file_falls_back(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text("{", encoding="utf-8")
    loaded = load_config(path)
    assert loaded.source_lang == "en"
    assert loaded.backend == "free"
    assert loaded.target_lang == "ja"


def test_env_overrides_runtime_but_is_not_written(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-from-env")
    monkeypatch.setenv("MOCHITALK_THEME", "incense_ash")
    monkeypatch.setenv("MOCHITALK_COMPANION", "servo")
    path = tmp_path / "config.json"
    loaded = load_config(path)
    assert loaded.openai_api_key == "sk-from-env"
    assert loaded.theme == "incense_ash"
    assert loaded.companion == "servo"
    loaded.source_lang = "es"
    save_config(loaded, path)
    raw = path.read_text(encoding="utf-8")
    assert "sk-from-env" not in raw
    saved = json.loads(raw)
    assert saved["source_lang"] == "es"
    assert saved["theme"] == "incense_ash"
    assert saved["companion"] == "servo"
    assert "openai_api_key" not in saved
    assert oct(path.stat().st_mode & 0o777) == "0o600"


def test_file_key_is_preserved_when_env_wins_at_runtime(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"openai_api_key": "sk-file", "theme": "obsidian_vigil"}), encoding="utf-8")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env")
    loaded = load_config(path)
    assert loaded.openai_api_key == "sk-env"
    loaded.theme = "crimson_nave"
    save_config(loaded, path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["openai_api_key"] == "sk-file"
    assert saved["theme"] == "crimson_nave"


def test_repr_hides_keys() -> None:
    cfg = Config(openai_api_key="sk-secret-123", groq_api_key="gsk-secret-456")
    text = repr(cfg)
    assert "sk-secret" not in text
    assert "gsk-secret" not in text
