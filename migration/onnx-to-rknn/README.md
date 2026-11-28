# ONNX to RKNN Migration Checklist

1. **Trim DFL post-processing heads** when exporting YOLOv8 / YOLO11 detection or pose models to ONNX so `rknn-toolkit2` INT8 quantization runs cleanly on NPU without CPU fallback.
2. **Use `reComputer AI Lab`** pre-built Docker containers for `rknn-toolkit2` and `RKLLM` conversion on x86_64 hosts.
3. **Provide 50–200 representative field frames** for INT8 calibration.
4. **Validate Transformer / ASR models on target hardware**: Models like SenseVoice or Paraformer can hit FP16 operator overflow on specific layers and may require graph adjustments or mixed quantization.
5. **No 16 KB page-size workarounds needed**: RK3576/RK3588 run `PAGESIZE=4096` natively (unlike Pi 5 `PAGESIZE=16384` requiring `force_desc_page_size=4096` for Hailo DMA).
