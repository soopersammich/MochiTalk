"""Small pure helpers shared by backends and the app loop."""

from __future__ import annotations


def short_error(exc: BaseException, *secrets: str, limit: int = 88) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    message = message.splitlines()[0].strip()
    for secret in secrets:
        if secret and len(secret) > 4:
            message = message.replace(secret, "***")
    if len(message) > limit:
        message = message[: limit - 3] + "..."
    return message


def clean_translation(text: str) -> str:
    cleaned = text.strip()
    pairs = (('"', '"'), ("「", "」"), ("『", "』"), ("“", "”"), ("'", "'"))
    prefixes = ("Translation:", "translation:", "Translated:", "translated:")
    for _ in range(2):
        for opening, closing in pairs:
            if len(cleaned) > 2 and cleaned.startswith(opening) and cleaned.endswith(closing):
                cleaned = cleaned[1:-1].strip()
        for prefix in prefixes:
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix) :].strip()
    return cleaned


def utf8_chunks(text: str, max_bytes: int = 420) -> list[str]:
    """Split text so each piece encodes to at most `max_bytes`."""
    if len(text.encode("utf-8")) <= max_bytes:
        return [text] if text else []
    pieces: list[str] = []
    buf = ""
    for ch in text:
        trial = buf + ch
        if buf and len(trial.encode("utf-8")) > max_bytes:
            pieces.append(buf)
            buf = ch
        else:
            buf = trial
    if buf:
        pieces.append(buf)
    return pieces
