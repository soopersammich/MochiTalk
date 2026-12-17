"""Energy VAD on synthetic PCM."""

from __future__ import annotations

import struct

from mochitalk.audio.vad import EnergyVAD
from mochitalk.audio.wavutil import chunk_levels, pcm_to_wav, rms_int16


def _pcm(frames: int, amplitude: int, frame_samples: int = 480) -> bytes:
    count = frames * frame_samples
    return struct.pack("<" + "h" * count, *([amplitude] * count))


def test_rms_and_levels() -> None:
    loud = _pcm(1, 8000)
    assert rms_int16(loud) > 0.2
    assert rms_int16(_pcm(1, 0)) == 0
    levels = chunk_levels(loud, 18)
    assert len(levels) == 18
    assert max(levels) > 0.5
    wav = pcm_to_wav(loud, 16000)
    assert wav[:4] == b"RIFF"


def test_speech_starts_and_ends() -> None:
    vad = EnergyVAD(
        threshold=0.02,
        frame_ms=30,
        start_frames=3,
        silence_ms=90,
        min_ms=30,
        max_ms=2000,
    )
    assert vad.feed(_pcm(4, 0)) == []
    assert not vad.active
    started = vad.feed(_pcm(3, 8000))
    assert any(event.kind == "start" for event in started)
    assert vad.active
    ended = vad.feed(_pcm(4, 0))
    ends = [event for event in ended if event.kind == "end"]
    assert len(ends) == 1
    assert len(ends[0].pcm) > 100
    assert not vad.active


def test_short_blip_does_not_start() -> None:
    vad = EnergyVAD(threshold=0.02, start_frames=3, frame_ms=30, silence_ms=90, min_ms=30, max_ms=2000)
    events = vad.feed(_pcm(2, 8000))
    assert not any(event.kind == "start" for event in events)
    assert not vad.active


def test_max_length_forces_an_end() -> None:
    vad = EnergyVAD(threshold=0.02, start_frames=1, frame_ms=30, silence_ms=10000, min_ms=30, max_ms=120)
    events = vad.feed(_pcm(4, 8000))
    assert any(event.kind == "end" for event in events)
    assert not vad.active
