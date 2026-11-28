# Pi-to-RK Migration & Benchmark Kit

Reproducible benchmarks, Docker device templates, and GStreamer/ONNX migration guides for moving edge AI and industrial workloads from **Raspberry Pi 4/5 / CM4 / CM5 (+ Hailo-8)** to **Rockchip RK3576 / RK3588** (`reComputer RK3576`, `reComputer RK3588`, `reComputer Industrial RK3576`).

> **Note**: This kit complements [**reComputer AI Lab**](https://www.seeedstudio.com/) (pre-built RKNN/RKLLM containers) and [**`solution-cli`**](https://www.npmjs.com/package/@seeed-studio/solution-cli) (`npx @seeed-studio/solution-cli` turnkey reference stacks) by providing the Raspberry Pi → Rockchip migration bridge and reproducible hardware tests.

---

## Measured Headline: 16-Ch 1080p15 H.264 Decode

Raspberry Pi 5 (BCM2712) removed hardware H.264 decoding and all hardware video encoders. In our unified GStreamer `fpsdisplaysink` (`sync=true`, 10s sampling) benchmark across identical 1920×1080 @ 15 FPS `libx264` streams:

![16-Channel 1080p15 H.264 Stress Test](assets/16ch-rtsp-showdown.gif)

| Workload (1080p @ 15 FPS H.264) | Raspberry Pi 5 (`avdec_h264`) | RK3576 (`mppvideodec`) | RK3588 (`mppvideodec`) |
|---|---|---|---|
| **6-Ch Avg / Peak CPU** | 50.9% / 67.3% | **8.2% / 19.3%** | 12.1% / 21.9% |
| **6-Ch Aggregate FPS (Target 90)** | 91.3 FPS (100% RT) | 91.3 FPS (100% RT) | 91.3 FPS (100% RT) |
| **16-Ch Avg / Peak CPU** | **96.6% / 98.5%** | **11.5% / 27.2%** | 13.7% / 32.1% |
| **16-Ch Aggregate FPS (Target 240)** | **146.2 FPS (60.9% RT, drops 39%)** | **243.3 FPS (100% RT)** | **243.4 FPS (100% RT)** |
| **4-Ch Decode + Re-Encode CPU** | **91.9% avg** (`openh264enc`) | **16.9% avg** (`mpph264enc`) | **14.1% avg** (`mpph264enc`) |
| **Peak Measured SoC Temp (16-Ch)** | 65.0°C | 47.2°C | 57.3°C |

See [RESULTS.md](RESULTS.md) for raw JSON logs, full vision/voice/LLM reference-design numbers, and Seeed SKU BOM pricing.

---

## Quick Start: Reproduce on Your Own Board

### 1. Single-Board Video Decode Benchmark
Requires `gstreamer1.0-tools`, `gstreamer1.0-plugins-good`, `gstreamer1.0-libav`, `ffmpeg`, and `python3`:

```bash
cd benchmarks/video-decode

# 6-channel 1080p15 H.264 real-time test (auto-detects mppvideodec vs avdec_h264)
python3 run_decode_bench.py --channels 6 --duration 10

# 16-channel 1080p15 H.264 stress test
python3 run_decode_bench.py --channels 16 --duration 10
```

### 2. Multi-Board Fleet Runner
```bash
cd benchmarks/video-decode
./run_all_via_fleet.sh harvest-pi cat-remote radxa
```

---

## Migration Templates

- **Docker Compose**: [migration/docker-compose.rk.yml](migration/docker-compose.rk.yml) — standard `/dev/mpp_service`, `/dev/rga`, `/dev/dri`, and `librknnrt.so` mounts + `iptables-legacy` note.
- **GStreamer / FFmpeg**: [migration/gstreamer-cheatsheet.md](migration/gstreamer-cheatsheet.md) — `avdec_h264` → `mppvideodec` and `x264enc` → `mpph264enc` drop-in replacements.
- **ONNX → RKNN**: [migration/onnx-to-rknn/README.md](migration/onnx-to-rknn/README.md) — YOLOv8/11 DFL head trimming, INT8 calibration, and Transformer FP16 overflow checks.
- **Turnkey Solutions**: Run `npx @seeed-studio/solution-cli` to deploy validated RK3576/RK3588 stacks (`edge_security`, `fall_detection`, `conversational_voice_ai`, `multi_protocol_gateway`).

---

## Repository Structure

```text
pi-to-rk-migration-kit/
├── README.md
├── RESULTS.md                       # Consolidated benchmark & BOM results
├── assets/                          # Charts and animated GIFs
├── benchmarks/
│   ├── video-decode/                # Reproducible H.264 decode scripts + raw JSONs
│   ├── voice-concurrency/           # Upcoming: EN multi-stream voice & HA Assist
│   └── thermal-72h/                 # Upcoming: 72h fanless thermal stress tests
└── migration/
    ├── docker-compose.rk.yml
    ├── gstreamer-cheatsheet.md
    └── onnx-to-rknn/README.md
```
