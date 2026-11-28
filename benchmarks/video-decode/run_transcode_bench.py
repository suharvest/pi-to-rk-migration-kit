#!/usr/bin/env python3
"""
4-Channel 1080p15 H.264 Decode + Re-Encode Benchmark (Pi 5 SW vs RK3576/RK3588 MPP HW).
Outputs raw H.264 Annex-B streams to /tmp and counts exact encoded frames via ffprobe/ffmpeg.
"""
import argparse
import json
import os
import re
import subprocess
import time


def read_cpu_stat():
    with open("/proc/stat") as f:
        line = f.readline().split()
    vals = [int(x) for x in line[1:]]
    idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
    return idle, sum(vals)


def read_temp_c():
    path = "/sys/class/thermal/thermal_zone0/temp"
    if os.path.exists(path):
        try:
            return round(int(open(path).read().strip()) / 1000.0, 1)
        except Exception:
            pass
    return None


def detect_pipeline():
    if os.path.exists("/dev/mpp_service"):
        out = subprocess.run(["gst-inspect-1.0", "mpph264enc"], capture_output=True)
        if out.returncode == 0:
            return "mppvideodec", "mpph264enc"
    return "avdec_h264", "openh264enc"


def count_h264_frames(path):
    """Count video slice NAL units (type 1 or 5) in an Annex-B H.264 stream without ffmpeg."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return 0
    data = open(path, "rb").read()
    # Find 4-byte start codes 00 00 00 01 and count slice NALs (nal_unit_type in {1, 5})
    frames = 0
    idx = 0
    n = len(data)
    while True:
        pos = data.find(b"\x00\x00\x00\x01", idx)
        if pos == -1 or pos + 4 >= n:
            break
        nal_type = data[pos + 4] & 0x1F
        if nal_type in (1, 5):
            frames += 1
        idx = pos + 4
    return frames


def run_bench(video_path, dec, enc, channels, duration_s):
    out_files = [f"/tmp/transcode_{i}.h264" for i in range(channels)]
    for f in out_files:
        if os.path.exists(f):
            os.remove(f)

    procs = []
    for out_f in out_files:
        cmd = [
            "gst-launch-1.0", "-q",
            "filesrc", f"location={video_path}",
            "!", "qtdemux", "!", "h264parse",
            "!", dec,
            "!", "videoconvert",
            "!", enc,
            "!", "h264parse", "config-interval=-1",
            "!", "filesink", f"location={out_f}", "sync=true"
        ]
        procs.append(subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE))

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
            "temp_c": read_temp_c(),
        })
        idle0, total0 = idle1, total1

    elapsed = time.time() - start
    for p in procs:
        p.terminate()
    for p in procs:
        p.communicate(timeout=5)

    per_stream_fps = []
    for f in out_files:
        frames = count_h264_frames(f)
        per_stream_fps.append(round(frames / elapsed, 2))
        if os.path.exists(f):
            os.remove(f)

    avg_cpu = round(sum(s["cpu_pct"] for s in cpu_samples) / len(cpu_samples), 1) if cpu_samples else 0.0
    max_cpu = round(max(s["cpu_pct"] for s in cpu_samples), 1) if cpu_samples else 0.0
    total_fps = round(sum(per_stream_fps), 1)
    target_fps = channels * 15.0
    return {
        "decoder": dec,
        "encoder": enc,
        "channels": channels,
        "duration_s": round(elapsed, 2),
        "avg_cpu_pct": avg_cpu,
        "max_cpu_pct": max_cpu,
        "per_stream_fps": per_stream_fps,
        "total_fps": total_fps,
        "target_fps": target_fps,
        "realtime_ratio": round(total_fps / target_fps, 3) if target_fps else 0.0,
        "samples": cpu_samples,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="/tmp/bench_1080p15.mp4")
    ap.add_argument("--channels", type=int, default=4)
    ap.add_argument("--duration", type=int, default=10)
    args = ap.parse_args()
    dec, enc = detect_pipeline()
    print(json.dumps(run_bench(args.video, dec, enc, args.channels, args.duration), indent=2))
