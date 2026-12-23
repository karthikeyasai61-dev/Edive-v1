"""Small sound effects. Put your own WAV files (e.g. from earshot) in sounds/
with the same names to replace these tones. Set MUTE=1 to silence them."""
import math, os, struct, time, wave
from pathlib import Path

try:
    import winsound
except ImportError:  # non-Windows fallback (e.g. unit tests)
    winsound = None

FOLDER = Path(__file__).parent / "sounds"
TONES = {"ready": (523, 784), "on": (660, 880), "off": (880, 660),
         "heard": (740,), "thinking": (440, 494), "done": (659, 988),
         "error": (330, 220), "angry": (180, 150, 180)}
ECHO_TAIL = 0.15  # seconds to keep mic suppressed after a chime ends

_durations = {}
_mute_mic_until = 0.0

def _wav_duration(path):
    key = str(path)
    if key not in _durations:
        try:
            with wave.open(key, "rb") as w:
                frames = w.getnframes()
                rate = w.getframerate() or 22050
                _durations[key] = frames / float(rate)
        except (OSError, wave.Error, EOFError):
            _durations[key] = 0.35
    return _durations[key]

def duration(name):
    """Return the duration in seconds of sounds/<name>.wav, or 0.0 if missing."""
    path = FOLDER / f"{name}.wav"
    if not path.exists():
        return 0.0
    return _wav_duration(path)

def clear_cache():
    """Clear cached WAV durations (call after regenerating sound files)."""
    _durations.clear()

def build():
    FOLDER.mkdir(exist_ok=True)
    for name, notes in TONES.items():
        path = FOLDER / f"{name}.wav"
        if path.exists():
            continue
        data = bytearray()
        for f in notes:
            n = int(22050 * 0.11)
            for i in range(n):
                fade = math.sin(math.pi * i / n)
                data += struct.pack("<h", int(5000 * fade * math.sin(2 * math.pi * f * i / 22050)))
        with wave.open(str(path), "wb") as w:
            w.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
            w.writeframes(bytes(data))
    clear_cache()

def is_muted_for_mic():
    """True while a sound effect is playing (plus a short tail) so the mic ignores it."""
    return time.monotonic() < _mute_mic_until

def play(name):
    global _mute_mic_until
    if os.environ.get("MUTE") == "1" or winsound is None:
        return False
    path = FOLDER / f"{name}.wav"
    if not path.exists():
        return False
    dur = _wav_duration(path)
    _mute_mic_until = max(_mute_mic_until, time.monotonic() + dur + ECHO_TAIL)
    winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
    return True
