"""Companion portrait assets and the phase-to-pose map."""

from __future__ import annotations

import pygame

from mochitalk.ui.portrait import ASSET_SIZE, POSE_FILES, assets_ready, pose_for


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
    for path in POSE_FILES.values():
        assert path.suffix == ".jpg"
        assert 20_000 < path.stat().st_size < 120_000
        image = pygame.image.load(str(path))
        assert image.get_size() == ASSET_SIZE
