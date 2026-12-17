"""Zero-key online mode.

Speech uses the SpeechRecognition Google Web Speech wrapper when that package
is installed. Translation prefers deep-translator and falls back to the public
MyMemory endpoint, which needs only the standard library. Speech playback
tries edge-tts, then gTTS, then espeak-ng.
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlencode

from mochitalk.audio.espeak import espeak_bin, espeak_wav
from mochitalk.audio.say import say_bin, say_wav
from mochitalk.backends.httpapi import ApiError, request
from mochitalk.languages import language
from mochitalk.models import BackendStatus
from mochitalk.util import utf8_chunks


def _have(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


class FreeBackend:
    id = "free"
    label = "Free online"
    short = "FREE"

    def status(self) -> BackendStatus:
        parts: list[str] = []
        parts.append("Google STT" if _have("speech_recognition") else "type text")
        parts.append("Google translate" if _have("deep_translator") else "MyMemory")
        if _have("edge_tts"):
            parts.append("edge-tts")
        elif _have("gtts"):
            parts.append("gTTS")
        elif espeak_bin():
            parts.append("espeak")
        elif say_bin():
            parts.append("say")
        else:
            parts.append("text only")
        return BackendStatus(self.id, self.label, self.short, True, " + ".join(parts))

    def transcribe(self, pcm: bytes, sample_rate: int, lang: str) -> str:
        if not _have("speech_recognition"):
            raise RuntimeError("Install SpeechRecognition or use TYPE mode")
        import speech_recognition as sr

        audio = sr.AudioData(pcm, sample_rate, 2)
        try:
            text = sr.Recognizer().recognize_google(audio, language=language(lang).google_stt)
        except sr.UnknownValueError:
            raise RuntimeError("No speech heard") from None
        except sr.RequestError:
            raise RuntimeError("Speech service unreachable") from None
        return str(text).strip()

    def translate(self, text: str, source: str, target: str) -> str:
        cleaned = text.strip()
        if not cleaned:
            raise RuntimeError("Nothing to translate")
        source_lang = language(source)
        target_lang = language(target)
        if source_lang.code == target_lang.code:
            return cleaned
        if _have("deep_translator"):
            try:
                return self._deep(cleaned, source_lang.translate, target_lang.translate)
            except Exception:
                # MyMemory still works when the Google wrapper is blocked.
                pass
        return self._mymemory(cleaned, source_lang.translate, target_lang.translate)

    def synthesize(self, text: str, lang: str) -> bytes | None:
        cleaned = text.strip()
        if not cleaned:
            return None
        if _have("edge_tts"):
            audio = self._edge(cleaned, language(lang).edge)
            if audio:
                return audio
        if _have("gtts"):
            audio = self._gtts(cleaned, language(lang).code)
            if audio:
                return audio
        return espeak_wav(cleaned, language(lang).code) or say_wav(cleaned, language(lang).code)

    def _deep(self, text: str, source: str, target: str) -> str:
        from deep_translator import GoogleTranslator

        translated = GoogleTranslator(source=source, target=target).translate(text)
        if not translated:
            raise RuntimeError("Empty translation")
        return str(translated).strip()

    def _mymemory(self, text: str, source: str, target: str) -> str:
        pieces = []
        for chunk in utf8_chunks(text, 420):
            query = urlencode({"q": chunk, "langpair": f"{source}|{target}"})
            url = "https://api.mymemory.translated.net/get?" + query
            try:
                _status, body = request(url, timeout=20, method="GET")
            except ApiError as exc:
                raise RuntimeError(str(exc)) from exc
            import json

            try:
                payload = json.loads(body.decode("utf-8"))
                translated = payload["responseData"]["translatedText"]
            except (json.JSONDecodeError, KeyError, TypeError):
                raise RuntimeError("Translation service returned an odd reply") from None
            if not isinstance(translated, str) or "MYMEMORY WARNING" in translated.upper():
                raise RuntimeError("Translation limit reached. Try again shortly.")
            pieces.append(translated.strip())
        result = "".join(pieces).strip()
        if not result:
            raise RuntimeError("Empty translation")
        return result

    def _edge(self, text: str, voice: str) -> bytes | None:
        try:
            import edge_tts
        except Exception:
            return None
        fd, name = tempfile.mkstemp(prefix="mochitalk-edge-", suffix=".mp3")
        os.close(fd)
        path = Path(name)
        try:
            async def save() -> None:
                communicate = edge_tts.Communicate(text, voice)
                await communicate.save(str(path))

            asyncio.run(save())
            if path.is_file() and path.stat().st_size > 32:
                return path.read_bytes()
        except Exception:
            return None
        finally:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        return None

    def _gtts(self, text: str, lang_code: str) -> bytes | None:
        try:
            from gtts import gTTS
        except Exception:
            return None
        code = "zh-CN" if lang_code == "zh" else lang_code
        try:
            import io

            buffer = io.BytesIO()
            gTTS(text, lang=code).write_to_fp(buffer)
            data = buffer.getvalue()
            return data or None
        except Exception:
            return None


def edge_installed() -> bool:
    return _have("edge_tts") or shutil.which("edge-tts") is not None
