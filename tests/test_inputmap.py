"""Cardputer Zero key mapping, including the F/Z/X/C cluster."""

import pygame

from mochitalk.inputmap import action_for, from_pygame


def test_main_screen_hotkeys_and_cardputer_cluster() -> None:
    assert action_for("tab", typing=False, overlay=False, ctrl=False) == "ptt"
    assert action_for("space", typing=False, overlay=False, ctrl=False) == "ptt"
    assert action_for("s", typing=False, overlay=False, ctrl=False) == "swap"
    assert action_for("f", typing=False, overlay=False, ctrl=False) == "up"
    assert action_for("z", typing=False, overlay=False, ctrl=False) == "left"
    assert action_for("x", typing=False, overlay=False, ctrl=False) == "down"
    assert action_for("c", typing=False, overlay=False, ctrl=False) == "right"
    assert action_for("w", typing=False, overlay=True, ctrl=False) == "up"
    assert action_for("s", typing=False, overlay=True, ctrl=False) == "down"
    assert action_for("l", typing=False, overlay=False, ctrl=False) == "lang"
    assert action_for("p", typing=False, overlay=False, ctrl=False) == "companion"
    assert action_for("k", typing=False, overlay=False, ctrl=False) == "camera"
    assert action_for("k", typing=True, overlay=False, ctrl=False) is None
    assert action_for("k", typing=True, overlay=False, ctrl=True) == "camera"
    assert action_for("esc", typing=False, overlay=False, ctrl=False) == "back"
    assert action_for("enter", typing=True, overlay=False, ctrl=False) == "confirm"


def test_typing_keeps_letters_and_ctrl_shortcuts() -> None:
    assert action_for("space", typing=True, overlay=False, ctrl=False) is None
    assert action_for("f", typing=True, overlay=False, ctrl=False) is None
    assert action_for("s", typing=True, overlay=False, ctrl=False) is None
    assert action_for("tab", typing=True, overlay=False, ctrl=False) == "ptt"
    assert action_for("s", typing=True, overlay=False, ctrl=True) == "swap"
    assert action_for("m", typing=True, overlay=False, ctrl=True) == "mode"
    assert action_for("q", typing=True, overlay=False, ctrl=True) == "quit"
    assert action_for("up", typing=True, overlay=False, ctrl=False) == "up"


def test_pygame_keycodes_match_the_cluster() -> None:
    pygame.init()
    assert from_pygame(pygame.K_f, 0, typing=False, overlay=False) == "up"
    assert from_pygame(pygame.K_z, 0, typing=False, overlay=False) == "left"
    assert from_pygame(pygame.K_x, 0, typing=False, overlay=False) == "down"
    assert from_pygame(pygame.K_c, 0, typing=False, overlay=False) == "right"
    assert from_pygame(pygame.K_s, 0, typing=False, overlay=False) == "swap"
    assert from_pygame(pygame.K_s, pygame.KMOD_CTRL, typing=True, overlay=False) == "swap"
    assert from_pygame(pygame.K_TAB, 0, typing=True, overlay=False) == "ptt"
    assert from_pygame(pygame.K_SPACE, 0, typing=True, overlay=False) is None
    assert from_pygame(pygame.K_RETURN, 0, typing=True, overlay=False) == "confirm"
