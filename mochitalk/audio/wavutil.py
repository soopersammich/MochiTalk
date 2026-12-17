"""PCM and WAV helpers that stay inside the standard library."""

from __future__ import annotations

import io
import math
import struct
import wave


def pcm_to_wav(pcm: bytes, sample_rate: int = 16000, channels: int = 1, sampwidth: int = 2) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(sampwidth)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm)
    return buffer.getvalue()


def wav_duration(data: bytes) -> float:
    try:
        with wave.open(io.BytesIO(data), "rb") as handle:
            rate = handle.getframerate() or 1
            return handle.getnframes() / rate
    except (wave.Error, EOFError):
        return 0.0


def rms_int16(pcm: bytes) -> float:
    count = len(pcm) // 2
    if count <= 0:
        return 0.0
    samples = struct.unpack("<" + "h" * count, pcm[: count * 2])
    total = 0
    for sample in samples:
        total += sample * sample
    return math.sqrt(total / count) / 32768.0


def chunk_levels(pcm: bytes, bins: int = 18) -> list[float]:
    """Split one mic frame into bar heights for the HUD."""
    count = len(pcm) // 2
    if count <= 0:
        return [0.0] * bins
    samples = struct.unpack("<" + "h" * count, pcm[: count * 2])
    size = max(1, count // bins)
    levels: list[float] = []
    for index in range(bins):
        piece = samples[index * size : (index + 1) * size]
        if not piece:
            levels.append(0.0)
            continue
        total = 0
        for sample in piece:
            total += sample * sample
        level = math.sqrt(total / len(piece)) / 32768.0
        levels.append(max(0.0, min(1.0, level * 5.0)))
    return levels


def chime_wav(text: str = "", sample_rate: int = 22050) -> bytes:
    """A short two-note chime so demo mode can 'speak' without a network."""
    duration = 0.38
    count = int(sample_rate * duration)
    frames = bytearray()
    for index in range(count):
        env = 1.0
        attack = 180
        release = 900
        if index < attack:
            env = index / attack
        elif index > count - release:
            env = max(0.0, (count - index) / release)
        freq = 523.25 if index < count * 0.45 else 659.25
        sample = math.sin(2 * math.pi * freq * index / sample_rate)
        sample += 0.35 * math.sin(2 * math.pi * freq * 2 * index / sample_rate)
        value = int(max(-32767, min(32767, 7000 * env * sample)))
        frames += struct.pack("<h", value)
    del text
    return pcm_to_wav(bytes(frames), sample_rate)
