"""Play WAV or MP3 without blocking the UI thread.

pygame.mixer is the first choice. aplay covers WAV and mpg123 covers MP3,
which is what edge-tts returns on the Cardputer. macOS uses afplay when the
mixer cannot open the buffer.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from mochitalk.audio.wavutil import wav_duration


def external_player(kind: str) -> list[str] | None:
    """A command that plays a file of this kind, without the path argument."""
    if kind == "wav" and shutil.which("aplay"):
        return ["aplay", "-q"]
    if shutil.which("mpg123"):
        return ["mpg123", "-q"]
    if kind == "wav" and shutil.which("paplay"):
        return ["paplay"]
    if shutil.which("afplay"):
        return ["afplay"]
    return None


def _sniff(data: bytes) -> str:
    if data[:4] == b"RIFF":
        return "wav"
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
        return "mp3"
    return "wav"


class Speaker:
    def __init__(self) -> None:
        self.ok = False
        self._mixer = False
        self._proc: subprocess.Popen[bytes] | None = None
        self._temp: Path | None = None
        self._channel = None
        try:
            import pygame

            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=1024)
            self._mixer = True
            self.ok = True
        except Exception:
            self._mixer = False
            self.ok = external_player("wav") is not None

    def play(self, data: bytes) -> float:
        self.stop()
        if not data:
            return 0.0
        kind = _sniff(data)
        if self._mixer:
            played = self._play_mixer(data, kind)
            if played is not None:
                return played
        return self._play_process(data, kind)

    def busy(self) -> bool:
        if self._channel is not None:
            try:
                return bool(self._channel.get_busy())
            except Exception:
                return False
        if self._proc is not None:
            return self._proc.poll() is None
        return False

    def stop(self) -> None:
        if self._channel is not None:
            try:
                self._channel.stop()
            except Exception:
                pass
            self._channel = None
        if self._proc is not None:
            try:
                self._proc.terminate()
            except Exception:
                pass
            self._proc = None
        if self._temp is not None:
            try:
                self._temp.unlink(missing_ok=True)
            except OSError:
                pass
            self._temp = None

    def _play_mixer(self, data: bytes, kind: str) -> float | None:
        import pygame

        path = self._write_temp(data, kind)
        try:
            sound = pygame.mixer.Sound(str(path))
            self._channel = sound.play()
            return float(sound.get_length() or wav_duration(data) or 0.4)
        except Exception:
            return None

    def _play_process(self, data: bytes, kind: str) -> float:
        player = external_player(kind)
        if player is None:
            return 0.0
        path = self._write_temp(data, kind)
        duration = wav_duration(data) if kind == "wav" else 0.0
        if duration <= 0:
            duration = max(0.4, len(data) / 4000)
        try:
            self._proc = subprocess.Popen(
                [*player, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except OSError:
            return 0.0
        self.ok = True
        return duration

    def _write_temp(self, data: bytes, kind: str) -> Path:
        if self._temp is not None:
            try:
                self._temp.unlink(missing_ok=True)
            except OSError:
                pass
        directory = "/dev/shm" if os.path.isdir("/dev/shm") else None
        handle = tempfile.NamedTemporaryFile(
            prefix="mochitalk-", suffix="." + kind, delete=False, dir=directory
        )
        handle.write(data)
        handle.close()
        self._temp = Path(handle.name)
        return self._temp
