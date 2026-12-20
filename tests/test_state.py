"""Session state machine: talk, type, swap, menus, and stale results."""

from mochitalk.state import Session


def test_tap_to_talk_toggles_and_hold_sends() -> None:
    tap = Session(hold_ms=280)
    assert tap.on_key_down("ptt", 0).action == "start_listen"
    assert tap.phase == "listening"
    assert tap.on_key_up("ptt", 120).action == "none"
    assert tap.ptt_latched
    sent = tap.on_key_down("ptt", 400)
    assert sent.action == "stop_listen"
    assert tap.phase == "translating"
    assert sent.generation == 1

    hold = Session(hold_ms=280)
    hold.on_key_down("ptt", 0)
    sent = hold.on_key_up("ptt", 500)
    assert sent.action == "stop_listen"
    assert hold.phase == "translating"


def test_escape_cancels_and_ptt_is_ignored_while_busy() -> None:
    session = Session()
    session.on_key_down("ptt", 0)
    cancelled = session.on_key_down("back", 40)
    assert cancelled.action == "cancel_listen"
    assert session.phase == "idle"

    session.on_key_down("ptt", 100)
    session.on_key_up("ptt", 500)
    assert session.phase == "translating"
    assert session.on_key_down("ptt", 800).action == "none"
    assert session.on_key_up("ptt", 10).action == "none"


def test_type_mode_submits_text_and_ignores_letters_otherwise() -> None:
    session = Session(mode="type")
    session.on_key_down("char", 0, "H")
    session.on_key_down("char", 0, "i")
    session.on_key_down("backspace", 0)
    session.on_key_down("char", 0, "i")
    intent = session.on_key_down("confirm", 0)
    assert intent.action == "translate"
    assert intent.text == "Hi"
    assert session.draft == ""
    assert session.phase == "translating"
    assert session.source_text == "Hi"

    idle = Session()
    idle.on_key_down("char", 0, "a")
    assert idle.draft == ""

    capped = Session(mode="type")
    capped.on_key_down("char", 0, "a" * 120)
    assert len(capped.draft) == 96


def test_swap_mode_cycle_and_live_vad() -> None:
    session = Session()
    session.on_key_down("swap", 0)
    assert (session.source_lang, session.target_lang) == ("ja", "en")
    session.on_key_down("mode", 0)
    assert session.mode == "live"
    session.on_key_down("mode", 0)
    assert session.mode == "type"
    session.on_key_down("mode", 0)
    assert session.mode == "cam"
    session.on_key_down("mode", 0)
    assert session.mode == "ptt"

    live = Session(mode="live")
    assert live.on_vad(True, 0).action == "start_listen"
    finished = live.on_vad(False, 1000)
    assert finished.action == "stop_listen"
    assert live.phase == "translating"
    assert Session().on_vad(True, 0).action == "none"


def test_mode_change_cancels_an_open_mic() -> None:
    session = Session()
    session.on_key_down("ptt", 0)
    intent = session.on_key_down("mode", 20)
    assert intent.action == "cancel_listen"
    assert session.phase == "idle"
    assert session.mode == "live"


def test_language_menu_swaps_restores_and_keeps() -> None:
    session = Session()
    session.on_key_down("lang", 0)
    assert session.overlay == "language"
    session.on_key_down("down", 0)
    assert (session.source_lang, session.target_lang) == ("ja", "en")
    session.on_key_down("down", 0)
    assert (session.source_lang, session.target_lang) == ("es", "en")
    session.on_key_down("back", 0)
    assert session.overlay == "none"
    assert (session.source_lang, session.target_lang) == ("en", "ja")

    session.on_key_down("lang", 0)
    session.on_key_down("right", 0)
    assert session.lang_side == "target"
    session.on_key_down("down", 0)
    assert session.target_lang == "es"
    assert session.source_lang == "en"
    kept = session.on_key_down("confirm", 0)
    assert kept.action == "changed"
    assert session.overlay == "none"
    assert session.target_lang == "es"


def test_theme_and_backend_menus() -> None:
    session = Session()
    session.on_key_down("theme", 0)
    session.on_key_down("down", 0)
    assert session.theme == "crimson_nave"
    closed = session.on_key_down("theme", 0)
    assert closed.action == "changed"
    assert session.theme == "crimson_nave"

    session.on_key_down("theme", 0)
    session.on_key_down("down", 0)
    session.on_key_down("back", 0)
    assert session.theme == "crimson_nave"

    fresh = Session()
    fresh.on_key_down("theme", 0)
    fresh.on_key_down("down", 0)
    fresh.on_key_down("back", 0)
    assert fresh.theme == "obsidian_vigil"

    backend = Session(backend="free")
    backend.on_key_down("backend", 0)
    backend.on_key_down("down", 0)
    assert backend.backend == "openai"
    backend.on_key_down("back", 0)
    assert backend.backend == "free"


def test_help_history_and_replay_do_not_duplicate_rows() -> None:
    session = Session()
    session.on_key_down("help", 0)
    assert session.overlay == "help"
    assert session.on_key_down("ptt", 0).action == "none"
    session.on_key_down("help", 0)
    assert session.overlay == "none"

    generation = session._begin_job()
    assert session.on_translated("Hello", "こんにちは", b"one", generation)
    assert len(session.history) == 1
    replay = session.on_key_down("replay", 0)
    assert replay.action == "replay"
    assert session.on_replay_ready(b"two", replay.generation)
    assert len(session.history) == 1
    assert session.history[0].audio == b"two"
    assert session.phase == "speaking"
    session.on_speak_done()
    assert session.phase == "idle"


def test_history_cap_and_stale_results() -> None:
    session = Session(history_limit=3)
    for index in range(5):
        generation = session._begin_job()
        assert session.on_translated(f"s{index}", f"t{index}", b"audio", generation)
    assert len(session.history) == 3
    assert session.history[-1].source_text == "s4"
    assert session.history[-1].audio == b"audio"
    assert all(turn.audio is None for turn in session.history[:-1])
    assert session.on_translated("nope", "nope", b"x", session.generation) is False
    assert session.translated_text == "t4"

    cancelled = Session(mode="type")
    cancelled.on_key_down("char", 0, "hi")
    job = cancelled.on_key_down("confirm", 0)
    cancelled.on_key_down("back", 0)
    assert cancelled.phase == "idle"
    assert cancelled.on_translated("hi", "translated", b"a", job.generation) is False
    assert cancelled.translated_text == ""


def test_vad_does_not_start_under_a_menu() -> None:
    session = Session(mode="live")
    session.on_key_down("lang", 0)
    assert session.on_vad(True, 0).action == "none"
    assert session.phase == "idle"
