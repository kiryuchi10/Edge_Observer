"""Edge device benchmark — profile each pipeline stage on RPi5."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "backend"))


def timeit(fn: Callable, n: int = 30, warmup: int = 3) -> dict:
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    avg = sum(times) / len(times)
    return {"avg": avg, "p50": times[len(times) // 2], "p95": times[int(len(times) * 0.95)], "fps": 1000 / avg}


def print_table(results: list[tuple[str, dict]]) -> None:
    print()
    print(f"{'Stage':<22} {'Avg ms':>8} {'P95 ms':>8} {'FPS cap':>8}")
    print("─" * 52)
    for label, r in results:
        print(f"{label:<22} {r['avg']:>8.1f} {r['p95']:>8.1f} {r['fps']:>8.1f}")
    total = sum(r["avg"] for _, r in results)
    print(f"{'Total (sequential)':<22} {total:>8.1f} {'':>8} {1000/total:>8.1f}")
    print()


def run_benchmarks(args: argparse.Namespace) -> None:
    results: list[tuple[str, dict]] = []
    frame_640 = np.zeros((480, 640, 3), dtype=np.uint8)

    cap = cv2.VideoCapture(args.device)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    def capture() -> bool:
        ok, _ = cap.read()
        return ok

    r = timeit(capture, n=50)
    results.append(("Frame capture", r))
    print(f"✓ Frame capture: {r['avg']:.1f}ms")

    if Path(args.ncnn_param).exists() and Path(args.ncnn_bin).exists():
        from app.pipeline.detector_ncnn import NCNNDetector

        det = NCNNDetector(args.ncnn_param, args.ncnn_bin, input_size=320, num_threads=4)
        r = timeit(lambda: det.detect(frame_640), n=args.frames)
        results.append(("NCNN YOLOv8n", r))
        print(f"✓ NCNN detect: {r['avg']:.1f}ms")
    else:
        print(f"⚠ Skipping NCNN (model not found: {args.ncnn_param})")

    try:
        from app.pipeline.reconstructor_open3d import MonocularDepthEstimator

        midas = MonocularDepthEstimator("MiDaS_small")
        r = timeit(lambda: midas.estimate(frame_640), n=20)
        results.append(("MiDaS depth", r))
        print(f"✓ MiDaS depth: {r['avg']:.1f}ms")
    except Exception as exc:
        print(f"⚠ MiDaS unavailable: {exc}")

    try:
        from app.pipeline.reconstructor_open3d import Open3DTSDFReconstructor, RGBDFrame

        recon = Open3DTSDFReconstructor(voxel_length=0.015)
        depth = np.ones((480, 640), dtype=np.float32) * 1.5
        mask = np.ones((480, 640), dtype=np.uint8)
        pose = np.eye(4, dtype=np.float64)
        f = RGBDFrame(color=frame_640, depth=depth, pose=pose, mask=mask)
        r = timeit(lambda: recon.integrate_frame(f), n=30)
        results.append(("Open3D TSDF integrate", r))
        print(f"✓ Open3D TSDF: {r['avg']:.1f}ms")
    except Exception as exc:
        print(f"⚠ Open3D unavailable: {exc}")

    def encode() -> np.ndarray:
        _, buf = cv2.imencode(".jpg", frame_640, [cv2.IMWRITE_JPEG_QUALITY, 55])
        return buf

    r = timeit(encode, n=100)
    results.append(("JPEG encode (Q55)", r))
    print(f"✓ JPEG encode: {r['avg']:.1f}ms")

    cap.release()
    print_table(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", type=int, default=0)
    parser.add_argument("--frames", type=int, default=30)
    parser.add_argument("--ncnn-param", default="ml/models/yolov8n_ncnn_opt.param")
    parser.add_argument("--ncnn-bin", default="ml/models/yolov8n_ncnn_opt.bin")
    args = parser.parse_args()
    print(f"Benchmarking device {args.device} ({args.frames} frames per test)")
    run_benchmarks(args)
