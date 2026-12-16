#!/bin/bash
# setup.sh [--cutouts]: makes ~/.cache/scrapreel/venv with everything the scripts need.
set -e
V="${SCRAPREEL_VENV:-$HOME/.cache/scrapreel/venv}"
command -v ffmpeg >/dev/null || { echo "ffmpeg is missing. Mac: brew install ffmpeg. Ubuntu: sudo apt install ffmpeg. Windows: winget install ffmpeg"; exit 1; }
PK="numpy opencv-python-headless pillow scipy soundfile librosa faster-whisper kokoro-onnx"
[ "$1" = "--cutouts" ] && PK="$PK rembg onnxruntime"
if command -v uv >/dev/null; then
  [ -d "$V" ] || uv venv -q -p 3.12 "$V"
  uv pip install -q --python "$V/bin/python" $PK
else
  P=$(command -v python3.12 || command -v python3.11 || command -v python3.10 || command -v python3)
  [ -d "$V" ] || "$P" -m venv "$V"
  "$V/bin/pip" install -q --upgrade pip && "$V/bin/pip" install -q $PK
fi
"$V/bin/python" -c "import cv2,librosa,soundfile,faster_whisper,kokoro_onnx;print('ready')"
echo "Use this Python for every script: $V/bin/python"
