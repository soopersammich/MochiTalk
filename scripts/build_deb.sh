#!/usr/bin/env bash
# Build architecture-independent and arm64 Debian packages for MochiTalk Grimdark.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${VERSION:-1.1.0}"
OUT="${1:-$ROOT/dist}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$OUT"

build_one() {
  local arch="$1"
  local pkg="mochitalk-grimdark_${VERSION}_${arch}"
  local dest="$STAGE/$pkg"
  rm -rf "$dest"
  mkdir -p \
    "$dest/DEBIAN" \
    "$dest/usr/lib/mochitalk" \
    "$dest/usr/bin" \
    "$dest/usr/share/applications" \
    "$dest/usr/share/doc/mochitalk-grimdark"

  cp -a "$ROOT/mochitalk" "$dest/usr/lib/mochitalk/"
  find "$dest/usr/lib/mochitalk" -type d -name '__pycache__' -prune -exec rm -rf {} +
  cp "$ROOT/README.md" "$dest/usr/share/doc/mochitalk-grimdark/README.md"
  cp "$ROOT/config.example.json" "$dest/usr/share/doc/mochitalk-grimdark/config.example.json"
  gzip -9n "$dest/usr/share/doc/mochitalk-grimdark/README.md"

  cat > "$dest/usr/bin/mochitalk" <<'EOF'
#!/usr/bin/python3
import sys
sys.path.insert(0, "/usr/lib/mochitalk")
from mochitalk.__main__ import main
raise SystemExit(main())
EOF
  chmod 755 "$dest/usr/bin/mochitalk"

  cat > "$dest/usr/share/applications/mochitalk.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=MochiTalk Grimdark
Comment=Grimdark voice and text translator for Cardputer Zero
Exec=mochitalk
Terminal=false
Categories=Utility;AudioVideo;
StartupNotify=false
EOF

  cat > "$dest/DEBIAN/control" <<EOF
Package: mochitalk-grimdark
Version: $VERSION
Section: utils
Priority: optional
Architecture: $arch
Depends: python3 (>= 3.10), python3-pygame
Recommends: espeak-ng, tesseract-ocr, fonts-dejavu-core, fonts-wqy-microhei, alsa-utils, python3-pip
Maintainer: MochiTalk Grimdark <noreply@localhost>
Description: Grimdark real-time translator for the M5Stack Cardputer Zero
 MochiTalk Grimdark is a 320x170 voice and text translator with two
 selectable companions: Vesper, a cute armored gothic sister, and Oss,
 a cute chibi servo skull. Translation, camera, history, and replay
 match the original MochiTalk feature set.
EOF

  cat > "$dest/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if ! python3 -c "import pygame" >/dev/null 2>&1; then
  echo "python3-pygame is missing. Install it, or pip install pygame-ce." >&2
fi
exit 0
EOF
  chmod 755 "$dest/DEBIAN/postinst"

  dpkg-deb --root-owner-group --build "$dest" "$OUT/${pkg}.deb"
}

build_one all
build_one arm64
echo "Wrote packages in $OUT"
ls -l "$OUT"/mochitalk-grimdark_*.deb
