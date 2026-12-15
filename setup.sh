#!/usr/bin/env bash
# One-time setup on Linux (sandbox, GitHub Actions, WSL). Windows/macOS: install Python 3.11+ and ffmpeg, then `pip install -r requirements.txt`.
set -euo pipefail
cd "$(dirname "$0")"
if command -v apt-get >/dev/null; then
  SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
  $SUDO apt-get update -q >/dev/null && $SUDO apt-get install -y -q libegl1 libegl-mesa0 libgbm1 libgl1-mesa-dri ffmpeg >/dev/null
fi
pip install -q -r requirements.txt
mkdir -p work
echo "Ready. Optional: studio/setup_tools.sh (speech recogniser for word times); Kokoro model files into models/kokoro/."
