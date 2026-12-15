#!/usr/bin/env bash
# One-time download of the CPU speech recogniser used for word times (no GPU, no keys).
# Installs to $STUDIO_TOOLS (default /opt/studio-tools). Needs github.com access.
set -euo pipefail
T="${STUDIO_TOOLS:-/opt/studio-tools}"
mkdir -p "$T"; cd "$T"
pip install -q sherpa-onnx soundfile numpy
if [ ! -d sherpa-onnx-zipformer-en-2023-06-26 ]; then
  curl -sL -o /tmp/zip.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-zipformer-en-2023-06-26.tar.bz2
  tar xjf /tmp/zip.tar.bz2 && rm /tmp/zip.tar.bz2
fi
echo "tools ready in $T"
