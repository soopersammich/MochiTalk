"""JSON config in ~/.config/mochitalk, with env and CLI overrides.

API keys are read from the environment or from a file the user wrote.
Saving theme and language changes never writes an environment key to disk.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from mochitalk.companions import DEFAULT_COMPANION, normalize_companion
from mochitalk.languages import normalize_code
from mochitalk.themes import DEFAULT_THEME, normalize_theme

BACKENDS = ("free", "openai", "groq", "offline", "demo")
MODES = ("ptt", "live", "type", "cam")
_SECRETS = ("openai_api_key", "groq_api_key")


def default_config_path() -> Path:
    override = os.environ.get("MOCHITALK_CONFIG", "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / ".config" / "mochitalk" / "config.json"


@dataclass
class Config:
    backend: str = "free"
    source_lang: str = "en"
    target_lang: str = "ja"
    mode: str = "ptt"
    theme: str = DEFAULT_THEME
    companion: str = DEFAULT_COMPANION
    openai_api_key: str = field(default="", repr=False)
    groq_api_key: str = field(default="", repr=False)
    openai_transcribe_model: str = "gpt-4o-mini-transcribe"
    openai_chat_model: str = "gpt-4o-mini"
    openai_tts_model: str = "tts-1"
    openai_tts_voice: str = "nova"
    groq_transcribe_model: str = "whisper-large-v3-turbo"
    groq_chat_model: str = "llama-3.1-8b-instant"
    groq_tts_model: str = "canopylabs/orpheus-v1-english"
    groq_tts_voice: str = "autumn"
    vosk_model_path: str = ""
    piper_bin: str = "piper"
    piper_model: str = ""
    history_limit: int = 30
    vad_threshold: float = 0.02
    vad_silence_ms: int = 700
    max_utterance_s: float = 12.0
    sample_rate: int = 16000
    ptt_hold_ms: int = 280

    def validate(self) -> None:
        if self.backend not in BACKENDS:
            self.backend = "free"
        if self.mode not in MODES:
            self.mode = "ptt"
        self.source_lang = normalize_code(self.source_lang, "en")
        self.target_lang = normalize_code(self.target_lang, "ja")
        if self.source_lang == self.target_lang:
            self.target_lang = "ja" if self.source_lang != "ja" else "en"
        self.theme = normalize_theme(self.theme)
        self.companion = normalize_companion(self.companion)
        self.history_limit = max(5, min(100, int(self.history_limit)))
        self.sample_rate = 16000 if int(self.sample_rate) < 8000 else int(self.sample_rate)
        self.ptt_hold_ms = max(120, min(800, int(self.ptt_hold_ms)))
        self.max_utterance_s = max(2.0, min(20.0, float(self.max_utterance_s)))
        self.vad_threshold = max(0.005, min(0.2, float(self.vad_threshold)))
        self.vad_silence_ms = max(200, min(2000, int(self.vad_silence_ms)))


def load_config(path: Path | None = None) -> Config:
    path = path or default_config_path()
    cfg = Config()
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = {}
        if isinstance(raw, dict):
            known = {item.name for item in fields(cfg)}
            for key, value in raw.items():
                if key in known and value is not None:
                    setattr(cfg, key, value)
    _apply_env(cfg)
    cfg.validate()
    return cfg


def _apply_env(cfg: Config) -> None:
    env_map = {
        "MOCHITALK_BACKEND": "backend",
        "MOCHITALK_SOURCE": "source_lang",
        "MOCHITALK_TARGET": "target_lang",
        "MOCHITALK_THEME": "theme",
        "MOCHITALK_COMPANION": "companion",
        "MOCHITALK_MODE": "mode",
        "OPENAI_API_KEY": "openai_api_key",
        "GROQ_API_KEY": "groq_api_key",
        "MOCHITALK_VOSK_MODEL": "vosk_model_path",
        "MOCHITALK_PIPER_MODEL": "piper_model",
        "MOCHITALK_OPENAI_TRANSCRIBE_MODEL": "openai_transcribe_model",
        "MOCHITALK_OPENAI_CHAT_MODEL": "openai_chat_model",
        "MOCHITALK_GROQ_CHAT_MODEL": "groq_chat_model",
    }
    for env_name, attr in env_map.items():
        value = os.environ.get(env_name, "").strip()
        if value:
            setattr(cfg, attr, value)


def apply_overrides(
    cfg: Config,
    *,
    backend: str | None = None,
    source: str | None = None,
    target: str | None = None,
    theme: str | None = None,
    companion: str | None = None,
    mode: str | None = None,
    demo: bool = False,
) -> Config:
    if demo:
        cfg.backend = "demo"
    if backend:
        cfg.backend = backend
    if source:
        cfg.source_lang = source
    if target:
        cfg.target_lang = target
    if theme:
        cfg.theme = theme
    if companion:
        cfg.companion = companion
    if mode:
        cfg.mode = mode
    cfg.validate()
    return cfg


def save_config(cfg: Config, path: Path | None = None) -> None:
    """Persist settings. Keys that exist only in the environment stay out of the file."""
    path = path or default_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    existing: dict = {}
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing = loaded
        except (OSError, json.JSONDecodeError):
            existing = {}
    data = asdict(cfg)
    for secret in _SECRETS:
        if secret in existing and existing[secret]:
            data[secret] = existing[secret]
        else:
            data.pop(secret, None)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def redact(text: str, *secrets: str) -> str:
    cleaned = text
    for secret in secrets:
        if secret and len(secret) > 4:
            cleaned = cleaned.replace(secret, "***")
    return cleaned
