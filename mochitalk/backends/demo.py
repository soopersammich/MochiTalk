"""Offline simulator. Cycles a phrasebook and plays a chime instead of speech."""

from __future__ import annotations

from mochitalk.audio.wavutil import chime_wav
from mochitalk.languages import LANGUAGES, language
from mochitalk.models import BackendStatus
from mochitalk.phrases import PHRASES, lookup


class DemoBackend:
    id = "demo"
    label = "Demo"
    short = "DEMO"

    def __init__(self) -> None:
        self._cursor = 1

    def status(self) -> BackendStatus:
        return BackendStatus(self.id, self.label, self.short, True, "Phrasebook, no mic or network")

    def transcribe(self, pcm: bytes, sample_rate: int, lang: str) -> str:
        del pcm, sample_rate
        code = language(lang).code
        entry = PHRASES[self._cursor % len(PHRASES)]
        self._cursor += 1
        return entry.get(code) or entry["en"]

    def translate(self, text: str, source: str, target: str) -> str:
        source_code = language(source).code
        target_code = language(target).code
        cleaned = text.strip()
        if not cleaned:
            raise RuntimeError("Nothing to translate")
        if source_code == target_code:
            return cleaned
        hit = lookup(cleaned, source_code, target_code)
        if hit:
            return hit
        return f"[{target_code}] {cleaned}"

    def synthesize(self, text: str, lang: str) -> bytes | None:
        del lang
        if not text.strip():
            return None
        return chime_wav(text)

    def language_count(self) -> int:
        return len(LANGUAGES)
