"""OpenAI and Groq over urllib. No official SDK, so RAM stays flat.

Groq speech synthesis currently covers English and Arabic. Other languages
fall back to espeak-ng inside the pipeline when synthesize returns None.
"""

from __future__ import annotations

from mochitalk.audio.wavutil import pcm_to_wav
from mochitalk.backends.httpapi import ApiError, encode_multipart, request_bytes, request_json
from mochitalk.config import Config
from mochitalk.languages import language
from mochitalk.models import BackendStatus
from mochitalk.util import clean_translation

_OPENAI = "https://api.openai.com/v1"
_GROQ = "https://api.groq.com/openai/v1"

_SYSTEM = (
    "You translate speech in real time for a tiny handheld screen. "
    "Translate the user message from {source} to {target}. "
    "Reply with only the translation. No quotes, labels, or notes. "
    "Keep the tone natural and short enough to say aloud."
)


def _chat(url: str, key: str, model: str, source: str, target: str, text: str) -> str:
    source_name = language(source).name
    target_name = language(target).name
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": _SYSTEM.format(source=source_name, target=target_name)},
            {"role": "user", "content": text},
        ],
    }
    try:
        parsed = request_json(
            url,
            payload,
            {"Authorization": f"Bearer {key}"},
            timeout=25,
        )
        content = parsed["choices"][0]["message"]["content"]
    except (ApiError, KeyError, IndexError, TypeError) as exc:
        if isinstance(exc, ApiError):
            raise RuntimeError(str(exc)) from None
        raise RuntimeError("Translation reply was empty") from None
    cleaned = clean_translation(str(content))
    if not cleaned:
        raise RuntimeError("Translation reply was empty")
    return cleaned


def _transcribe(url: str, key: str, model: str, pcm: bytes, sample_rate: int, lang: str) -> str:
    wav = pcm_to_wav(pcm, sample_rate)
    body, content_type = encode_multipart(
        {"model": model, "language": language(lang).whisper, "response_format": "json"},
        file_field="file",
        filename="speech.wav",
        content=wav,
        mime="audio/wav",
    )
    try:
        raw = request_bytes(
            url,
            data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": content_type},
            timeout=30,
        )
    except ApiError as exc:
        raise RuntimeError(str(exc)) from None
    import json

    try:
        payload = json.loads(raw.decode("utf-8"))
        text = str(payload.get("text", "")).strip()
    except (json.JSONDecodeError, UnicodeDecodeError):
        text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        raise RuntimeError("No speech heard")
    return text


class OpenAIBackend:
    id = "openai"
    label = "OpenAI"
    short = "GPT"

    def __init__(self, config: Config) -> None:
        self.config = config

    def status(self) -> BackendStatus:
        if self.config.openai_api_key.strip():
            return BackendStatus(self.id, self.label, self.short, True, "key set, stdlib client")
        return BackendStatus(self.id, self.label, self.short, False, "set OPENAI_API_KEY")

    def _require_key(self) -> str:
        key = self.config.openai_api_key.strip()
        if not key:
            raise RuntimeError("Missing OpenAI key")
        return key

    def transcribe(self, pcm: bytes, sample_rate: int, lang: str) -> str:
        if len(pcm) < 400:
            raise RuntimeError("No speech heard")
        return _transcribe(
            f"{_OPENAI}/audio/transcriptions",
            self._require_key(),
            self.config.openai_transcribe_model,
            pcm,
            sample_rate,
            lang,
        )

    def translate(self, text: str, source: str, target: str) -> str:
        cleaned = text.strip()
        if not cleaned:
            raise RuntimeError("Nothing to translate")
        if language(source).code == language(target).code:
            return cleaned
        return _chat(
            f"{_OPENAI}/chat/completions",
            self._require_key(),
            self.config.openai_chat_model,
            source,
            target,
            cleaned,
        )

    def synthesize(self, text: str, lang: str) -> bytes | None:
        cleaned = text.strip()
        if not cleaned:
            return None
        key = self._require_key()
        payload = {
            "model": self.config.openai_tts_model,
            "voice": self.config.openai_tts_voice,
            "input": cleaned,
            "response_format": "wav",
        }
        import json

        try:
            return request_bytes(
                f"{_OPENAI}/audio/speech",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                timeout=30,
            )
        except ApiError as exc:
            raise RuntimeError(str(exc)) from None
        del lang


class GroqBackend:
    id = "groq"
    label = "Groq"
    short = "GROQ"

    def __init__(self, config: Config) -> None:
        self.config = config

    def status(self) -> BackendStatus:
        if self.config.groq_api_key.strip():
            detail = f"{self.config.groq_chat_model}, voice for EN/AR"
            return BackendStatus(self.id, self.label, self.short, True, detail)
        return BackendStatus(self.id, self.label, self.short, False, "set GROQ_API_KEY")

    def _require_key(self) -> str:
        key = self.config.groq_api_key.strip()
        if not key:
            raise RuntimeError("Missing Groq key")
        return key

    def transcribe(self, pcm: bytes, sample_rate: int, lang: str) -> str:
        if len(pcm) < 400:
            raise RuntimeError("No speech heard")
        return _transcribe(
            f"{_GROQ}/audio/transcriptions",
            self._require_key(),
            self.config.groq_transcribe_model,
            pcm,
            sample_rate,
            lang,
        )

    def translate(self, text: str, source: str, target: str) -> str:
        cleaned = text.strip()
        if not cleaned:
            raise RuntimeError("Nothing to translate")
        if language(source).code == language(target).code:
            return cleaned
        return _chat(
            f"{_GROQ}/chat/completions",
            self._require_key(),
            self.config.groq_chat_model,
            source,
            target,
            cleaned,
        )

    def synthesize(self, text: str, lang: str) -> bytes | None:
        """Groq Orpheus speaks English and Arabic. Other languages return None."""
        cleaned = text.strip()
        code = language(lang).code
        if not cleaned or code not in ("en", "ar"):
            return None
        key = self._require_key()
        if code == "ar":
            model = "canopylabs/orpheus-arabic-saudi"
            voice = "fahad"
        else:
            model = self.config.groq_tts_model
            voice = self.config.groq_tts_voice
        payload = {
            "model": model,
            "voice": voice,
            "input": cleaned,
            "response_format": "wav",
            "sample_rate": 22050,
        }
        import json

        try:
            return request_bytes(
                f"{_GROQ}/audio/speech",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                timeout=30,
            )
        except ApiError:
            return None
