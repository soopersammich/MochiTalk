"""macOS window, font, speech, and playback fallbacks. These run on Linux too."""

from __future__ import annotations

import os

from mochitalk.app import choose_display
from mochitalk.audio.capture import darwin_link
from mochitalk.audio.playback import external_player
from mochitalk.audio.say import say_bin, say_commands, say_wav
from mochitalk.ui.fonts import CJK_MATCH, MAC_CJK_FILES, first_existing, scan_font_dirs


def test_mac_window_defaults_to_scale_3() -> None:
    assert choose_display("darwin", False, False, False, 0) == ("window", 3)
    assert choose_display("darwin", True, False, False, 3) == ("window", 3)
    assert choose_display("darwin", True, False, False, 2) == ("window", 2)
    assert choose_display("darwin", False, True, False, 0) == ("fullscreen", 1)
    assert choose_display("linux", False, False, True, 0) == ("window", 1)
    assert choose_display("linux", False, False, False, 0) == ("fullscreen", 1)


def test_cjk_chain_includes_mac_system_faces(tmp_path) -> None:
    assert "hiraginosans" in CJK_MATCH
    assert "pingfangsc" in CJK_MATCH
    assert "applesdgothicneo" in CJK_MATCH
    assert any("Hiragino" in path for path in MAC_CJK_FILES)
    assert any("PingFang" in path for path in MAC_CJK_FILES)
    assert any("AppleSDGothicNeo" in path for path in MAC_CJK_FILES)

    sample = tmp_path / "Hiragino Sans.ttc"
    sample.write_bytes(b"font")
    assert first_existing((str(tmp_path / "missing.ttc"), str(sample))) == str(sample)
    picked = scan_font_dirs((str(tmp_path),))
    assert picked == str(sample)

    gothic = tmp_path / "AppleSDGothicNeo.ttc"
    gothic.write_bytes(b"font")
    ping = tmp_path / "PingFang.ttc"
    ping.write_bytes(b"font")
    assert scan_font_dirs((str(tmp_path),)) == str(sample)


def test_say_commands_prefer_a_japanese_voice() -> None:
    commands = say_commands("/usr/bin/say", "こんにちは", "ja", "/tmp/out.wav")
    assert commands[0][:6] == ["/usr/bin/say", "-o", "/tmp/out.wav", "--file-format=WAVE", "--data-format=LEI16@22050", "-v"]
    assert "Kyoko" in commands[0]
    assert commands[1][-1] == "こんにちは"
    assert "-v" not in commands[1]
    assert say_bin() is None
    assert say_wav("hello", "en") is None


def test_afplay_is_the_mac_player(monkeypatch) -> None:
    def which(name: str) -> str | None:
        return "/usr/bin/afplay" if name == "afplay" else None

    monkeypatch.setattr("mochitalk.audio.playback.shutil.which", which)
    assert external_player("wav") == ["afplay"]
    assert external_player("mp3") == ["afplay"]


def test_darwin_wifi_text() -> None:
    online = "en0 : flags\n           address    : 192.168.1.20\n   REACH : 0x2 (Reachable)\n"
    assert darwin_link(online) == "up"
    assert darwin_link("No network interfaces are reachable.\n") == "down"
    wired = "en5 : flags\n           address    : 10.0.0.4\n   REACH : 0x2 (Reachable)\n"
    assert darwin_link(wired) == "eth"
    assert os.path.sep == "/"
