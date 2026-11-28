#!/usr/bin/env bash
set -euo pipefail

# Run 6-ch and 16-ch 1080p15 H.264 benchmarks across fleet devices.
# Usage: ./run_all_via_fleet.sh [device1 device2 ...]
DEVICES=("${@:-harvest-pi cat-remote radxa}")
if [ "$#" -gt 0 ]; then
  DEVICES=("$@")
else
  DEVICES=(harvest-pi cat-remote radxa)
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="$SCRIPT_DIR/results_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUT_DIR"

# Generate shared test video once locally if ffmpeg is available
VIDEO_LOCAL="$SCRIPT_DIR/bench_1080p15.mp4"
if [ ! -f "$VIDEO_LOCAL" ]; then
  ffmpeg -y -f lavfi -i testsrc2=size=1920x1080:rate=15 -t 20 \
    -c:v libx264 -pix_fmt yuv420p -preset fast "$VIDEO_LOCAL" -loglevel error
fi

for dev in "${DEVICES[@]}"; do
  echo "=== Pushing benchmark kit to $dev ==="
  ~/.rpty/bin/fleet push "$dev" "$VIDEO_LOCAL" /tmp/bench_1080p15.mp4
  ~/.rpty/bin/fleet push "$dev" "$SCRIPT_DIR/run_decode_bench.py" /tmp/run_decode_bench.py

  for ch in 6 16; do
    echo "=== Running ${ch}-ch 1080p15 H.264 on $dev ==="
    ~/.rpty/bin/fleet exec --timeout 40 "$dev" \
      "python3 /tmp/run_decode_bench.py --video /tmp/bench_1080p15.mp4 --decoder auto --channels $ch --duration 10" \
      > "$OUT_DIR/${dev}_${ch}ch.json"
    grep -E '"decoder"|"avg_cpu_pct"|"total_fps"|"realtime_ratio"' "$OUT_DIR/${dev}_${ch}ch.json"
  done
done

echo "All results saved to: $OUT_DIR"
