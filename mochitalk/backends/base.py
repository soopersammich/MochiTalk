"""Backend interface. Implementations must be safe to import on a 512 MB device."""

from __future__ import annotations

from typing import Protocol

from mochitalk.models import BackendStatus


class Backend(Protocol):
    id: str
    label: str
    short: str

    def status(self) -> BackendStatus: ...

    def transcribe(self, pcm: bytes, sample_rate: int, language: str) -> str: ...

    def translate(self, text: str, source: str, target: str) -> str: ...

    def synthesize(self, text: str, language: str) -> bytes | None: ...
