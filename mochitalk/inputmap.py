"""Map key names to actions, following the Cardputer Zero keyboard guide.

Outside a text field, F / Z / X / C are Up / Left / Down / Right.
S swaps languages on the main screen and moves down inside a menu.
While typing, letter keys insert characters. Ctrl+letter keeps the shortcut.
"""

from __future__ import annotations

# Actions the session understands.
# ptt, back, confirm, backspace, up, down, left, right,
# swap, lang, theme, companion, backend, history, mode, camera, replay, help, quit, char

_CTRL = {
    "l": "lang",
    "t": "theme",
    "p": "companion",
    "b": "backend",
    "h": "history",
    "m": "mode",
    "k": "camera",
    "r": "replay",
    "s": "swap",
    "q": "quit",
}

_MAIN = {
    "l": "lang",
    "t": "theme",
    "p": "companion",
    "b": "backend",
    "h": "history",
    "m": "mode",
    "k": "camera",
    "r": "replay",
    "slash": "help",
    "f1": "help",
    "question": "help",
}


def from_pygame(key: int, mod: int, *, typing: bool, overlay: bool) -> str | None:
    """Translate a pygame keycode. Imported lazily so tests of action_for stay headless."""
    import pygame

    names = {
        pygame.K_TAB: "tab",
        pygame.K_SPACE: "space",
        pygame.K_ESCAPE: "esc",
        pygame.K_RETURN: "enter",
        pygame.K_KP_ENTER: "enter",
        pygame.K_BACKSPACE: "backspace",
        pygame.K_DELETE: "backspace",
        pygame.K_UP: "up",
        pygame.K_DOWN: "down",
        pygame.K_LEFT: "left",
        pygame.K_RIGHT: "right",
        pygame.K_F1: "f1",
        pygame.K_SLASH: "slash",
    }
    question = getattr(pygame, "K_QUESTION", None)
    if question is not None:
        names[question] = "question"
    name = names.get(key, pygame.key.name(key))
    return action_for(name, typing=typing, overlay=overlay, ctrl=bool(mod & pygame.KMOD_CTRL))


def action_for(key: str, *, typing: bool, overlay: bool, ctrl: bool) -> str | None:
    """Return a logical action, or None when the key should insert text."""
    if ctrl:
        if key == "h":
            return "help"
        return _CTRL.get(key)

    if key == "tab":
        return "ptt"
    if key == "space":
        return None if typing else "ptt"
    if key in ("esc", "home"):
        return "back"
    if key in ("enter", "ok"):
        return "confirm"
    if key == "backspace":
        return "backspace"
    if key in ("f1", "question"):
        return "help"

    menu = overlay or not typing
    if menu:
        if key == "s":
            return "down" if overlay else "swap"
        nav = {
            "up": "up",
            "down": "down",
            "left": "left",
            "right": "right",
            "w": "up",
            "a": "left",
            "d": "right",
            # Cardputer cluster: F up, Z left, X down, C right.
            "f": "up",
            "z": "left",
            "x": "down",
            "c": "right",
        }
        if key in nav:
            return nav[key]
        if not typing:
            return _MAIN.get(key)
        return None

    if key in ("up", "down", "left", "right"):
        return key
    return None
