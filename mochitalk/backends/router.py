"""Pick a backend from config. Heavy backends are constructed only when selected."""

from __future__ import annotations

from mochitalk.backends.base import Backend
from mochitalk.backends.cloud import GroqBackend, OpenAIBackend
from mochitalk.backends.demo import DemoBackend
from mochitalk.backends.free import FreeBackend
from mochitalk.backends.offline import OfflineBackend
from mochitalk.config import Config
from mochitalk.models import BackendStatus

_ORDER = ("demo", "free", "openai", "groq", "offline")


class Router:
    def __init__(self, config: Config) -> None:
        self.config = config
        self._cache: dict[str, Backend] = {}

    def current(self) -> Backend:
        return self.get(self.config.backend)

    def get(self, backend_id: str) -> Backend:
        if backend_id not in _ORDER:
            raise ValueError(f"Unknown backend: {backend_id}")
        cached = self._cache.get(backend_id)
        if cached is not None:
            return cached
        backend = self._build(backend_id)
        self._cache[backend_id] = backend
        return backend

    def statuses(self) -> list[BackendStatus]:
        rows = []
        for backend_id in _ORDER:
            rows.append(self.get(backend_id).status())
        return rows

    def translate(self, text: str, source: str, target: str) -> str:
        return self.current().translate(text, source, target)

    def _build(self, backend_id: str) -> Backend:
        if backend_id == "demo":
            return DemoBackend()
        if backend_id == "free":
            return FreeBackend()
        if backend_id == "openai":
            return OpenAIBackend(self.config)
        if backend_id == "groq":
            return GroqBackend(self.config)
        if backend_id == "offline":
            return OfflineBackend(self.config)
        raise ValueError(backend_id)
