"""One background worker for transcribe, translate, and synthesize.

The queue holds a single pending job so a chatty live session cannot pile
audio buffers into RAM. Results carry a generation id; the session ignores
anything the user already cancelled.
"""

from __future__ import annotations

import queue
import threading
from dataclasses import dataclass

from mochitalk.audio.espeak import espeak_wav
from mochitalk.audio.say import say_wav
from mochitalk.backends.router import Router
from mochitalk.util import short_error


@dataclass
class Job:
    kind: str  # audio, text, replay
    generation: int
    source: str
    target: str
    text: str = ""
    pcm: bytes = b""
    sample_rate: int = 16000
    speak_lang: str = ""
    demo: bool = False
    image_path: str = ""
    sample_index: int = 0


@dataclass
class Result:
    kind: str
    generation: int
    ok: bool
    source_text: str = ""
    translated_text: str = ""
    audio: bytes | None = None
    error: str = ""
    note: str = ""
    thumb: bytes = b""
    source_lang: str = ""
    target_lang: str = ""


class Pipeline:
    def __init__(self, router: Router) -> None:
        self.router = router
        self._inbox: queue.Queue[Job | None] = queue.Queue(maxsize=1)
        self._outbox: queue.Queue[Result] = queue.Queue()
        self._thread = threading.Thread(target=self._loop, name="mochitalk-pipeline", daemon=True)
        self._thread.start()

    def submit(self, job: Job) -> None:
        while True:
            try:
                self._inbox.get_nowait()
            except queue.Empty:
                break
        try:
            self._inbox.put_nowait(job)
        except queue.Full:
            pass

    def poll(self) -> Result | None:
        try:
            return self._outbox.get_nowait()
        except queue.Empty:
            return None

    def close(self) -> None:
        try:
            self._inbox.put_nowait(None)
        except queue.Full:
            pass

    def _loop(self) -> None:
        while True:
            job = self._inbox.get()
            if job is None:
                return
            self._outbox.put(self._run(job))

    def _run(self, job: Job) -> Result:
        secrets = (self.router.config.openai_api_key, self.router.config.groq_api_key)
        try:
            backend = self.router.current()
            note = ""
            if job.kind == "image":
                return self._image(job, backend)
            if job.kind == "replay":
                audio, note = self._speak(backend, job.text, job.speak_lang or job.target)
                return Result(
                    "replay",
                    job.generation,
                    True,
                    translated_text=job.text,
                    audio=audio,
                    note=note,
                )
            if job.kind == "audio":
                source_text = backend.transcribe(job.pcm, job.sample_rate, job.source).strip()
                if not source_text:
                    raise RuntimeError("No speech heard")
            else:
                source_text = job.text.strip()
                if not source_text:
                    raise RuntimeError("Nothing to translate")
            translated = backend.translate(source_text, job.source, job.target).strip()
            if not translated:
                raise RuntimeError("Empty translation")
            audio, note = self._speak(backend, translated, job.target)
            return Result(
                job.kind,
                job.generation,
                True,
                source_text=source_text,
                translated_text=translated,
                audio=audio,
                note=note,
            )
        except Exception as exc:  # noqa: BLE001 - surface a short line on the panel
            return Result(job.kind, job.generation, False, error=short_error(exc, *secrets))

    def _image(self, job: Job, backend) -> Result:
        from mochitalk.camera.service import scan_sign

        scanned = scan_sign(
            demo=job.demo,
            image_path=job.image_path,
            sample_index=job.sample_index,
            source=job.source,
            target=job.target,
            backend=backend,
            openai_key=self.router.config.openai_api_key,
            groq_key=self.router.config.groq_api_key,
            backend_id=self.router.config.backend,
        )
        audio, speak_note = self._speak(backend, scanned.translated_text, scanned.target_lang or job.target)
        note = " ".join(part for part in (scanned.note, speak_note) if part).strip()
        return Result(
            "image",
            job.generation,
            True,
            source_text=scanned.source_text,
            translated_text=scanned.translated_text,
            audio=audio,
            note=note,
            thumb=scanned.thumb,
            source_lang=scanned.source_lang,
            target_lang=scanned.target_lang,
        )

    def _speak(self, backend, text: str, lang: str) -> tuple[bytes | None, str]:
        try:
            audio = backend.synthesize(text, lang)
        except Exception:
            audio = None
        if audio:
            return audio, ""
        fallback = espeak_wav(text, lang) or say_wav(text, lang)
        if fallback:
            return fallback, ""
        return None, "Text only, no voice on this device"
