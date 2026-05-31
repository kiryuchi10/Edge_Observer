#!/usr/bin/env python3
"""
Build Claude handoff ZIP: 3D stitch + reconstruction + Blender + AIML + Docker/K8s.

Usage:
  .\\.venv\\Scripts\\python.exe scripts\\build_claude_3d_handoff_zip.py
  .\\.venv\\Scripts\\python.exe scripts\\build_claude_3d_handoff_zip.py --out C:\\Users\\user\\Downloads\\my.zip
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MAX_FILE_BYTES = 5 * 1024 * 1024

EXCLUDE_DIR_NAMES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "uploads",
    "meshes",
    "frames",
    "outputs",
    "logs",
    "papers",
    "checkpoints",
    ".idea",
    ".vscode",
}

EXCLUDE_GLOBS_SUFFIX = {
    ".pyc",
    ".pyo",
    ".webm",
    ".mp4",
    ".obj",
    ".ply",
    ".stl",
    ".glb",
    ".zip",
    ".7z",
    ".db",
    ".env",
}

# Directories copied recursively (relative to REPO)
COPY_DIRS = [
    "packages/mesh_pipeline",
    "packages/multi_camera_stitch",
    "packages/neuralrecon_aiml",
    "backend/app",
    "backend/tests",
    "apps/edge-agent/app",
    "apps/webcam3d-backend/app",
    "apps/webcam3d-mcp-server",
    "frontend/webcam3d-dashboard/src",
    "frontend/webcam3d-dashboard/package.json",
    "frontend/webcam3d-dashboard/vite.config.ts",
    "frontend/webcam3d-dashboard/tsconfig.json",
    "frontend/webcam3d-dashboard/index.html",
    "frontend/webcam3d-dashboard/tailwind.config.js",
    "frontend/webcam3d-dashboard/postcss.config.js",
    "fixtures/edge_observer",
    "docker",
    "k8s",
    "docs/claude",
    "docs/spec-packs/edge_observer_3d_reconstruction",
    "docs/architecture/drawio",
    "vendor/multi-camera-stitching/stitch",
    "vendor/multi-camera-stitching/config",
    "scripts",
]

COPY_FILES = [
    "docker-compose.yml",
    ".env.example",
    "backend/requirements.txt" if (REPO / "backend/requirements.txt").exists() else None,
    "apps/edge-agent/requirements.txt",
    "apps/webcam3d-backend/requirements.txt",
    "docs/DASHBOARD_AIML_INTEGRATION.md",
    "docs/NEURALRECON_WEBCAM3D_INTEGRATION.md",
    "docs/TDS_Mesh_Stitching_Blender_Reconstruction.md",
    "docs/VIDEO_STITCH_3D_RECONSTRUCTION_MATH.md",
    "docs/webcam3d/README.md",
    "docs/webcam3d/MULTI_CAMERA_STITCH_REAL_CONFIG.md",
    "docs/webcam3d/INTEGRATION_BLENDER_FIGMA_MCP.md",
]

README_CLAUDE = """# Edge Reader — 3D Stitch / Reconstruction / Blender — Claude Handoff Pack

Generated for continuous integration review across **backend**, **frontend**, **database**, **AIML**, **Docker**, **Kubernetes**.

## Start here (Claude)

1. Read `CLAUDE_MASTER_PROMPT.md`
2. Read `MANIFEST.json` (every file + category)
3. Read `docs/claude/00_EDGE_OBSERVER_CLAUDE_MASTER.md`
4. Pipeline map: `architecture/PIPELINE_MAP.md`

## Four 3D pipelines (do not conflate)

| ID | Name | Code entry |
|----|------|------------|
| A | Webcam SfM + Poisson | `apps/webcam3d-backend/app/services/reconstruction_service.py`, `mesh_service.py` |
| B | Face mesh extrusion | `face_mesh_service.py` |
| C | Multi-view mesh ICP stitch | `apps/edge-agent/app/services/mesh_stitch.py`, `packages/mesh_pipeline/` |
| D | Multi-camera 2D→3D | `packages/multi_camera_stitch/pipeline.py` |
| E | Edge Observer selected-object | `backend/app/api/edge_observer.py`, `packages/mesh_pipeline/atlas.py`, `dots.py` |

## Blender integration

