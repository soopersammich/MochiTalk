"""Energy voice-activity detector for the hands-free live mode.

Frames are 16-bit little-endian mono. The detector waits for a few loud
frames before it starts an utterance, then ends it after a stretch of quiet
or a hard maximum length. Nothing here allocates beyond the current utterance.
"""

from __future__ import annotations

from dataclasses import dataclass

from mochitalk.audio.wavutil import rms_int16


@dataclass
class VADEvent:
    kind: str  # start, level, end
    level: float
    pcm: bytes = b""


class EnergyVAD:
    def __init__(
        self,
        sample_rate: int = 16000,
        threshold: float = 0.02,
        frame_ms: int = 30,
        start_frames: int = 3,
        silence_ms: int = 700,
        min_ms: int = 300,
        max_ms: int = 12000,
    ) -> None:
        self.sample_rate = sample_rate
        self.threshold = threshold
        self.frame_bytes = max(2, int(sample_rate * frame_ms / 1000) * 2)
        self.start_frames = max(1, start_frames)
        self.silence_frames = max(1, silence_ms // frame_ms)
        self.min_frames = max(1, min_ms // frame_ms)
        self.max_frames = max(self.min_frames, max_ms // frame_ms)
        self._pending = bytearray()
        self.active = False
        self._voiced = 0
        self._silence = 0
        self._frames = 0
        self._utterance = bytearray()

    def reset(self) -> None:
        self._pending.clear()
        self.active = False
        self._voiced = 0
        self._silence = 0
        self._frames = 0
        self._utterance.clear()

    def feed(self, pcm: bytes) -> list[VADEvent]:
        self._pending.extend(pcm)
        events: list[VADEvent] = []
        while len(self._pending) >= self.frame_bytes:
            frame = bytes(self._pending[: self.frame_bytes])
            del self._pending[: self.frame_bytes]
            level = rms_int16(frame)
            voiced = level >= self.threshold
            if not self.active:
                if voiced:
                    self._voiced += 1
                    self._utterance.extend(frame)
                    if self._voiced >= self.start_frames:
                        self.active = True
                        self._silence = 0
                        self._frames = self._voiced
                        events.append(VADEvent("start", level))
                else:
                    self._voiced = 0
                    self._utterance.clear()
                continue
            self._utterance.extend(frame)
            self._frames += 1
            if voiced:
                self._silence = 0
            else:
                self._silence += 1
            ended = self._frames >= self.max_frames or (
                self._silence >= self.silence_frames and self._frames >= self.min_frames
            )
            if ended:
                events.append(VADEvent("end", level, bytes(self._utterance)))
                self.active = False
                self._voiced = 0
                self._silence = 0
                self._frames = 0
                self._utterance.clear()
            else:
                events.append(VADEvent("level", level))
        return events
