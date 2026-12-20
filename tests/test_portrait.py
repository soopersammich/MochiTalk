"""Companion portrait assets and the phase-to-pose map."""

from __future__ import annotations

import pygame

from mochitalk.companions import COMPANION_IDS, pose_files
from mochitalk.ui.portrait import ASSET_SIZE, assets_ready, pose_for


def test_pose_map() -> None:
    assert pose_for("idle") == "idle"
    assert pose_for("error") == "idle"
    assert pose_for("listening") == "listening"
    assert pose_for("translating") == "listening"
    assert pose_for("capturing") == "listening"
    assert pose_for("speaking") == "speaking"


def test_assets_are_small_and_sharp() -> None:
    assert assets_ready()
    pygame.init()
    for companion_id in COMPANION_IDS:
        assert assets_ready(companion_id)
        for path in pose_files(companion_id).values():
            assert path.suffix == ".jpg"
            assert 20_000 < path.stat().st_size < 120_000
            image = pygame.image.load(str(path))
            assert image.get_size() == ASSET_SIZE


def test_companion_poses_are_distinct_files() -> None:
    pygame.init()
    for companion_id in COMPANION_IDS:
        files = pose_files(companion_id)
        idle = pygame.image.load(str(files["idle"]))
        listening = pygame.image.load(str(files["listening"]))
        speaking = pygame.image.load(str(files["speaking"]))
        assert idle.get_buffer().raw != listening.get_buffer().raw
        assert idle.get_buffer().raw != speaking.get_buffer().raw
        assert listening.get_buffer().raw != speaking.get_buffer().raw