- Unified: `backend/app/api/routes_blender.py`, `backend/app/services/blender_controller.py`
- Webcam3D headless: `apps/webcam3d-backend/app/services/blender_service.py`
- MCP: `backend/app/mcp/handlers.py` → `blender/open`, `blender/open-mesh`
- Frontend: `frontend/.../OpenInBlenderButton.tsx`, Edge Observer Blender Export page

## AIML / NeuralRecon

- `packages/neuralrecon_aiml/` — training, augmentation, gen3d, superres
- `backend/app/api/neuralrecon_webcam.py`, `neuralrecon_jobs.py`, `aiml_modules.py`
- WIS-05: `docs/claude/WIS/WIS-05_DEEP_LEARNING_RECONSTRUCTION.md`

## Database

- SQLAlchemy models: `backend/app/db/models.py`
- Runtime SQLite: `backend/data/backend.db` (not in zip — created on first run)
- Config: `.env.example` → `DATABASE_URL`

## Docker

- Root: `docker-compose.yml`
- Sub: `docker/docker-compose.yml`, `docker/Dockerfile.backend`

## Kubernetes

- `k8s/` — namespace, backend, frontend, PVC, ingress (starter templates)
- Architecture: `docs/architecture/drawio/04_cicd_k8s.mmd`

## Local run

```powershell
.\\scripts\\start_unified_demo.ps1
# UI :5173  API :8000
.\\.venv\\Scripts\\python.exe .\\scripts\\demo_fullstack_integration.py
.\\.venv\\Scripts\\python.exe .\\scripts\\verify_p0_fixes.py
```

## What's excluded from this zip

- Videos, uploads, mesh binaries (≥ local fixtures only via JSON inventory)
- node_modules, .venv, .git
- Files > 5 MiB

## Next work (WIS order)

WIS-04 overlap pruning → WIS-05 DL reconstruction → K8s GPU worker → MediaPipe face tracking
"""

CLAUDE_MASTER_PROMPT = """You are implementing Edge Reader 3D continuous pipeline integration.

## Context
This ZIP contains stitching, 3D reconstruction, dot-surface mesh smoothing, overlap pruning, and Blender export code for edge_reader.

## Your goals
1. Trace data flow: frames → segmentation → atlas stitch → dot cloud → mesh → filter → Blender
2. Wire AIML progress (NeuralRecon) into WebSocket + Edge Observer UI stages
3. Harden Docker/K8s deploy (backend :8000, dashboard :5173, PVC for meshes/DB)
4. Keep raw data append-only; metrics derived from features only

## Read order
1. MANIFEST.json
2. packages/mesh_pipeline/
3. backend/app/api/edge_observer.py
4. apps/edge-agent/app/services/mesh_stitch.py
5. frontend/webcam3d-dashboard/src/pages/EdgeObserverWorkbench.tsx
6. k8s/
7. docs/claude/WIS/

