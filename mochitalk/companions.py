"""Selectable grimdark companions. Portraits live in mochitalk/assets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ASSET_DIR = Path(__file__).resolve().parent / "assets"
POSES = ("idle", "listening", "speaking")


@dataclass(frozen=True)
class Companion:
    id: str
    name: str
    short: str
    blurb: str


COMPANIONS: tuple[Companion, ...] = (
    Companion(
        id="sister",
        name="Vesper",
        short="VESPER",
        blurb="Armored gothic sister",
    ),
    Companion(
        id="servo",
        name="Oss",
        short="OSS",
        blurb="Chibi servo skull",
    ),
)

BY_ID: dict[str, Companion] = {item.id: item for item in COMPANIONS}
COMPANION_IDS: tuple[str, ...] = tuple(item.id for item in COMPANIONS)
DEFAULT_COMPANION = "sister"


def normalize_companion(companion_id: str, default: str = DEFAULT_COMPANION) -> str:
    if companion_id in BY_ID:
        return companion_id
    return default


def companion(companion_id: str) -> Companion:
    return BY_ID[normalize_companion(companion_id)]


def companion_index(companion_id: str) -> int:
    companion_id = normalize_companion(companion_id)
    for index, item in enumerate(COMPANIONS):
        if item.id == companion_id:
            return index
    return 0


def pose_path(companion_id: str, pose: str) -> Path:
    companion_id = normalize_companion(companion_id)
    if pose not in POSES:
        pose = "idle"
    return ASSET_DIR / f"{companion_id}_{pose}.jpg"


def pose_files(companion_id: str | None = None) -> dict[str, Path]:
    if companion_id is None:
        files: dict[str, Path] = {}
        for item in COMPANIONS:
            for pose in POSES:
                files[f"{item.id}_{pose}"] = pose_path(item.id, pose)
        return files
    return {pose: pose_path(companion_id, pose) for pose in POSES}
