# GStreamer & Video Pipeline Migration Cheatsheet (Pi 5 → RK3576 / RK3588)

| Task | Raspberry Pi 5 (CPU / SW) | Rockchip RK3576 / RK3588 (MPP HW) |
|---|---|---|
| **H.264 Decode** | `avdec_h264` | `mppvideodec` |
| **H.265 Decode** | `v4l2slh265dec` (single-process exclusive `/dev/video19`) | `mppvideodec` (multi-stream concurrent) |
| **H.264 Encode** | `x264enc` (CPU only, no HW encoder) | `mpph264enc` |
| **H.265 Encode** | `x265enc` (CPU only) | `mpph265enc` |

## Example GStreamer RTSP Decode Pipeline

Before (Pi 5):
```bash
gst-launch-1.0 rtspsrc location=rtsp://cam/stream ! rtph264depay ! h264parse ! avdec_h264 ! videoconvert ! fakesink
```

After (RK3576 / RK3588):
```bash
gst-launch-1.0 rtspsrc location=rtsp://cam/stream ! rtph264depay ! h264parse ! mppvideodec ! videoconvert ! fakesink
```

Always verify `/dev/mpp_service` and `/dev/rga` are mounted in Docker and log the negotiated decoder element at startup so pipelines do not silently fall back to `avdec_h264`.
