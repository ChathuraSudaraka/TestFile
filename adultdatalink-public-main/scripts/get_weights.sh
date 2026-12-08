#!/usr/bin/env sh
# Download the public YOLOv3-tiny weights used by the engine's /annotation routes (~35 MB).
# Saved as yolov3.weights to match services/engine/database/files/data/yolov3.cfg (a tiny config).
set -eu
dest="$(cd "$(dirname "$0")/.." && pwd)/services/engine/database/files/data/yolov3.weights"
sha="dccea06f59b781ec1234ddf8d1e94b9519a97f4245748a7d4db75d5b7080a42c"
[ -f "$dest" ] && { echo "already present: $dest"; exit 0; }
curl -fL --retry 3 -o "$dest.part" https://pjreddie.com/media/files/yolov3-tiny.weights
echo "$sha  $dest.part" | sha256sum -c - >/dev/null || { rm -f "$dest.part"; echo "checksum mismatch" >&2; exit 1; }
mv "$dest.part" "$dest"
echo "saved to $dest"
