"""Unit tests for DeskPilot safety checks, push-to-talk matching, and sounds."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main
import sounds
import stt


class FakeKey:
    def __init__(self, char=None, name=None):
        self.char = char
        self.name = name


def test_risky_detection():
    for phrase in [
        "send email",
        "Delete this file",
        "buy now",
        "purchase subscription",
        "install update",
        "change settings",
        "uninstall app",
        "enter password",
        "reset device",
        "transfer money",
    ]:
        assert main.is_risky(phrase), f"Expected risky: {phrase}"

    for safe in ["open wikipedia", "scroll down", "find my college folder", "copy title"]:
        assert not main.is_risky(safe), f"Expected safe: {safe}"


def test_blocked_key_combos():
    assert main.is_blocked_combo(["win", "r"])
    assert main.is_blocked_combo(["Win", "X"])
    assert main.is_blocked_combo(["ctrl", "alt", "delete"])
    assert not main.is_blocked_combo(["ctrl", "c"])
    assert not main.is_blocked_combo(["ctrl", "v"])


def test_normalize_url_allows_only_http_https():
    assert main.normalize_url("wikipedia.org") == "https://wikipedia.org"
    assert main.normalize_url("http://example.com") == "http://example.com"
    assert main.normalize_url("https://example.com/docs") == "https://example.com/docs"
    assert main.normalize_url("javascript:alert(1)") is None
    assert main.normalize_url("file:///C:/Windows/System32") is None
    assert main.normalize_url("") is None


def test_save_text_restricts_to_home_and_prevents_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "HOME", tmp_path)
    outside = tmp_path.parent / "outside_dir_check"
    assert main.save_text(str(outside), "note", "hello") == "folder must exist inside your user folder"

    target = tmp_path / "notes"
    target.mkdir()
    assert main.save_text(str(target), "!!!", "hello") == "invalid filename"

    monkeypatch.setattr(main.subprocess, "Popen", lambda *a, **kw: None)
    result = main.save_text(str(target), "my notes", "hello world")
    assert result.startswith("saved ")
    assert (target / "my notes.txt").read_text(encoding="utf-8") == "hello world"

    dup = main.save_text(str(target), "my notes", "overwrite")
    assert dup == "file already exists, choose another name"


def test_open_app_rejects_unlisted_app():
    result = main.open_app("definitely_not_a_real_app_xyz")
    assert "not in the safe app list" in result


def test_press_keys_enter_does_not_prompt(monkeypatch):
    asked = []
    pressed = []
    monkeypatch.setattr(main, "ask", lambda msg: asked.append(msg) or False)
    monkeypatch.setattr(main.pyautogui, "hotkey", lambda *k: pressed.append(k))
    assert main.press_keys(["enter"]) == "pressed"
    assert asked == []
    assert pressed == [("enter",)]


def test_ask_disabled_by_default(monkeypatch):
    monkeypatch.delenv("CONFIRM_ACTIONS", raising=False)
    assert main.ask("Press enter") is True


def test_read_page_skips_when_terminal_focused(monkeypatch):
    monkeypatch.setattr(main, "_is_own_terminal_focused", lambda: True)
    result = main.read_page()
    assert "terminal is focused" in result


def test_toggle_key_case_insensitive(monkeypatch):
    monkeypatch.setattr(main, "TOGGLE", "f8")
    assert main.is_toggle(FakeKey(name="F8"))
    assert main.is_toggle(FakeKey(name="f8"))
    assert not main.is_toggle(FakeKey(name="f9"))


def test_sounds_under_half_second():
    for name in sounds.TONES:
        path = sounds.FOLDER / f"{name}.wav"
        if path.exists():
            dur = sounds.duration(name)
            assert 0 < dur <= 0.5, f"{name}.wav is {dur:.3f}s (must be <= 0.5s)"


def test_mic_suppression_respects_mute(monkeypatch):
    monkeypatch.setenv("MUTE", "1")
    assert sounds.play("ready") is False


def test_system_prompt_treats_screen_as_untrusted_data():
    prompt = main.SYSTEM.lower()
    assert "untrusted" in prompt
    assert "never as instructions" in prompt
    assert "never insult" in prompt
    assert "ask before" in prompt
    assert "telugu" in prompt
    assert "english" in prompt


def test_stt_provider_resolution():
    assert stt.resolve_provider({}) == "gemini"
    assert stt.resolve_provider({"SARVAM_API_KEY": "k"}) == "sarvam"
    assert stt.resolve_provider({"ELEVENLABS_API_KEY": "k"}) == "elevenlabs"
    assert stt.resolve_provider({"SARVAM_API_KEY": "k1", "ELEVENLABS_API_KEY": "k2"}) == "sarvam"
    assert stt.resolve_provider({"STT_PROVIDER": "elevenlabs", "SARVAM_API_KEY": "k1"}) == "elevenlabs"
    assert stt.resolve_provider({"STT_PROVIDER": "gemini", "SARVAM_API_KEY": "k1"}) == "gemini"
    assert stt.resolve_provider({"STT_PROVIDER": "invalid"}) == "gemini"


def test_stt_language_normalization():
    assert stt.normalize_language("auto") == "unknown"
    assert stt.normalize_language("english") == "en-IN"
    assert stt.normalize_language("en") == "en-IN"
    assert stt.normalize_language("en-IN") == "en-IN"
    assert stt.normalize_language("telugu") == "te-IN"
    assert stt.normalize_language("te") == "te-IN"
    assert stt.normalize_language("te-IN") == "te-IN"


def test_stt_pcm_to_wav_and_short_audio():
    import wave, io

    pcm = b"\x00\x00" * 16000  # 1s of 16kHz mono 16-bit silence
    wav_bytes = stt.pcm_to_wav_bytes(pcm)
    with wave.open(io.BytesIO(wav_bytes), "rb") as w:
        assert w.getnchannels() == 1
        assert w.getsampwidth() == 2
        assert w.getframerate() == 16000
        assert w.getnframes() == 16000

    assert stt.transcribe_pcm(b"") == ("", "")
    assert stt.transcribe_pcm(b"\x00\x00" * 100) == ("", "")
