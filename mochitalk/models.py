"""Shared data objects. No pygame, no network."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Turn:
    source_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    audio: bytes | None = None


@dataclass
class Intent:
    """A side effect the app loop should perform. The session itself stays pure."""

    action: str = "none"
    text: str = ""
    generation: int = 0
    history_index: int = -1


@dataclass
class BackendStatus:
    id: str
    label: str
    short: str
    ready: bool
    detail: str


@dataclass
class View:
    """Everything the renderer needs for one frame. Logical pixels are 320x170."""

    theme_id: str = "obsidian_vigil"
    companion_id: str = "sister"
    phase: str = "idle"
    mode: str = "ptt"
    backend_short: str = "FREE"
    source_lang: str = "en"
    target_lang: str = "ja"
    source_text: str = ""
    translated_text: str = ""
    draft: str = ""
    error: str = ""
    note: str = ""
    overlay: str = "none"
    wifi: str = "up"
    mic: str = "ok"
    waveform: list[float] = field(default_factory=list)
    now: float = 0.4
    blink: bool = False
    lang_side: str = "source"
    lang_index: int = 0
    theme_index: int = 0
    companion_index: int = 0
    settings_index: int = 0
    settings_rows: list[tuple[str, str, str]] = field(default_factory=list)
    history_rows: list[tuple[str, str, str]] = field(default_factory=list)
    history_index: int = 0
    hint: str = ""
    font_name: str = ""
    ptt_latched: bool = False
    show_cursor: bool = False
    flash: float = 0.0
    thumb: bytes = b""
    photo_lang: str = ""
