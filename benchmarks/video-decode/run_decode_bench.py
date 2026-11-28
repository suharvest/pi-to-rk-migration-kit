#!/usr/bin/env python3
"""
Unified Multi-Stream 1080p15 H.264 Decode Benchmark (Raspberry Pi 5 vs Rockchip RK3576/RK3588).
Measures per-second system CPU% (/proc/stat), available memory, SoC temperature, and aggregate FPS.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import time


def read_cpu_stat():
    with open("/proc/stat") as f:
        line = f.readline().split()
    vals = [int(x) for x in line[1:]]
    idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
    return idle, sum(vals)


def read_mem_avail_mb():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    return 0


def read_temp_c():
    path = "/sys/class/thermal/thermal_zone0/temp"
    if os.path.exists(path):
        try:
            return round(int(open(path).read().strip()) / 1000.0, 1)
        except Exception:
            pass
    return None


def detect_decoder():
    if os.path.exists("/dev/mpp_service"):
        out = subprocess.run(["gst-inspect-1.0", "mppvideodec"], capture_output=True)
        if out.returncode == 0:
            return "mppvideodec"
    return "avdec_h264"


def ensure_test_video(video_path):
    if os.path.exists(video_path) and os.path.getsize(video_path) > 100_000:
        return
    if not shutil.which("ffmpeg"):
        raise RuntimeError(f"Test video {video_path} not found and ffmpeg is not installed.")
    print(f"Generating 20s 1080p15 H.264 test stream at {video_path} ...")
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=15",
        "-t", "20", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast",
        video_path
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_bench(video_path, decoder, channels, duration_s, sync_mode):
    procs = []
    for _ in range(channels):
        cmd = [
            "gst-launch-1.0", "-v",
            "filesrc", f"location={video_path}",
            "!", "qtdemux", "!", "h264parse",
            "!", decoder,
            "!", "fpsdisplaysink", "video-sink=fakesink",
            f"sync={'true' if sync_mode else 'false'}",
            "text-overlay=false", "signal-fps-measurements=true",
            "fps-update-interval=1000",
        ]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        procs.append(p)

    cpu_samples = []
    idle0, total0 = read_cpu_stat()
    start = time.time()
    while time.time() - start < duration_s:
        time.sleep(1.0)
        idle1, total1 = read_cpu_stat()
        dt = total1 - total0
        di = idle1 - idle0
        cpu_pct = round(100.0 * (dt - di) / dt, 1) if dt > 0 else 0.0
        cpu_samples.append({
            "t": round(time.time() - start, 1),
            "cpu_pct": cpu_pct,
            "mem_avail_mb": read_mem_avail_mb(),
            "temp_c": read_temp_c(),
        })
        idle0, total0 = idle1, total1

    for p in procs:
        p.terminate()

    per_stream_fps = []
    for p in procs:
        out, _ = p.communicate(timeout=5)
        matches = re.findall(r"current:\s*([0-9.]+),\s*average:\s*([0-9.]+)", out)
        per_stream_fps.append(float(matches[-1][1]) if matches else 0.0)

    avg_cpu = round(sum(s["cpu_pct"] for s in cpu_samples) / len(cpu_samples), 1) if cpu_samples else 0.0
    max_cpu = round(max(s["cpu_pct"] for s in cpu_samples), 1) if cpu_samples else 0.0
    total_fps = round(sum(per_stream_fps), 1)
    target_fps = channels * 15.0
    return {
        "decoder": decoder,
        "channels": channels,
        "sync": sync_mode,
        "duration_s": duration_s,
        "avg_cpu_pct": avg_cpu,
        "max_cpu_pct": max_cpu,
        "per_stream_fps": per_stream_fps,
        "total_fps": total_fps,
        "target_fps": target_fps,
        "realtime_ratio": round(total_fps / target_fps, 3) if target_fps else 0.0,
        "samples": cpu_samples,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Multi-stream 1080p15 H.264 decode benchmark")
    ap.add_argument("--video", default="/tmp/bench_1080p15.mp4", help="Path to 1080p15 H.264 MP4")
    ap.add_argument("--decoder", default="auto", help="auto | mppvideodec | avdec_h264")
    ap.add_argument("--channels", type=int, default=6, help="Number of concurrent streams (e.g. 6 or 16)")
    ap.add_argument("--duration", type=int, default=10, help="Measurement duration in seconds")
    ap.add_argument("--no-sync", action="store_true", help="Disable real-time clock sync (measure max decode speed)")
    args = ap.parse_args()

    ensure_test_video(args.video)
    dec = detect_decoder() if args.decoder == "auto" else args.decoder
    res = run_bench(args.video, dec, args.channels, args.duration, not args.no_sync)
    print(json.dumps(res, indent=2))
