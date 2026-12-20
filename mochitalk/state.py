"""Keyboard-driven session state. Side effects leave as Intent values."""

from __future__ import annotations

from mochitalk.companions import COMPANIONS, DEFAULT_COMPANION, companion_index, normalize_companion
from mochitalk.languages import LANGUAGES, language_index, normalize_code
from mochitalk.models import Intent, Turn
from mochitalk.themes import DEFAULT_THEME, THEMES, normalize_theme, theme_index

_MODES = ("ptt", "live", "type", "cam")
_BACKENDS = ("demo", "free", "openai", "groq", "offline")


class Session:
    def __init__(
        self,
        *,
        mode: str = "ptt",
        source: str = "en",
        target: str = "ja",
        theme: str = DEFAULT_THEME,
        companion: str = DEFAULT_COMPANION,
        backend: str = "free",
        hold_ms: int = 280,
        history_limit: int = 30,
    ) -> None:
        self.mode = mode if mode in _MODES else "ptt"
        self.source_lang = normalize_code(source, "en")
        self.target_lang = normalize_code(target, "ja")
        if self.source_lang == self.target_lang:
            self.target_lang = "ja" if self.source_lang != "ja" else "en"
        self.theme = normalize_theme(theme)
        self.companion = normalize_companion(companion)
        self.backend = backend if backend in _BACKENDS else "free"
        self.hold_ms = hold_ms
        self.history_limit = max(1, history_limit)

        self.phase = "idle"
        self.overlay = "none"
        self.draft = ""
        self.source_text = ""
        self.translated_text = ""
        self.error = ""
        self.note = ""
        self.history: list[Turn] = []
        self.generation = 0
        self.waveform: list[float] = [0.0] * 18
        self.level = 0.0
        self.wifi = "down"
        self.mic = "no"
        self.lang_side = "source"
        self.lang_index = language_index(self.source_lang)
        self.theme_index = theme_index(self.theme)
        self.companion_index = companion_index(self.companion)
        self.settings_index = _BACKENDS.index(self.backend)
        self.history_index = 0
        self._ptt_down_at: int | None = None
        self._ptt_latched = False
        self._snapshot: tuple[str, str, str, str, str] | None = None
        self._accepted = -1
        self.flash = 0.0
        self.thumb = b""
        self.photo_lang = ""

    @property
    def ptt_latched(self) -> bool:
        return self._ptt_latched

    @property
    def typing(self) -> bool:
        return self.mode == "type" and self.overlay == "none" and self.phase != "translating"

    def on_key_down(self, action: str, now_ms: int, text: str = "") -> Intent:
        if action == "quit":
            return Intent("quit")
        if action == "camera":
            return self._enter_camera()
        if action == "ptt":
            if self.mode == "cam":
                return self._snap()
            return self._ptt_down(now_ms)
        if action == "back":
            return self._back()
        if action == "help":
            self._toggle("help")
            return Intent()
        if action in ("lang", "theme", "companion", "backend", "history"):
            return self._toggle_menu(action)
        if action == "confirm":
            return self._confirm()
        if action == "char":
            return self._type_char(text)
        if action == "backspace":
            if self.typing and self.draft:
                self.draft = self.draft[:-1]
            return Intent()
        if action in ("up", "down", "left", "right"):
            self._move(action)
            return Intent("navigate")
        if self.overlay != "none":
            return Intent()
        if action == "swap":
            self.source_lang, self.target_lang = self.target_lang, self.source_lang
            return Intent("changed")
        if action == "mode":
            return self._cycle_mode()
        if action == "replay":
            return self._replay_last()
        return Intent()

    def on_key_up(self, action: str, now_ms: int) -> Intent:
        if action != "ptt" or self.phase != "listening" or self._ptt_down_at is None:
            return Intent()
        held = now_ms - self._ptt_down_at
        self._ptt_down_at = None
        if held >= self.hold_ms:
            self._ptt_latched = False
            return self._finish_listen()
        self._ptt_latched = True
        return Intent()

    def on_vad(self, active: bool, now_ms: int) -> Intent:
        del now_ms
        if self.mode != "live" or self.overlay != "none":
            return Intent()
        if active and self.phase in ("idle", "error", "speaking"):
            self.phase = "listening"
            self.error = ""
            self.note = ""
            self._ptt_latched = False
            self._ptt_down_at = None
            return Intent("start_listen")
        if not active and self.phase == "listening" and not self._ptt_latched and self._ptt_down_at is None:
            return self._finish_listen()
        return Intent()

    def force_stop(self) -> Intent:
        if self.phase != "listening":
            return Intent()
        self._ptt_latched = False
        self._ptt_down_at = None
        return self._finish_listen()

    def on_level(self, level: float, bins: list[float]) -> None:
        self.level = max(0.0, min(1.0, level))
        if bins:
            self.waveform = [max(0.0, min(1.0, value)) for value in bins[:18]]
            while len(self.waveform) < 18:
                self.waveform.append(0.0)

    def on_translated(
        self,
        source_text: str,
        translated_text: str,
        audio: bytes | None,
        generation: int,
        note: str = "",
        source_lang: str | None = None,
        target_lang: str | None = None,
        thumb: bytes | None = None,
        from_camera: bool = False,
    ) -> bool:
        if not self._accept(generation):
            return False
        for old in self.history:
            old.audio = None
        turn = Turn(
            source_text=source_text,
            translated_text=translated_text,
            source_lang=source_lang or self.source_lang,
            target_lang=target_lang or self.target_lang,
            audio=audio,
        )
        self.history.append(turn)
        while len(self.history) > self.history_limit:
            self.history.pop(0)
        self.history_index = len(self.history) - 1
        self.source_text = source_text
        self.translated_text = translated_text
        self.error = ""
        self.note = note
        self.phase = "speaking" if audio else "idle"
        if from_camera:
            self.thumb = thumb or b""
            self.photo_lang = source_lang or self.source_lang
        else:
            self.thumb = b""
            self.photo_lang = ""
        return True

    def on_replay_ready(self, audio: bytes | None, generation: int, note: str = "") -> bool:
        """Finish a replay without adding another history row."""
        if not self._accept(generation):
            return False
        self.error = ""
        self.note = note
        self.phase = "speaking" if audio else "idle"
        if audio and self.history:
            index = max(0, min(self.history_index, len(self.history) - 1))
            self.history[index].audio = audio
        return True

    def on_error(self, message: str, generation: int | None = None) -> bool:
        if generation is not None and not self._accept(generation):
            return False
        self.phase = "error"
        self.error = message
        self._ptt_latched = False
        self._ptt_down_at = None
        return True

    def on_speak_done(self) -> None:
        if self.phase == "speaking":
            self.phase = "idle"

    def _ptt_down(self, now_ms: int) -> Intent:
        if self.overlay != "none" or self.phase == "translating":
            return Intent()
        if self.phase == "listening" and self._ptt_latched:
            self._ptt_latched = False
            self._ptt_down_at = None
            return self._finish_listen()
        if self.phase == "listening":
            return Intent()
        self.phase = "listening"
        self.error = ""
        self.note = ""
        self._ptt_down_at = now_ms
        self._ptt_latched = False
        return Intent("start_listen")

    def _finish_listen(self) -> Intent:
        self.phase = "translating"
        gen = self._begin_job()
        return Intent("stop_listen", generation=gen)

    def _back(self) -> Intent:
        if self.overlay != "none":
            self._restore()
            self.overlay = "none"
            return Intent()
        if self.phase in ("listening", "capturing"):
            self.phase = "idle"
            self._ptt_latched = False
            self._ptt_down_at = None
            gen = self._begin_job()
            return Intent("cancel_listen", generation=gen)
        if self.phase == "translating":
            self.phase = "idle"
            gen = self._begin_job()
            return Intent("cancel_listen", generation=gen)
        if self.draft:
            self.draft = ""
            return Intent()
        if self.phase == "error":
            self.phase = "idle"
            return Intent()
        return Intent("home")

    def _confirm(self) -> Intent:
        if self.overlay == "history":
            if not self.history:
                self.overlay = "none"
                return Intent()
            index = max(0, min(self.history_index, len(self.history) - 1))
            self.overlay = "none"
            self._snapshot = None
            gen = self._begin_job()
            self.phase = "speaking"
            return Intent("replay_history", generation=gen, history_index=index)
        if self.overlay != "none":
            self.overlay = "none"
            self._snapshot = None
            return Intent("changed")
        if self.mode == "cam":
            return self._snap()
        if self.mode == "type":
            text = self.draft.strip()
            if not text or self.phase == "translating":
                return Intent()
            self.source_text = text
            self.draft = ""
            self.phase = "translating"
            self.error = ""
            self.note = ""
            gen = self._begin_job()
            return Intent("translate", text=text, generation=gen)
        return Intent()

    def _type_char(self, text: str) -> Intent:
        if not self.typing or not text:
            return Intent()
        room = 96 - len(self.draft)
        if room <= 0:
            return Intent()
        self.draft += text[:room]
        if self.phase == "error":
            self.phase = "idle"
        return Intent()

    def _snap(self) -> Intent:
        if self.overlay != "none" or self.phase in ("translating", "capturing"):
            return Intent()
        self.phase = "capturing"
        self.error = ""
        self.note = ""
        self.flash = 1.0
        self._ptt_latched = False
        self._ptt_down_at = None
        gen = self._begin_job()
        return Intent("capture", generation=gen)

    def _enter_camera(self) -> Intent:
        if self.mode == "cam":
            return Intent("changed", text="cam")
        self.mode = "cam"
        return self._after_mode_change()

    def _cycle_mode(self) -> Intent:
        index = _MODES.index(self.mode) if self.mode in _MODES else 0
        self.mode = _MODES[(index + 1) % len(_MODES)]
        return self._after_mode_change()

    def _after_mode_change(self) -> Intent:
        if self.phase in ("listening", "capturing"):
            self.phase = "idle"
            self._ptt_latched = False
            self._ptt_down_at = None
            gen = self._begin_job()
            return Intent("cancel_listen", generation=gen, text=self.mode)
        return Intent("changed", text=self.mode)

    def _replay_last(self) -> Intent:
        if not self.history or self.phase == "translating":
            return Intent()
        self.history_index = len(self.history) - 1
        gen = self._begin_job()
        self.phase = "speaking"
        return Intent("replay", generation=gen, history_index=self.history_index)

    def _toggle_menu(self, action: str) -> Intent:
        name = {
            "lang": "language",
            "theme": "theme",
            "companion": "companion",
            "backend": "settings",
            "history": "history",
        }[action]
        if action == "history":
            self.history_index = max(0, len(self.history) - 1)
        if self.overlay == name:
            self.overlay = "none"
            self._snapshot = None
            return Intent("changed")
        self._open(name)
        return Intent()

    def _toggle(self, name: str) -> None:
        if self.overlay == name:
            self.overlay = "none"
            self._snapshot = None
            return
        self._open(name)

    def _open(self, name: str) -> None:
        if self._snapshot is None:
            self._snapshot = (self.source_lang, self.target_lang, self.theme, self.backend, self.companion)
        self.overlay = name
        if name == "language":
            self.lang_side = "source"
            self.lang_index = language_index(self.source_lang)
        elif name == "theme":
            self.theme_index = theme_index(self.theme)
        elif name == "companion":
            self.companion_index = companion_index(self.companion)
        elif name == "settings":
            self.settings_index = _BACKENDS.index(self.backend) if self.backend in _BACKENDS else 0

    def _restore(self) -> None:
        if not self._snapshot:
            return
        self.source_lang, self.target_lang, self.theme, self.backend, self.companion = self._snapshot
        self.theme_index = theme_index(self.theme)
        self.companion_index = companion_index(self.companion)
        self.settings_index = _BACKENDS.index(self.backend) if self.backend in _BACKENDS else 0
        self._snapshot = None

    def _move(self, action: str) -> None:
        if self.overlay == "language":
            count = len(LANGUAGES)
            if action == "up":
                self.lang_index = (self.lang_index - 1) % count
            elif action == "down":
                self.lang_index = (self.lang_index + 1) % count
            elif action == "left":
                self.lang_side = "source"
                self.lang_index = language_index(self.source_lang)
            elif action == "right":
                self.lang_side = "target"
                self.lang_index = language_index(self.target_lang)
            else:
                return
            if action in ("up", "down"):
                self._assign_language(LANGUAGES[self.lang_index].code)
            return
        if self.overlay == "theme":
            count = len(THEMES)
            if action in ("up", "left"):
                self.theme_index = (self.theme_index - 1) % count
            elif action in ("down", "right"):
                self.theme_index = (self.theme_index + 1) % count
            self.theme = THEMES[self.theme_index].id
            return
        if self.overlay == "companion":
            count = len(COMPANIONS)
            if action in ("up", "left"):
                self.companion_index = (self.companion_index - 1) % count
            elif action in ("down", "right"):
                self.companion_index = (self.companion_index + 1) % count
            self.companion = COMPANIONS[self.companion_index].id
            return
        if self.overlay == "settings":
            count = len(_BACKENDS)
            if action == "up":
                self.settings_index = (self.settings_index - 1) % count
            elif action == "down":
                self.settings_index = (self.settings_index + 1) % count
            self.backend = _BACKENDS[self.settings_index]
            return
        if self.overlay == "history" and self.history:
            if action == "up":
                self.history_index = max(0, self.history_index - 1)
            elif action == "down":
                self.history_index = min(len(self.history) - 1, self.history_index + 1)

    def _assign_language(self, code: str) -> None:
        # Picking the language already on the other side swaps the pair.
        if self.lang_side == "source":
            if code == self.target_lang:
                self.target_lang = self.source_lang
            self.source_lang = code
        else:
            if code == self.source_lang:
                self.source_lang = self.target_lang
            self.target_lang = code

    def _begin_job(self) -> int:
        self.generation += 1
        return self.generation

    def _accept(self, generation: int) -> bool:
        if generation != self.generation or generation == self._accepted:
            return False
        self._accepted = generation
        return True
