"""Microphone capture via sounddevice, then a platform recorder, then a clear miss.

The Pi path shells out to arecord so a Cardputer Zero with ALSA does not need
a compiled PortAudio binding. sounddevice is used when it imports. macOS tries
ffmpeg (AVFoundation) and sox after that, because arecord is not on a Mac.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def mic_present() -> bool:
    if sys.platform == "darwin":
        # MacBooks include a microphone. Opening it still needs a capture tool.
        return True
    cards = Path("/proc/asound/cards")
    if cards.is_file():
        text = cards.read_text(encoding="utf-8", errors="ignore")
        if text.strip() and "no soundcards" not in text.lower():
            return True
    return False


def darwin_link(text: str) -> str:
    """Classify `scutil --nwi` output. 'up' is Wi-Fi, 'eth' is another interface."""
    lowered = text.lower()
    if "no network interfaces" in lowered:
        return "down"
    online = "ip address" in lowered or "reachable" in lowered
    if not online:
        return "down"
    if "en0" in lowered or "wi-fi" in lowered or "wifi" in lowered:
        return "up"
    return "eth"


def net_status() -> str:
    """Return 'up' for Wi-Fi, 'eth' for a wired link, or 'down'."""
    if sys.platform == "darwin":
        try:
            proc = subprocess.run(["scutil", "--nwi"], capture_output=True, text=True, timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            return "down"
        return darwin_link(proc.stdout)
    wifi = False
    wired = False
    net = Path("/sys/class/net")
    if net.is_dir():
        for iface in net.iterdir():
            state_path = iface / "operstate"
            if not state_path.is_file():
                continue
            state = state_path.read_text(encoding="utf-8", errors="ignore").strip()
            if state != "up" or iface.name == "lo":
                continue
            if iface.name.startswith(("wl", "wlan")):
                wifi = True
            elif iface.name.startswith(("eth", "en", "usb")):
                wired = True
    if wifi:
        return "up"
    if wired:
        return "eth"
    return "down"


class Microphone:
    """A small non-blocking capture session. Call start(), then read()."""

    def __init__(self, sample_rate: int = 16000) -> None:
        self.sample_rate = sample_rate
        self._proc: subprocess.Popen[bytes] | None = None
        self._stream = None
        self._queue = None
        self.backend = ""
        self.error = ""

    @property
    def open(self) -> bool:
        return self._proc is not None or self._stream is not None

    def start(self) -> bool:
        if self.open:
            return True
        if self._start_sounddevice():
            self.backend = "sounddevice"
            self.error = ""
            return True
        if sys.platform == "darwin" and self._start_ffmpeg():
            self.backend = "ffmpeg"
            self.error = ""
            return True
        if sys.platform == "darwin" and self._start_rec():
            self.backend = "rec"
            self.error = ""
            return True
        if self._start_arecord():
            self.backend = "arecord"
            self.error = ""
            return True
        if sys.platform == "darwin":
            self.error = "No mic tool. pip install sounddevice, or press M for TYPE."
        else:
            self.error = "No microphone. Press M for TYPE mode."
        return False

    def read(self) -> bytes:
        if self._queue is not None:
            chunks = []
            while True:
                try:
                    chunks.append(self._queue.get_nowait())
                except Exception:
                    break
            return b"".join(chunks)
        if self._proc is None or self._proc.stdout is None:
            return b""
        try:
            data = os.read(self._proc.stdout.fileno(), 4096)
        except BlockingIOError:
            return b""
        except OSError:
            return b""
        return data or b""

    def stop(self) -> None:
        stream = self._stream
        self._stream = None
        self._queue = None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass
        proc = self._proc
        self._proc = None
        if proc is not None:
            try:
                proc.terminate()
                proc.wait(timeout=0.4)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def _start_sounddevice(self) -> bool:
        try:
            import queue
            import sounddevice as sd
        except Exception:
            return False
        audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=32)

        def callback(indata, frames, time_info, status):  # noqa: ANN001
            del frames, time_info, status
            try:
                audio_queue.put_nowait(bytes(indata))
            except queue.Full:
                pass

        try:
            stream = sd.RawInputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="int16",
                callback=callback,
                blocksize=int(self.sample_rate * 0.03),
            )
            stream.start()
        except Exception:
            return False
        self._stream = stream
        self._queue = audio_queue
        return True

    def _spawn(self, command: list[str]) -> bool:
        try:
            proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            return False
        if proc.stdout is not None:
            os.set_blocking(proc.stdout.fileno(), False)
        self._proc = proc
        return True

    def _start_ffmpeg(self) -> bool:
        binary = shutil.which("ffmpeg")
        if not binary:
            return False
        # ":0" is the default audio input. The video slot stays empty.
        return self._spawn(
            [
                binary,
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "avfoundation",
                "-i",
                ":0",
                "-f",
                "s16le",
                "-acodec",
                "pcm_s16le",
                "-ac",
                "1",
                "-ar",
                str(self.sample_rate),
                "-",
            ]
        )

    def _start_rec(self) -> bool:
        binary = shutil.which("rec") or shutil.which("sox")
        if not binary:
            return False
        command = [binary]
        if Path(binary).name == "sox":
            command.append("-d")
        command.extend(
            ["-q", "-t", "raw", "-b", "16", "-c", "1", "-r", str(self.sample_rate), "-e", "signed-integer", "-L", "-"]
        )
        return self._spawn(command)

    def _start_arecord(self) -> bool:
        binary = shutil.which("arecord")
        if not binary:
            return False
        return self._spawn(
            [binary, "-q", "-f", "S16_LE", "-c", "1", "-r", str(self.sample_rate), "-t", "raw"]
        )
