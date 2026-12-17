"""espeak-ng fallback. Tiny, offline, and already in the Cardputer install."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from mochitalk.languages import language


def espeak_bin() -> str | None:
    return shutil.which("espeak-ng") or shutil.which("espeak")


def espeak_wav(text: str, lang_code: str) -> bytes | None:
    binary = espeak_bin()
    if not binary or not text.strip():
        return None
    voice = language(lang_code).espeak
    fd, name = tempfile.mkstemp(prefix="mochitalk-espeak-", suffix=".wav")
    os.close(fd)
    path = Path(name)
    try:
        commands = (
            [binary, "-v", voice, "-s", "150", "-w", str(path), text],
            [binary, "-s", "150", "-w", str(path), text],
        )
        for command in commands:
            try:
                proc = subprocess.run(command, capture_output=True, timeout=20)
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
