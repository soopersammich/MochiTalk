"""Build a renderer View from the live session."""

from __future__ import annotations

from mochitalk.companions import companion
from mochitalk.models import View
from mochitalk.state import Session


def hint_for(session: Session) -> str:
    if session.overlay != "none":
        return ""
    if session.phase == "listening":
        if session.mode == "live" and not session.ptt_latched:
            return "Live mic   ESC cancel"
        if session.ptt_latched:
            return "TAB again to send   ESC cancel"
        return "Release to send   ESC cancel"
    if session.phase == "capturing":
        return "Reading the sign   ESC cancel"
    if session.phase == "translating":
        return "ESC cancel"
    if session.phase == "error":
        return "ESC back   TAB try again"
    if session.mode == "cam":
        if session.note:
            return session.note
        if session.photo_lang:
            return "TAB snap again   H history"
        return "TAB  SPACE  ENTER snap"
    if session.note:
        return session.note
    if session.mode == "type":
        return "ENTER send   TAB talk   CTRL+S swap"
    if session.mode == "live":
        return "Live   S swap   M mode   L lang"
    return "TAB talk   S swap   P ally   H help"


def build_view(session: Session, settings_rows: list[tuple[str, str, str]], font_name: str, now: float) -> View:
    history_rows = [
        (f"{turn.source_lang.upper()}→{turn.target_lang.upper()}", turn.source_text, turn.translated_text)
        for turn in session.history
    ]
    return View(
        theme_id=session.theme,
        companion_id=session.companion,
        phase=session.phase,
        mode=session.mode,
        backend_short=_short(session.backend),
        source_lang=session.source_lang,
        target_lang=session.target_lang,
        source_text=session.source_text,
        translated_text=session.translated_text,
        draft=session.draft,
        error=session.error,
        note=session.note,
        overlay=session.overlay,
        wifi=session.wifi,
        mic=session.mic,
        waveform=list(session.waveform),
        now=now,
        blink=False,
        lang_side=session.lang_side,
        lang_index=session.lang_index,
        theme_index=session.theme_index,
        companion_index=session.companion_index,
        settings_index=session.settings_index,
        settings_rows=settings_rows,
        history_rows=history_rows,
        history_index=session.history_index,
        hint=hint_for(session),
        font_name=font_name,
        ptt_latched=session.ptt_latched,
        show_cursor=session.mode == "type" and session.overlay == "none" and int(now * 2) % 2 == 0,
        flash=session.flash,
        thumb=session.thumb,
        photo_lang=session.photo_lang,
    )


def companion_short(session: Session) -> str:
    return companion(session.companion).short


def _short(backend: str) -> str:
    return {
        "demo": "DEMO",
        "free": "FREE",
        "openai": "GPT",
        "groq": "GROQ",
        "offline": "OFF",
    }.get(backend, backend.upper()[:4])
