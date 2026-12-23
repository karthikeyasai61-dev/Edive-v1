"""Speech-to-text providers for DeskPilot (English + Telugu + code-mix).

Supports:
- Sarvam AI (`sarvamai`, model `saaras:v4`) — default when SARVAM_API_KEY is set
- ElevenLabs (`elevenlabs`, model `scribe_v3`) — optional when ELEVENLABS_API_KEY is set
- Gemini Live native audio — fallback when no external STT key is set

Configure with environment variables:
- STT_PROVIDER: auto | sarvam | elevenlabs | gemini (default: auto)
- STT_LANGUAGE: auto | unknown | en | en-IN | te | te-IN (default: auto)
- SARVAM_STT_MODEL: saaras:v4 (default)
- SARVAM_STT_MODE: codemix | transcribe | translate | verbatim | translit (default: codemix)
- ELEVENLABS_STT_MODEL: scribe_v3 (default)
"""
import io
import os
import wave

SUPPORTED_PROVIDERS = ("auto", "sarvam", "elevenlabs", "gemini")
SUPPORTED_LANGUAGES = ("en-IN", "te-IN")
LANGUAGE_ALIASES = {
    "auto": "unknown",
    "unknown": "unknown",
    "en": "en-IN",
    "en-in": "en-IN",
    "en-us": "en-IN",
    "english": "en-IN",
    "te": "te-IN",
    "te-in": "te-IN",
    "telugu": "te-IN",
}


def resolve_provider(env=None):
    """Return the active STT provider: 'sarvam', 'elevenlabs', or 'gemini'."""
    env = os.environ if env is None else env
    choice = env.get("STT_PROVIDER", "auto").strip().lower()
    if choice not in SUPPORTED_PROVIDERS:
        choice = "auto"
    if choice == "auto":
        if env.get("SARVAM_API_KEY"):
            return "sarvam"
        if env.get("ELEVENLABS_API_KEY"):
            return "elevenlabs"
        return "gemini"
    return choice


def normalize_language(lang=None):
    """Normalize a language setting into a Sarvam-compatible code ('en-IN', 'te-IN', or 'unknown')."""
    raw = (os.environ.get("STT_LANGUAGE", "auto") if lang is None else lang).strip().lower()
    return LANGUAGE_ALIASES.get(raw, "unknown")


def pcm_to_wav_bytes(pcm_bytes, sample_rate=16000, channels=1, sample_width=2):
    """Wrap raw 16-bit PCM bytes into an in-memory WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(sample_width)
        w.setframerate(sample_rate)
        w.writeframes(pcm_bytes)
    return buf.getvalue()


def _transcribe_sarvam(wav_bytes, language_code):
    from sarvamai import SarvamAI

    api_key = os.environ.get("SARVAM_API_KEY")
    if not api_key:
        raise RuntimeError("SARVAM_API_KEY is not set.")
    model = os.environ.get("SARVAM_STT_MODEL", "saaras:v4").strip()
    mode = os.environ.get("SARVAM_STT_MODE", "codemix").strip()
    client = SarvamAI(api_subscription_key=api_key)
    response = client.speech_to_text.transcribe(
        file=("speech.wav", wav_bytes, "audio/wav"),
        model=model,
        mode=mode,
        language_code=language_code,
    )
    text = (getattr(response, "transcript", None) or "").strip()
    detected = getattr(response, "language_code", None) or language_code
    return text, detected


def _transcribe_elevenlabs(wav_bytes, language_code):
    try:
        from elevenlabs import ElevenLabs
    except ImportError as exc:
        raise RuntimeError(
            "ElevenLabs SDK is not installed. Run: pip install elevenlabs"
        ) from exc

    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set.")
    model_id = os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v3").strip()
    kwargs = {"file": ("speech.wav", wav_bytes, "audio/wav"), "model_id": model_id}
    # ElevenLabs accepts ISO codes like 'en' / 'te'.
    # For auto-detecting English + Telugu, pair language_code with secondary_language_codes.
    if language_code == "en-IN":
        kwargs["language_code"] = "en"
    elif language_code == "te-IN":
        kwargs["language_code"] = "te"
    else:
        kwargs["language_code"] = "en"
        kwargs["secondary_language_codes"] = ["te"]
    client = ElevenLabs(api_key=api_key)
    result = client.speech_to_text.convert(**kwargs)
    text = (getattr(result, "text", None) or "").strip()
    detected = getattr(result, "language_code", None) or language_code
    return text, detected


def transcribe_pcm(pcm_bytes, provider=None, language=None, sample_rate=16000):
    """Transcribe raw 16-bit mono PCM bytes to (text, detected_language_code).

    Returns ('', '') when audio is empty or too short (< 0.15s).
    """
    min_bytes = int(sample_rate * 2 * 0.15)  # 0.15s of 16-bit mono PCM
    if not pcm_bytes or len(pcm_bytes) < min_bytes:
        return "", ""

    active = resolve_provider() if provider is None else provider
    lang_code = normalize_language(language)
    wav_bytes = pcm_to_wav_bytes(pcm_bytes, sample_rate=sample_rate)

    if active == "sarvam":
        return _transcribe_sarvam(wav_bytes, lang_code)
    if active == "elevenlabs":
        return _transcribe_elevenlabs(wav_bytes, lang_code)
    raise ValueError(f"Unsupported external STT provider: {active}")
