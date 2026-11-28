# Benchmark & BOM Results

## 1. Multi-Stream 1080p15 H.264 Decode (2026-11-28)

Test stream: 1920×1080 @ 15 FPS `libx264` MP4 (`sync=true`, 10s sampling via `gst-launch-1.0` + `fpsdisplaysink`).

![Measured H.264 Multi-Stream Decode](assets/decode-cpu-fps-comparison.png)

Raw JSON logs are stored in [`benchmarks/video-decode/results/`](benchmarks/video-decode/results/):
- [`bench_pi5_6ch.json`](benchmarks/video-decode/results/bench_pi5_6ch.json) — 50.9% avg CPU (67.3% peak), 91.3 FPS
- [`bench_rk3576_6ch.json`](benchmarks/video-decode/results/bench_rk3576_6ch.json) — 8.2% avg CPU (19.3% peak), 91.3 FPS
- [`bench_rk3588_6ch.json`](benchmarks/video-decode/results/bench_rk3588_6ch.json) — 12.1% avg CPU (21.9% peak), 91.3 FPS
- [`bench_pi5_16ch.json`](benchmarks/video-decode/results/bench_pi5_16ch.json) — 96.6% avg CPU (98.5% peak), **146.2 FPS (60.9% RT, 39% frame drop)**
- [`bench_rk3576_16ch.json`](benchmarks/video-decode/results/bench_rk3576_16ch.json) — 11.5% avg CPU (27.2% peak), **243.3 FPS (100% RT)**
- [`bench_rk3588_16ch.json`](benchmarks/video-decode/results/bench_rk3588_16ch.json) — 13.7% avg CPU (32.1% peak), **243.4 FPS (100% RT)**

---

## 1b. 4-Channel 1080p15 H.264 Decode + Re-Encode (2026-11-28)

Raspberry Pi 5 has no hardware H.264/H.265 encoder, forcing alert clip recording and annotated RTSP output onto CPU software encoding (`openh264enc` / `x264enc`). Rockchip RK3576 and RK3588 run both decode and encode in MPP hardware (`mppvideodec ! videoconvert ! mpph264enc`).

![4-Channel H.264 Decode + Re-Encode](assets/transcode-4ch-comparison.png)

| Metric (4× 1080p15 Decode + Encode) | Pi 5 (`avdec_h264` + `openh264enc`) | RK3576 (`mppvideodec` + `mpph264enc`) | RK3588 (`mppvideodec` + `mpph264enc`) |
|---|---|---|---|
| **Avg / Peak CPU** | **91.9% / 95.7%** | **16.9% / 28.3%** | **14.1% / 23.2%** |
| **Encoded Output (Target 60 FPS)** | 55.9 FPS (93.2% RT) | 59.1 FPS (98.5% RT) | 59.0 FPS (98.3% RT) |
| **Peak Temp** | 64.5°C | 45.3°C | 57.3°C |

Raw JSON logs: [`transcode_pi5_4ch.json`](benchmarks/video-decode/results/transcode_pi5_4ch.json), [`transcode_rk3576_4ch.json`](benchmarks/video-decode/results/transcode_rk3576_4ch.json), [`transcode_rk3588_4ch.json`](benchmarks/video-decode/results/transcode_rk3588_4ch.json).

---

## 2. Seeed Hardware BOM Comparison (USD, Nov 2026)

![Seeed Edge AI Hardware BOM Comparison](assets/bom-price-comparison.png)

| Tier | Raspberry Pi / Hailo SKU | List Price | Rockchip Equivalent | List Price | Savings |
|---|---|---|---|---|---|
| Entry/Mid Edge AI Box (8GB) | `reComputer AI R2130-12` | $372.9 | `reComputer RK3576-30` | **$199.0** | **-47%** |
| Multi-Stream Edge AI Box (16GB) | `reComputer AI R2140-12` | $522.5 | `reComputer RK3588-40` | **$349.0** | **-33%** |
| Industrial DIN-Rail AI Box (8GB) | `reComputer Industrial R2135-12` | $570.9 | `reComputer Industrial RK3576` | **$339.0** | **-41%** |

---

## 3. Honest Platform Boundaries

- **Single-Stream Ultra-Low-Latency (60+ FPS)**: Hailo-8 runs single-frame YOLOv8 in **7.7 ms** vs **36.2–44.5 ms** on RK3588 (`edge_security`). Keep `R2130-12` or move to Jetson Orin for high-speed single-camera sorting without multi-stream H.264 decode.
- **Standalone 7B+ Offline LLMs**: Standalone RK3588 LPDDR bandwidth caps 7B models at ~4.2 tok/s; pair with an `RM1828` PCIe accelerator (**50–61 tok/s** on `Qwen2.5-7B`) or use `reComputer J4012`.
