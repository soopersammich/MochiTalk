#!/usr/bin/env bash
# Source tarball that installs the same way as the original Cardputer script.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${VERSION:-1.1.0}"
OUT="${1:-$ROOT/dist}"
NAME="mochitalk-grimdark-${VERSION}-cardputer"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$OUT" "$STAGE/$NAME"
tar -C "$ROOT" \
  --exclude='.git' \
  --exclude='.venv' \
  --exclude='__pycache__' \
  --exclude='.pytest_cache' \
  --exclude='dist' \
  --exclude='previews' \
  --exclude='*.pyc' \
  -cf - . | tar -C "$STAGE/$NAME" -xf -
tar -C "$STAGE" -czf "$OUT/${NAME}.tar.gz" "$NAME"
echo "Wrote $OUT/${NAME}.tar.gz"
