"""Export YOLOv8 to NCNN format for Raspberry Pi 5 / ARM CPU inference."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def export_onnx(model_path: str, out_dir: Path, img_size: int = 320) -> Path:
    from ultralytics import YOLO

    model = YOLO(model_path)
    onnx_path = model.export(format="onnx", imgsz=img_size, dynamic=False, simplify=True, opset=11)
    out = out_dir / Path(onnx_path).name
    Path(onnx_path).rename(out)
    print(f"ONNX exported: {out}")
    return out


def simplify_onnx(onnx_path: Path) -> Path:
    import onnx
    from onnxsim import simplify as onnx_simplify

    model = onnx.load(str(onnx_path))
    simplified, ok = onnx_simplify(model)
    assert ok, "ONNX simplification failed"
    out = onnx_path.with_stem(onnx_path.stem + "_sim")
    onnx.save(simplified, str(out))
    print(f"Simplified ONNX: {out}")
    return out


def onnx_to_ncnn(onnx_path: Path, out_dir: Path) -> tuple[Path, Path]:
    stem = onnx_path.stem
    param_path = out_dir / f"{stem}.param"
    bin_path = out_dir / f"{stem}.bin"
    result = subprocess.run(
        ["onnx2ncnn", str(onnx_path), str(param_path), str(bin_path)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"onnx2ncnn stderr: {result.stderr}", file=sys.stderr)
        raise RuntimeError("onnx2ncnn conversion failed")
    print(f"NCNN param: {param_path}")
    print(f"NCNN bin:   {bin_path}")
    return param_path, bin_path


def optimize_ncnn(param_path: Path, bin_path: Path, out_dir: Path) -> tuple[Path, Path]:
    stem = param_path.stem + "_opt"
    opt_param = out_dir / f"{stem}.param"
    opt_bin = out_dir / f"{stem}.bin"
    result = subprocess.run(
        ["ncnnoptimize", str(param_path), str(bin_path), str(opt_param), str(opt_bin), "65536"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"ncnnoptimize stderr: {result.stderr}", file=sys.stderr)
        print("Skipping optimization (non-fatal)")
        return param_path, bin_path
    print(f"Optimized NCNN param: {opt_param}")
    return opt_param, opt_bin


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="yolov8n.pt")
    parser.add_argument("--out", default="ml/models/yolov8n_ncnn")
    parser.add_argument("--size", type=int, default=320)
    parser.add_argument("--skip-optimize", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    onnx_path = export_onnx(args.model, out_dir, args.size)
    onnx_path = simplify_onnx(onnx_path)
    param, bin_ = onnx_to_ncnn(onnx_path, out_dir)
    if not args.skip_optimize:
        param, bin_ = optimize_ncnn(param, bin_, out_dir)

    print("\nEdge export complete.")
    print(f"  param: {param}")
    print(f"  bin:   {bin_}")
    print("\nDeploy to Pi and set:")
    print("  YOLO_BACKEND=ncnn")
    print(f"  NCNN_PARAM={param}")
    print(f"  NCNN_BIN={bin_}")
