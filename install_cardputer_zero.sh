#!/usr/bin/env bash
# Install MochiTalk on Raspberry Pi OS (aarch64), including Cardputer Zero.
# Idempotent. Safe to re-run.
#
#   ./install_cardputer_zero.sh
#   ./install_cardputer_zero.sh --full-fonts
#   ./install_cardputer_zero.sh --autostart
#   ./install_cardputer_zero.sh --kiosk
#   ./install_cardputer_zero.sh --core-only
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

AUTOSTART=0
KIOSK=0
CORE_ONLY=0
FULL_FONTS=0

usage() {
  cat <<'EOF'
Usage: ./install_cardputer_zero.sh [options]

  --autostart    Add an XDG autostart entry for the desktop session
  --kiosk        Add a systemd user service using SDL_VIDEODRIVER=kmsdrm
  --full-fonts   Also install fonts-noto-cjk (large download)
  --core-only    Skip the optional free-backend Python packages
  -h, --help     Show this help
EOF
}

for arg in "$@"; do
  case "$arg" in
    --autostart) AUTOSTART=1 ;;
    --kiosk) KIOSK=1 ;;
    --core-only) CORE_ONLY=1 ;;
    --full-fonts) FULL_FONTS=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ "$(id -u)" -eq 0 ]]; then
  SUDO=""
else
  SUDO="sudo"
fi

echo "MochiTalk Grimdark installer"
echo "  machine: $(uname -m)"
echo "  root:    $ROOT"

$SUDO apt-get update
$SUDO apt-get install -y \
  python3 \
  python3-venv \
  python3-pip \
  libsdl2-2.0-0 \
  libsdl2-ttf-2.0-0 \
  libsdl2-mixer-2.0-0 \
  libportaudio2 \
  alsa-utils \
  mpg123 \
  espeak-ng \
  tesseract-ocr \
  fonts-dejavu-core \
  fonts-wqy-microhei \
  fonts-noto-core \
  ca-certificates

if [[ "$FULL_FONTS" -eq 1 ]]; then
  $SUDO apt-get install -y fonts-noto-cjk || echo "fonts-noto-cjk was not installed; WenQuanYi Micro Hei is still available."
fi

TARGET_USER="${SUDO_USER:-}"
if [[ -z "$TARGET_USER" && "$(id -u)" -ne 0 ]]; then
  TARGET_USER="$(id -un)"
fi
if [[ -n "$TARGET_USER" ]]; then
  $SUDO usermod -aG audio,video,input,render "$TARGET_USER" || true
fi

python3 -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/python" -m pip install --upgrade pip

ARCH="$(uname -m)"
if [[ "$ARCH" == "aarch64" || "$ARCH" == "armv7l" ]]; then
  export PIP_EXTRA_INDEX_URL="${PIP_EXTRA_INDEX_URL:-https://www.piwheels.org/simple}"
fi

"$ROOT/.venv/bin/pip" install -r "$ROOT/requirements.txt"
if [[ "$CORE_ONLY" -eq 0 ]]; then
  if ! "$ROOT/.venv/bin/pip" install -r "$ROOT/requirements-free.txt"; then
    echo "Free extras failed to install. Type-to-translate still works with MyMemory and espeak-ng."
    echo "Re-run with --core-only if you want to skip them."
  fi
fi

PYTHON="$ROOT/.venv/bin/python"

if [[ "$AUTOSTART" -eq 1 ]]; then
  mkdir -p "$HOME/.config/autostart"
  sed "s|@PYTHON@|$PYTHON|g" "$ROOT/share/mochitalk.desktop" > "$HOME/.config/autostart/mochitalk.desktop"
  echo "Autostart entry: $HOME/.config/autostart/mochitalk.desktop"
fi

if [[ "$KIOSK" -eq 1 ]]; then
  mkdir -p "$HOME/.config/systemd/user"
  cat > "$HOME/.config/systemd/user/mochitalk.service" <<EOF
[Unit]
Description=MochiTalk
After=sound.target

[Service]
Environment=SDL_VIDEODRIVER=kmsdrm
Environment=SDL_AUDIODRIVER=alsa
WorkingDirectory=$ROOT
ExecStart=$PYTHON -m mochitalk --fullscreen
Restart=on-failure
RestartSec=2

[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload || true
  systemctl --user enable --now mochitalk.service || true
  echo "Kiosk unit: $HOME/.config/systemd/user/mochitalk.service"
fi

echo
echo "Ready."
echo "  Run:     $PYTHON -m mochitalk"
echo "  Preview: $PYTHON -m mochitalk --demo --windowed --scale 3"
echo "  Camera:  press K, or M until the pill says CAM. Tab, Space, or Enter snaps a sign."
echo "tesseract-ocr is installed (English). For Japanese, Korean, and Chinese signs:"
echo "  sudo apt-get install tesseract-ocr-jpn tesseract-ocr-kor tesseract-ocr-chi-sim"
echo "The Pi camera uses rpicam-still from rpicam-apps. Older images call it libcamera-still."
echo "If the audio or display group was just added, log out and back in."
