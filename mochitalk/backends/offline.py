"""Optional local pipeline: a small Vosk model, Argos Translate, espeak or Piper.

Importing this module does not import vosk or argostranslate. Those packages
pull in native libraries and are loaded only when a call actually needs them.
On a 512 MB Cardputer, run one small Vosk model and one Argos language pair,
from a console session, with swap available. See the README.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import tempfile
from pathlib import Path

from mochitalk.audio.espeak import espeak_wav
from mochitalk.config import Config
from mochitalk.languages import language
from mochitalk.models import BackendStatus


def _have(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


class OfflineBackend:
    id = "offline"
    label = "Offline"
    short = "OFF"

    def __init__(self, config: Config) -> None:
        self.config = config
        self._model = None
        self._model_path = ""

    def status(self) -> BackendStatus:
        missing = []
        path = self.config.vosk_model_path.strip()
        if not path or not Path(path).is_dir():
            missing.append("Vosk model path")
        elif not _have("vosk"):
            missing.append("vosk package")
        if not _have("argostranslate"):
            missing.append("argostranslate")
        if missing:
            return BackendStatus(self.id, self.label, self.short, False, "need " + ", ".join(missing))
        voice = "piper" if self.config.piper_model else "espeak"
        return BackendStatus(self.id, self.label, self.short, True, f"local model + {voice}")

    def transcribe(self, pcm: bytes, sample_rate: int, lang: str) -> str:
        model = self._load_model()
        from vosk import KaldiRecognizer

        recognizer = KaldiRecognizer(model, sample_rate)
        recognizer.AcceptWaveform(pcm)
        import json

        try:
            payload = json.loads(recognizer.FinalResult())
            text = str(payload.get("text", "")).strip()
        except json.JSONDecodeError:
            text = ""
        if not text:
            raise RuntimeError("No speech heard")
        code = language(lang).code
        folder = Path(self.config.vosk_model_path).name.lower()
        if code not in folder and code != "en":
            # Still return the text. The README explains one model is one language.
            return text
        return text

    def translate(self, text: str, source: str, target: str) -> str:
        cleaned = text.strip()
        if not cleaned:
            raise RuntimeError("Nothing to translate")
        source_code = language(source).code
        target_code = language(target).code
        if source_code == target_code:
            return cleaned
        if not _have("argostranslate"):
            raise RuntimeError("argostranslate is not installed")
        import argostranslate.translate

        installed = argostranslate.translate.get_installed_languages()
        source_lang = next((item for item in installed if item.code == source_code), None)
        if source_lang is None:
            raise RuntimeError(f"No Argos package for {source_code}. Try: argospm install translate-{source_code}_{target_code}")
        try:
            translation = source_lang.get_translation(next(item for item in installed if item.code == target_code))
        except StopIteration:
            translation = None
        if translation is None:
            raise RuntimeError(
                f"Install one pair only: argospm install translate-{source_code}_{target_code}"
            )
        result = str(translation.translate(cleaned)).strip()
        if not result:
            raise RuntimeError("Empty translation")
        return result

    def synthesize(self, text: str, lang: str) -> bytes | None:
        cleaned = text.strip()
        if not cleaned:
            return None
        piper = self._piper(cleaned)
        if piper:
            return piper
        return espeak_wav(cleaned, language(lang).code)

    def _load_model(self):
        path = self.config.vosk_model_path.strip()
        if not path or not Path(path).is_dir():
            raise RuntimeError("Set vosk_model_path to a small model directory")
        if not _have("vosk"):
            raise RuntimeError("vosk is not installed")
        if self._model is not None and self._model_path == path:
            return self._model
        from vosk import Model

        self._model = Model(path)
        self._model_path = path
        return self._model

    def _piper(self, text: str) -> bytes | None:
        model = self.config.piper_model.strip()
        if not model or not Path(model).is_file():
            return None
        binary = shutil.which(self.config.piper_bin) or shutil.which("piper")
        if not binary:
            return None
        fd, name = tempfile.mkstemp(prefix="mochitalk-piper-", suffix=".wav")
        import os

        os.close(fd)
        path = Path(name)
        try:
            proc = subprocess.run(
                [binary, "--model", model, "--output_file", str(path)],
                input=text.encode("utf-8"),
                capture_output=True,
                timeout=30,
            )
            if proc.returncode == 0 and path.is_file() and path.stat().st_size > 44:
                data = path.read_bytes()
                if data[:4] == b"RIFF":
                    return data
        except (OSError, subprocess.TimeoutExpired):
            return None
        finally:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        return None