## Constraints
- No secrets in commits; use .env.example
- No binary demo data in git; fixtures/edge_observer/*.json only
- Open3D version-safe helpers in mesh_stitch.py and mesh_pipeline/filters.py

## Deliverables
- PR: WIS-04 overlap prune in production mesh_stitch
- PR: WIS-05 NeuralRecon mode in start-selected reconstruction
- PR: K8s Helm chart or Kustomize overlay
- Dashboard: support heatmap on mesh vertices (multi-view support count)
"""

PIPELINE_MAP = """# Pipeline Map

```mermaid
flowchart TB
  subgraph Frontend
    UI[webcam3d-dashboard :5173]
    EO[Edge Observer Workbench]
  end
  subgraph Backend
    API[unified FastAPI :8000]
    W3D[webcam3d routes]
    EOAPI[edge_observer API]
    MS[mesh-stitch API]
    BL[blender API]
    MCP[MCP handlers]
  end
  subgraph Pipelines
    SFM[SfM + Poisson]
    ICP[Mesh ICP stitch]
    MC[Multi-cam 2D]
    DOT[Dot surface + atlas]
  end
  subgraph ML
    NR[NeuralRecon / neucon_aiml]
  end
  subgraph Storage
    DB[(SQLite backend.db)]
    PVC[PVC meshes/sessions]
  end
  subgraph Export
    BLD[Blender GUI / headless]
  end
  UI --> API
  EO --> EOAPI
  API --> W3D --> SFM
  API --> MS --> ICP
  API --> MC
  EOAPI --> DOT
  W3D --> NR
  SFM --> PVC
  ICP --> PVC
  DOT --> PVC
  API --> BL --> BLD
  MCP --> BL
  API --> DB
```
"""


def should_skip(path: Path) -> bool:
    if path.name in EXCLUDE_DIR_NAMES:
        return True
    if any(part in EXCLUDE_DIR_NAMES for part in path.parts):
        return True
    if path.suffix.lower() in EXCLUDE_GLOBS_SUFFIX:
        return True
    if path.is_file() and path.stat().st_size > MAX_FILE_BYTES:
        return True
    return False


def copy_tree(src: Path, dst: Path, manifest: list[dict]) -> None:
    if src.is_file():
        if should_skip(src):
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        manifest.append({"path": str(dst.relative_to(dst.parents[len(dst.parents) - 1])), "bytes": src.stat().st_size})
        return
    if not src.is_dir():
        return
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIR_NAMES]
        for fname in files:
            sp = Path(root) / fname
            if should_skip(sp):
                continue
            rel = sp.relative_to(REPO)
            dp = dst / rel
            dp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, dp)


def build(out_zip: Path) -> None:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    staging = REPO / "outputs" / f"claude_handoff_{stamp}"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    manifest: list[dict] = []

    for item in COPY_DIRS:
        src = REPO / item
        if not src.exists():
            continue
        dst = staging / item
        if src.is_file():
            if not should_skip(src):
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                manifest.append({"path": item.replace("\\", "/"), "category": "code", "bytes": src.stat().st_size})
        else:
            for root, dirs, files in os.walk(src):
                dirs[:] = [d for d in dirs if d not in EXCLUDE_DIR_NAMES]
                for fname in files:
                    sp = Path(root) / fname
                    if should_skip(sp):
                        continue
                    rel = sp.relative_to(REPO).as_posix()
                    dp = staging / rel
                    dp.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(sp, dp)
                    cat = rel.split("/")[0] if "/" in rel else "code"
                    manifest.append({"path": rel, "category": cat, "bytes": sp.stat().st_size})

    for item in COPY_FILES:
        if not item:
            continue
        src = REPO / item
        if src.is_file() and not should_skip(src):
            dst = staging / item
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            manifest.append({"path": item.replace("\\", "/"), "category": "docs", "bytes": src.stat().st_size})

    (staging / "README_CLAUDE.md").write_text(README_CLAUDE, encoding="utf-8")
    (staging / "CLAUDE_MASTER_PROMPT.md").write_text(CLAUDE_MASTER_PROMPT, encoding="utf-8")
    (staging / "architecture").mkdir(exist_ok=True)
    (staging / "architecture" / "PIPELINE_MAP.md").write_text(PIPELINE_MAP, encoding="utf-8")

    manifest_doc = {
        "generated_at": stamp,
        "repo": str(REPO),
        "file_count": len(manifest),
        "total_bytes": sum(m["bytes"] for m in manifest),
        "pipelines": ["SfM+Poisson", "Face mesh", "Mesh ICP stitch", "Multi-cam 2D", "Edge Observer atlas+dot"],
        "files": sorted(manifest, key=lambda x: x["path"]),
    }
    (staging / "MANIFEST.json").write_text(json.dumps(manifest_doc, indent=2), encoding="utf-8")

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    if out_zip.exists():
        out_zip.unlink()
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(staging):
            for fname in files:
                fp = Path(root) / fname
                arc = fp.relative_to(staging).as_posix()
                zf.write(fp, arc)

    shutil.rmtree(staging)
    size_mb = out_zip.stat().st_size / (1024 * 1024)
    print(f"Created: {out_zip}")
    print(f"Files: {manifest_doc['file_count']}  Size: {size_mb:.2f} MiB")


def main() -> None:
    parser = argparse.ArgumentParser()
    default_out = Path.home() / "Downloads" / "edge_reader_3d_stitch_blender_claude_handoff.zip"
    parser.add_argument("--out", type=Path, default=default_out)
    args = parser.parse_args()
    build(args.out.resolve())


if __name__ == "__main__":
    main()
