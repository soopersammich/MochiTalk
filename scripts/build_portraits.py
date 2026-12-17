#!/usr/bin/env python3
"""Rebuild mochitalk/assets portraits from the original bust paintings.

Needs Pillow. The app itself only needs pygame. Output is 300×438 JPEG,
which is 1:1 with the HUD frame at --scale 3.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "mochitalk" / "assets"
SIZE = (300, 438)


def fit(path: Path, dest: Path) -> None:
    image = Image.open(path).convert("RGB")
    width, height = image.size
    crop = image.crop((int(width * 0.06), 0, int(width * 0.94), int(height * 0.80)))
    cw, ch = crop.size
    scale = max(SIZE[0] / cw, SIZE[1] / ch)
    resized = crop.resize((int(cw * scale + 0.5), int(ch * scale + 0.5)), Image.Resampling.LANCZOS)
    nw, nh = resized.size
    x = max(0, (nw - SIZE[0]) // 2)
    y = max(0, int((nh - SIZE[1]) * 0.18))
    fitted = resized.crop((x, y, x + SIZE[0], y + SIZE[1]))
    fitted = fitted.filter(ImageFilter.UnsharpMask(radius=1.1, percent=70, threshold=2))
    dest.parent.mkdir(parents=True, exist_ok=True)
    fitted.save(dest, "JPEG", quality=86, optimize=True, subsampling=0)
    print(f"{dest.name} {dest.stat().st_size} bytes")


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print("usage: build_portraits.py IDLE.jpg LISTENING.jpg SPEAKING.jpg", file=sys.stderr)
        return 2
    names = ("companion_idle.jpg", "companion_listening.jpg", "companion_speaking.jpg")
    for source, name in zip(argv[1:], names, strict=True):
        fit(Path(source), OUT / name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
