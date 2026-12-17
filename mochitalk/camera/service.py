"""Snap a frame and turn it into source text, a translation, and a thumbnail."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from mochitalk.camera.capture import host_platform, run_capture, select_capture
from mochitalk.camera.imageutil import fit_frame, make_thumb
from mochitalk.camera.ocr import choose_route, tesseract_read, vision_model, vision_read
from mochitalk.camera.samples import SignSample, sample_at, sample_png, translate_sample
from mochitalk.languages import language


@dataclass(frozen=True)
class Scan:
    source_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    note: str
    thumb: bytes
    route: str


def scan_sign(
    *,
    demo: bool,
    image_path: str,
    sample_index: int,
    source: str,
    target: str,
    backend,
    openai_key: str,
    groq_key: str,
    backend_id: str,
    platform: str | None = None,
) -> Scan:
    acquired, sample = _acquire(
        demo=demo,
        image_path=image_path,
        sample_index=sample_index,
        platform=platform or host_platform(),
    )
    frame = fit_frame(acquired)
    try:
        thumb = make_thumb(frame)
    except (OSError, ValueError):
        thumb = b""
    route = choose_route(
        demo=demo,
        has_sample=sample is not None,
        openai_key=openai_key,
        groq_key=groq_key,
        backend_id=backend_id,
    )
    note = ""
    if route == "demo" and sample is not None:
        source_text = sample.source_text
        translated = translate_sample(sample, target, backend)
        source_lang = sample.source_lang
    elif route == "vision-openai":
        source_text, translated = vision_read(
            frame,
            source=source,
            target=target,
            api="openai",
            key=openai_key.strip(),
            model=vision_model("openai"),
        )
        source_lang = language(source).code
    elif route == "vision-groq":
        source_text, translated = vision_read(
            frame,
            source=source,
            target=target,
            api="groq",
            key=groq_key.strip(),
            model=vision_model("groq"),
        )
        source_lang = language(source).code
    else:
        source_text, note = tesseract_read(frame, source)
        translated = backend.translate(source_text, source, target).strip()
        source_lang = language(source).code
        if not translated:
            raise RuntimeError("Empty translation")
    if not source_text.strip() or not translated.strip():
        raise RuntimeError("No text found in the photo.")
    return Scan(
        source_text=source_text.strip(),
        translated_text=translated.strip(),
        source_lang=source_lang,
        target_lang=language(target).code,
        note=note,
        thumb=thumb,
        route=route,
    )


def _acquire(*, demo: bool, image_path: str, sample_index: int, platform: str) -> tuple[bytes, SignSample | None]:
    plan = select_capture(platform=platform, demo=demo, image_path=image_path)
    if plan.kind == "missing":
        raise RuntimeError(plan.message)
    if plan.kind == "demo":
        sample = sample_at(sample_index)
        return sample_png(sample), sample
    if plan.kind == "file":
        path = Path(image_path).expanduser()
        if not path.is_file():
            raise RuntimeError(f"Image not found: {path.name}")
        return path.read_bytes(), None
    with tempfile.TemporaryDirectory(prefix="mochitalk-cam-") as tmp:
        dest = Path(tmp) / "snap.jpg"
        run_capture(plan, dest)
        return dest.read_bytes(), None
