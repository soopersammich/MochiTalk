"""macOS Speech Synthesis fallback.

`say` ships with macOS and speaks Japanese, Korean, Chinese, and the other
catalog languages when espeak-ng is not installed. It is a no-op on Linux.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from mochitalk.languages import language

# Compact voices that ship with macOS. A missing voice falls through to the default.
SAY_VOICES = {
    "en": "Samantha",
    "ja": "Kyoko",
    "es": "Monica",
    "fr": "Amelie",
    "de": "Anna",
    "ko": "Yuna",
    "zh": "Tingting",
    "it": "Alice",
    "pt": "Luciana",
    "ru": "Milena",
    "ar": "Maged",
    "hi": "Lekha",
    "th": "Kanya",
    "id": "Damayanti",
    "tr": "Yelda",
    "pl": "Zosia",
    "nl": "Xander",
    "sv": "Alva",
    "vi": "Linh",
    "uk": "Lesya",
}


def say_bin() -> str | None:
    if sys.platform != "darwin":
        return None
    return shutil.which("say")


def say_commands(binary: str, text: str, lang_code: str, path: str) -> list[list[str]]:
    voice = SAY_VOICES.get(language(lang_code).code)
    base = [binary, "-o", path, "--file-format=WAVE", "--data-format=LEI16@22050"]
    commands = []
    if voice:
        commands.append([*base, "-v", voice, text])
    commands.append([*base, text])
    return commands


def say_wav(text: str, lang_code: str) -> bytes | None:
    binary = say_bin()
    if not binary or not text.strip():
        return None
    fd, name = tempfile.mkstemp(prefix="mochitalk-say-", suffix=".wav")
    os.close(fd)
    path = Path(name)
    try:
        for command in say_commands(binary, text, lang_code, str(path)):
            try:
                proc = subprocess.run(command, capture_output=True, timeout=25)
            except (OSError, subprocess.TimeoutExpired):
                return None
            if proc.returncode == 0 and path.is_file() and path.stat().st_size > 44:
                data = path.read_bytes()
                if data[:4] == b"RIFF":
                    return data
        return None
    finally:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
