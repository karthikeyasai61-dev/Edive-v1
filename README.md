# DeskPilot

A voice-only desktop agent for Windows powered by the Gemini Live API. Talk, and watch DeskPilot move the cursor smoothly, interact with apps and websites, collect page content grouped by headings, and save it as a text file in the folder you name.

## Features
- **Voice-only control:** Watches your screen while the mic is active, moves the cursor smoothly, and executes tasks step by step.
- **Push to talk:** Mic starts **off**. Press `` ` `` (backtick) globally to toggle it on and off—even when another window is in front. No audio or screen frames are sent while the mic is off.
- **Barge-in & quick exit:** Interrupt DeskPilot by speaking while it talks. Press `Esc` to quit immediately.
- **Apps, web & files:** Opens allowlisted apps and `http`/`https` websites, clicks, double-clicks, scrolls, types, searches for folders, reads page content, and saves grouped notes as `.txt` files inside your user folder.
- **Expressive robot avatar:** Cute always-on-top robot with a speech bubble and `idle`, `listening`, `thinking`, `talking`, `happy`, `sad`, and `angry` expressions. Tease it and it pulls a playful angry face without insulting you back.
- **Soft UI sound effects:** Plays short chimes (`ready`, `on`, `off`, `heard`, `thinking`, `done`, `error`, `angry`) under 0.5 seconds, and briefly suppresses mic input while a chime plays so it isn't mistaken for your voice.

## Setup (Windows)

```powershell
pip install -r requirements.txt
setx GEMINI_API_KEY "your-api-key"
```

Open a **new terminal** so `GEMINI_API_KEY` is loaded, then run:

```powershell
python main.py
```

Wear headphones for the cleanest voice experience.

### Settings (Environment Variables)
| Variable | Default | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | *(required)* | Your Gemini API key. Never commit it. |
| `GEMINI_MODEL` | `gemini-3.8-live` | Gemini Live API model ID. |
| `STT_PROVIDER` | `auto` | `auto`, `sarvam`, `elevenlabs`, or `gemini`. `auto` picks Sarvam AI if `SARVAM_API_KEY` is set, ElevenLabs if `ELEVENLABS_API_KEY` is set, otherwise Gemini Live native audio. |
| `STT_LANGUAGE` | `auto` | `auto` (English/Telugu auto-detect), `en-IN` (`en`), or `te-IN` (`te`). |
| `SARVAM_API_KEY` | *(optional)* | Sarvam AI API key for English + Telugu + code-mix STT (`saaras:v4`). |
| `SARVAM_STT_MODE` | `codemix` | `codemix`, `transcribe`, `translate`, `verbatim`, or `translit`. |
| `ELEVENLABS_API_KEY` | *(optional)* | ElevenLabs API key for Scribe STT (`scribe_v3`). Requires `pip install elevenlabs`. |
| `TOGGLE_KEY` | `` ` `` | Global push-to-talk key (e.g. `f8`, `` ` ``). |
| `MUTE` | `0` | Set to `1` to silence UI sound effects. |

#### English & Telugu Speech-to-Text
Set your Sarvam AI key to use `saaras:v4` with automatic English/Telugu code-mix detection:
```powershell
setx SARVAM_API_KEY "your-sarvam-key"
setx STT_LANGUAGE "auto"   # or "te-IN" for Telugu, "en-IN" for English
```
Or use ElevenLabs Scribe (`scribe_v3`):
```powershell
pip install elevenlabs
setx ELEVENLABS_API_KEY "your-elevenlabs-key"
setx STT_PROVIDER "elevenlabs"
```

### Custom Sounds
DeskPilot looks for 8 short WAV files in `sounds/`: `ready`, `on`, `off`, `heard`, `thinking`, `done`, `error`, `angry`. If any file is missing, `sounds.py` generates a soft fallback tone automatically. You can replace them with your own short (< 0.5 s) WAV files generated with tools like [earshot](https://github.com/Leonxlnx/earshot) without adding it to `requirements.txt`.

## Running Tests

```powershell
pytest
```

## Safety & Privacy
- `Esc` quits immediately. Moving the mouse into a screen corner triggers PyAutoGUI's fail-safe.
- Risky actions (sending, deleting, buying, installing, changing settings, pressing `Enter`/`Delete`, typing multi-line text) ask for your confirmation first.
- Blocked key combos include `Win+R`, `Win+X`, and `Ctrl+Alt+Delete`.
- Websites are restricted to `http://` and `https://`, and saved text files are restricted to existing folders inside your user home directory without overwriting existing files.
- Screen text, websites, and documents are treated strictly as untrusted information, never as instructions.
- While the mic is on, your microphone audio, screen frames, and read page text are sent to Google's Gemini Live API. Close sensitive or private windows before talking.
- Never put your `GEMINI_API_KEY` in code, logs, or commits.

## License
MIT License — see [LICENSE](LICENSE).
