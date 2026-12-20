# MochiTalk Grimdark

This branch is a grimdark variant of MochiTalk, a real-time voice and text translator for the [M5Stack Cardputer Zero](https://docs.m5stack.com/en/core/Cardputer-Zero). The screen is a 1.9 inch ST7789 panel at **320 × 170**. The app draws that resolution directly with pygame-ce. Two original companions react while you talk, type, or listen: **Vesper**, a cute chibi armored gothic sister, and **Oss**, a cute chibi servo skull.

It also runs as a desktop preview on macOS and Linux. Pass `--windowed --scale 3` and the same HUD is drawn three times larger.

## What it does

- **Push-to-talk.** Hold `Tab` (the Talk key) or `Space`, then release to transcribe, translate, show the line, and speak it.
- **Live mode.** An energy voice-activity detector starts and ends utterances on its own.
- **Type mode.** Type on the 46-key keyboard and press `OK` / `Enter` to translate and speak. Useful when the room is noisy.
- **Camera mode.** Point the lens at a sign or menu. `K` opens CAM. `Tab`, `Space`, or `Enter` snaps a photo, reads it, shows both lines, and speaks the translation.
- **Swap.** One key flips source and target.
- **Twenty languages.** English, Japanese, Spanish, French, German, Korean, Chinese, Italian, Portuguese, Russian, Arabic, Hindi, Vietnamese, Thai, Indonesian, Turkish, Polish, Dutch, Ukrainian, and Swedish.
- **Three grimdark themes.** Obsidian Vigil, Crimson Nave, and Incense Ash. Ash, embers, or incense smoke drift on the left stage.
- **Two companions.** Press `P` to switch Vesper and Oss. Each has idle, listening, and speaking portraits.
- **Replay and history.** `R` speaks the last line again. `H` opens the recent list.

## Backends

| Id | When to use | Needs a key |
| --- | --- | --- |
| `free` | Default. Type-to-translate works with no setup. Voice uses Google Web Speech when `SpeechRecognition` is installed. | No |
| `openai` | `gpt-4o-mini-transcribe`, `gpt-4o-mini`, and `tts-1`. | `OPENAI_API_KEY` |
| `groq` | `whisper-large-v3-turbo`, `llama-3.1-8b-instant`, and Orpheus speech for English and Arabic. Other languages fall back to espeak-ng. | `GROQ_API_KEY` |
| `offline` | Optional Vosk small model, one Argos pair, espeak-ng, optional Piper. Tight on 512 MB. | No |
| `demo` | Phrasebook and a short chime. No microphone and no network. | No |

`--demo` does not overwrite the backend saved in your config.

Free translation prefers `deep-translator` and otherwise calls the public MyMemory endpoint with the standard library. Speech playback tries edge-tts, then gTTS, then `espeak-ng`. The demo chime is not a voice; it exists so the speaking pose and replay work with the network off.

## Cardputer Zero install

Raspberry Pi OS aarch64, on the Cardputer Zero or another Pi:

```bash
git clone <this-repo-url> mochitalk
cd mochitalk
chmod +x install_cardputer_zero.sh
./install_cardputer_zero.sh
./.venv/bin/python -m mochitalk
```

The script installs SDL2, ALSA utilities, `espeak-ng`, DejaVu, WenQuanYi Micro Hei, and Noto core fonts, then creates `.venv` and installs pygame-ce. On aarch64 it also adds the piwheels index. It adds your user to `audio`, `video`, `input`, and `render`. Log out once if the microphone or the KMS display was denied.

A source tarball of this variant unpacks to the same tree. After `tar -xzf mochitalk-grimdark-1.1.0-cardputer.tar.gz`, run the installer from that folder.

Options:

- `--full-fonts` also installs `fonts-noto-cjk` (a large package). WenQuanYi Micro Hei already covers Japanese, Chinese, and Korean.
- `--core-only` skips SpeechRecognition, deep-translator, and edge-tts. Typing plus MyMemory plus espeak-ng still works.
- `--autostart` writes `~/.config/autostart/mochitalk.desktop`.
- `--kiosk` writes a systemd user unit that launches fullscreen with `SDL_VIDEODRIVER=kmsdrm`. Prefer this on a console boot. On a running desktop, use `--autostart` instead.

## Debian packages

Architecture `all` and `arm64` packages install `mochitalk` on PATH and the app under `/usr/lib/mochitalk`:

```bash
sudo apt-get install ./mochitalk-grimdark_1.1.0_all.deb
# or, on the Cardputer Zero / Raspberry Pi:
sudo apt-get install ./mochitalk-grimdark_1.1.0_arm64.deb
mochitalk --demo --fullscreen
```

The packages depend on `python3` and `python3-pygame`. Speech, OCR, and CJK fonts are recommended extras, the same set the installer script pulls in.

## Desktop preview

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m mochitalk --demo --windowed --scale 3
python -m mochitalk --demo --windowed --scale 3 --companion servo
```

`scripts/preview.sh` does the same thing. Press `P` to switch companions.

## macOS

On a MacBook, double-click `run_mac.command` or run:

```bash
chmod +x run_mac.command
./run_mac.command
```

The script creates `.venv`, installs pygame-ce, and opens the demo in a 960 × 510 window (`--windowed --scale 3`). Japanese, Korean, and Chinese use Hiragino Sans, PingFang, or Apple SD Gothic Neo, so you do not install a CJK font. The window stays at that size on a Retina display.

When you want live translation over Wi-Fi:

```bash
./run_mac.command --live
```

That uses the free online backend. The first live run also installs SpeechRecognition, deep-translator, edge-tts, and sounddevice for the microphone. If those voice packages are missing, macOS `say` speaks the translation (Kyoko for Japanese, Yuna for Korean, Tingting for Chinese). Grant microphone access when macOS asks. Press `M` to type instead of talking.

Headless screenshots:

```bash
python -m mochitalk --render-previews ./previews --preview-scale 3
```

That writes 960 × 510 PNGs (320 × 170 drawn at 3×, so text stays smooth).

## Keys

The Cardputer Zero keyboard is a 46-key QWERTY matrix plus two top keys, `Esc/Home` and `Talk/Tab`. The OS owns the sticky `sym`, `shift`, and `fn` layers and the long-press Home action (hold Esc about 3 seconds). MochiTalk sees the resulting characters.

| Key | Main screen | Inside a menu | While typing |
| --- | --- | --- | --- |
| `Tab` / Talk | Push-to-talk | Push-to-talk | Push-to-talk |
| `Space` | Push-to-talk | Push-to-talk | Insert a space |
| `S` | Swap languages | Down | Letter, or swap with Ctrl |
| `M` | Cycle PTT, LIVE, TYPE, CAM | | Ctrl+M cycles mode |
| `K` | Camera mode | | Ctrl+K opens the camera |
| `L` `T` `P` `B` `H` | Language, theme, companion, backend, history | | Ctrl+letter does the same |
| `R` | Replay last line | | Ctrl+R replays |
| `F` `Z` `X` `C` | Up, left, down, right | Up, left, down, right | Letters |
| `W` `A` `D` | Up, left, right | Up, left, right | Letters |
| arrows | Move | Move | Move |
| `OK` / `Enter` | Send typed text | Keep the selection | Send the draft |
| `Esc` | Cancel listen or clear the draft | Undo and close | Clear the draft |
| `Del` | | | Backspace |
| `F1` `?` | Help | Help | |

A short `Tab` press latches the microphone until the next press. Holding it for about 280 ms sends on release. `Esc` cancels a listen or an in-flight translation. `Ctrl+Q` quits while a draft is open; `Esc` then `Ctrl+Q`, or the window close, quits from the main screen.

## Modes

- **PTT.** The default. Talk, release, read both lines, hear the translation.
- **LIVE.** The mic stays open. Speech has to stay above the energy threshold for a few frames. About 700 ms of quiet, or 12 seconds, ends the utterance.
- **TYPE.** The draft sits in the dialogue card. `Enter` translates it. The draft stops at 96 characters.
- **CAM.** A viewfinder sits in the dialogue card. `Tab`, `Space`, or `Enter` snaps a photo. The card then shows a thumbnail, the text on the sign, and the translation. The companion holds the listening pose while the photo is read and the speaking pose while the translation plays.

Set the source language to the language printed on the sign and the target to the language you want to hear. `K` jumps straight to CAM.

## Camera

### Cardputer Zero

The installer adds `tesseract-ocr` (English). The built-in IMX219 is captured with `rpicam-still` at 1280×720 so the 512 MB board never decodes a full 8 megapixel frame. If that binary is missing, MochiTalk tries `libcamera-still`, then `fswebcam`, then `ffmpeg` on `/dev/video0`.

Japanese, Korean, and Chinese signs need a traineddata pack. `rpicam-apps` provides `rpicam-still` on current Raspberry Pi OS:

```bash
sudo apt-get install tesseract-ocr-jpn tesseract-ocr-kor tesseract-ocr-chi-sim rpicam-apps
```

With `OPENAI_API_KEY` or `GROQ_API_KEY` set, one vision request does OCR and translation. OpenAI uses `gpt-4o-mini`. Groq uses `meta-llama/llama-4-scout-17b-16e-instruct`. Override those with `MOCHITALK_OPENAI_VISION_MODEL` and `MOCHITALK_GROQ_VISION_MODEL`. The active backend wins when both keys are set and that backend is OpenAI or Groq; otherwise OpenAI is preferred. Without a key, `tesseract` reads the photo and the usual translation and speech path speaks it. A missing language pack falls back to `eng`, and the card says which pack to install.

### Mac

`./run_mac.command` is demo mode. Press `K`, then `Tab`. Each snap advances a painted sign: a Japanese ramen menu, a Tokyo station board, a Spanish café, then a Korean barbecue menu. Nothing opens the webcam or the network.

A real webcam needs `ffmpeg` or `imagesnap`, and Camera permission for the terminal:

```bash
brew install ffmpeg
./run_mac.command --live --source ja --target en
```

Press `K`, then `Tab`. If neither tool is installed, the card says to install ffmpeg or imagesnap and to allow Camera access.

Translate a file you already have. This skips the painted signs. With an API key, vision reads the photo. Without one, install `tesseract` (and a language pack such as `tesseract-ocr-jpn`):

```bash
./run_mac.command --image ~/Desktop/sign.jpg --source ja --target en
python -m mochitalk --image sign.jpg --source ja --target en --windowed --scale 3
```

`--image` opens CAM and snaps that file once. Passing `--demo` as well keeps the run offline, so that file is read with `tesseract` instead of vision.

`S` swaps the pair immediately, including while a menu is choosing the other side: picking the language that is already on the opposite side swaps the two and keeps the cursor on the side you were editing. `Esc` restores the pair, theme, companion, or backend from the moment the menu opened.

## Configuration

Settings live in `~/.config/mochitalk/config.json`, or the path in `MOCHITALK_CONFIG`. See `config.example.json`. The file is written with mode `0600`.

Environment variables override the file at runtime and are not copied into it:

| Variable | Effect |
| --- | --- |
| `MOCHITALK_BACKEND` | `free`, `openai`, `groq`, `offline`, `demo` |
| `MOCHITALK_SOURCE` `MOCHITALK_TARGET` | Language codes |
| `MOCHITALK_THEME` | `obsidian_vigil`, `crimson_nave`, `incense_ash` |
| `MOCHITALK_COMPANION` | `sister` (Vesper) or `servo` (Oss) |
| `MOCHITALK_MODE` | `ptt`, `live`, `type`, `cam` |
| `OPENAI_API_KEY` | Enables the OpenAI backend |
| `GROQ_API_KEY` | Enables the Groq backend |
| `MOCHITALK_VOSK_MODEL` | Path to a Vosk model directory |
| `MOCHITALK_PIPER_MODEL` | Optional Piper `.onnx` model |
| `MOCHITALK_OPENAI_TRANSCRIBE_MODEL` | Default `gpt-4o-mini-transcribe` |
| `MOCHITALK_OPENAI_CHAT_MODEL` | Default `gpt-4o-mini` |
| `MOCHITALK_GROQ_CHAT_MODEL` | Default `llama-3.1-8b-instant`. `llama-3.3-70b-versatile` is more accurate and slower. |

Put keys in the environment when you can. A key already stored in the JSON file is kept when other settings are saved. The process log redacts key values.

OpenAI calls `POST /v1/audio/transcriptions`, the chat completions endpoint, and `POST /v1/audio/speech` (`tts-1`, voice `nova`, WAV). Groq uses `https://api.groq.com/openai/v1` with the same shape. Groq speech uses `canopylabs/orpheus-v1-english` (voice `autumn`) for English and `canopylabs/orpheus-arabic-saudi` (voice `fahad`) for Arabic. If that request fails, the app speaks with espeak-ng, or with macOS `say` when espeak-ng is not installed.

### Offline on 512 MB

The Cardputer Zero has 512 MB of LPDDR2. Do not install PyTorch or a large Whisper build for the default path.

```bash
./.venv/bin/pip install -r requirements-offline.txt
# one small Vosk model, for example vosk-model-small-en-us-0.15
# one Argos pair, installed with argos-translate's own tools
```

Then set `vosk_model_path` or `MOCHITALK_VOSK_MODEL`. Run from a console so the desktop compositor is not also resident, keep a single Argos language pair, and add a swap file if the model load is tight. Piper is optional (`piper --model <file>`). Until the model directory exists and the packages import, the offline row in the backend menu stays not ready.

## Display and audio

The HUD is 320 × 170. Fullscreen picks an integer scale up to 4 and letterboxes the rest. On macOS, and on a desktop with `DISPLAY` or `WAYLAND_DISPLAY` set, the app opens a window unless you pass `--fullscreen`. A Mac with no scale flag uses 3×.

| Situation | What to set |
| --- | --- |
| MacBook | `./run_mac.command` or `--windowed --scale 3` |
| Console on the Cardputer | `SDL_VIDEODRIVER=kmsdrm` (the kiosk unit does this) |
| Raspberry Pi desktop | leave SDL alone, or `SDL_VIDEODRIVER=x11` / `wayland` |
| No microphone | press `M` until the pill says TYPE |
| Thin CJK glyphs on the Pi | install `fonts-wqy-microhei` (the installer does) |
| Japanese on a Mac | nothing extra; Hiragino, PingFang, or Apple SD Gothic Neo |

Capture uses `sounddevice` when it is installed, then `arecord` on Linux. On macOS it next tries `ffmpeg` (AVFoundation) and `sox`. Playback uses pygame.mixer, then `aplay` or `mpg123`, and `afplay` on a Mac. Speech falls through edge-tts, gTTS, espeak-ng, and macOS `say`. The status icons are signal bars and a microphone: green when Wi-Fi is up and the mic is present, dim when the link is down or the mic is simulated (demo).

## Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

The suite covers the session state machine, the Cardputer key map, config persistence (including keys that must stay out of the file), companion selection, the backend router, the energy VAD, and a headless 320 × 170 render of every theme, companion, and overlay. UI tests force `SDL_VIDEODRIVER=dummy`.

## Memory

- One pygame surface at 320 × 170 on the device. A 3× preview is about 960 × 510.
- One camera still, requested at 1280×720, plus a small thumbnail on the card. The full frame is dropped after OCR.
- One translation worker. The queue keeps a single pending job.
- One audio clip is kept for replay. Older history rows drop their bytes and can be spoken again with espeak-ng or the active backend.
- Cloud clients use `urllib`. Vosk, Argos, SpeechRecognition, and edge-tts are imported only when that backend is used.
- The font cache is capped. Particles stay in the left column so they do not cover the dialogue.

## Troubleshooting

- **Black screen on the Pi.** Try `SDL_VIDEODRIVER=kmsdrm python -m mochitalk --fullscreen` from a console, or `SDL_VIDEODRIVER=x11` under the desktop.
- **No mic.** The top-right mic icon stays dim. Use TYPE mode, or check `arecord -l` and that your user is in the `audio` group.
- **Camera tool missing.** On the Pi, install `rpicam-apps` (`rpicam-still` or `libcamera-still`). On a Mac, install `ffmpeg` or `imagesnap` and allow Camera access for the terminal.
- **Sign comes back blank or Latin-only.** Install the matching tesseract pack (`tesseract-ocr-jpn`, `tesseract-ocr-kor`, `tesseract-ocr-chi-sim`) or set `OPENAI_API_KEY` / `GROQ_API_KEY` for vision OCR. Set the source language to the language on the sign.
- **Google speech fails.** The free speech path depends on Google's web recognizer and on Wi-Fi. Translation of typed text still uses MyMemory. Switch the backend menu to OpenAI or Groq if you have a key.
- **Boxes instead of Japanese.** On the Pi, install `fonts-wqy-microhei` or run the installer with `--full-fonts`. On a Mac, Hiragino Sans, PingFang, and Apple SD Gothic Neo are used automatically.
- **No voice on a Mac.** Install the free extras (`./run_mac.command --live`) or leave speech to the built-in `say` command. espeak-ng is optional there.
- **Offline runs out of memory.** Use one small Vosk model, one Argos pair, a console session, and swap. Do not load a second model in the same process.
- **The demo talks in chimes.** That is expected. `--demo` never calls the network or espeak. Pick `free` in the backend menu for a real voice.
