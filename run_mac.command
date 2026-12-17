#!/bin/bash
# Double-click this file on a Mac, or run it from Terminal.
#
#   ./run_mac.command
#       Demo window at 3x. No microphone and no network.
#
#   ./run_mac.command --live
#       Real translations over Wi-Fi (free backend). The first run also
#       installs SpeechRecognition, deep-translator, edge-tts, and sounddevice.
#       macOS `say` speaks if those voice packages are missing.
#       Extra arguments are passed through, for example:
#       ./run_mac.command --live --source en --target ja
#       ./run_mac.command --image ~/Desktop/sign.jpg --source ja --target en
#
# Camera mode: press K, then Tab, Space, or Enter. With no extra flags the
# demo cycles four painted signs. --image translates that file (vision if an
# API key is set, otherwise tesseract). A webcam needs ffmpeg or imagesnap.
set -euo pipefail

cd "$(dirname "$0")"

pause() {
  echo
  read -r -p "Press return to close..." _
}

fail() {
  echo "$1" >&2
  pause
  exit 1
}

if ! command -v python3 >/dev/null 2>&1; then
  fail "python3 was not found. Install Python 3 from https://www.python.org/downloads/ and run this again."
fi

LIVE=0
if [[ "${1:-}" == "--live" || "${1:-}" == "--wifi" ]]; then
  LIVE=1
  shift
fi

IMAGE=0
for arg in "$@"; do
  if [[ "$arg" == "--image" ]]; then
    IMAGE=1
  fi
done

if [[ ! -d .venv ]]; then
  python3 -m venv .venv || fail "Could not create .venv."
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || fail "Could not install requirements.txt."

if [[ "$LIVE" -eq 1 ]]; then
  python -m pip install -r requirements-free.txt || echo "Free extras did not install. Typing still works, and macOS say can speak the result."
  python -m pip install sounddevice || echo "sounddevice did not install. Press M and use TYPE mode, or install it later with: pip install sounddevice"
  ARGS=(--windowed --scale 3 --backend free)
elif [[ "$IMAGE" -eq 1 ]]; then
  # A real photo, not the painted demo signs. Vision runs when a key is set.
  ARGS=(--windowed --scale 3)
else
  ARGS=(--demo --windowed --scale 3)
fi

set +e
python -m mochitalk "${ARGS[@]}" "$@"
status=$?
set -e
if [[ "$status" -ne 0 ]]; then
  echo "MochiTalk exited with status $status."
  pause
fi
exit "$status"
