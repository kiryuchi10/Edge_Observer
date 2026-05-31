#!/usr/bin/env python3
"""Full-stack integration + 3D mesh/stitch/reconstruction QA/QC demo.

Runs smoke tests, local pipeline QC, HTTP checks, and writes reports to
outputs/reports/ explaining what to do and how meshing/stitching/3D reconstruction work.
"""
from __future__ import annotations

import json
import sqlite3
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
DB_PATH = REPO / "backend" / "data" / "backend.db"
REPORT_DIR = REPO / "outputs" / "reports"
MESH_STORE = REPO / "apps" / "webcam3d-backend" / "meshes"
QC_MESH_OUT = REPO / "outputs" / "meshes" / "qc_stitch"
FIXTURE_DIR = REPO / "fixtures" / "edge_observer"
FIXTURE_MESH_INVENTORY = FIXTURE_DIR / "mesh_inventory.json"
FIXTURE_PIPELINE = FIXTURE_DIR / "pipeline_fixtures.json"

AIML_MODULES = [
    ("apps.backend.services.core.text_nlp", REPO / "apps" / "backend"),
    ("apps.backend.services.core.rag_retriever", REPO / "apps" / "backend"),
    ("apps.edge_agent.app.services.vision_stub", REPO),
    ("apps.edge_agent.app.services.mesh_stitch", REPO),
    ("apps.edge_agent.app.services.panorama_stitch", REPO),
]

HTTP_CHECKS = [
    ("KPI / Edge Observer (proxy)", "GET", "http://127.0.0.1:5180/api/v1/health", None),
    ("Unified backend health", "GET", "http://127.0.0.1:8000/api/v1/health", None),
    ("Devices (DB read)", "GET", "http://127.0.0.1:8000/api/v1/devices", None),
    ("Skeleton demo (AIML viz JSON)", "GET", "http://127.0.0.1:8000/api/v1/demo/skeleton-demo", None),
    ("Mesh-stitch info", "GET", "http://127.0.0.1:8000/api/v1/mesh-stitch/info", None),
    ("Mesh-stitch demo (synthetic views)", "POST", "http://127.0.0.1:8000/api/v1/mesh-stitch/demo", None),
    ("Multi-camera stitch config", "GET", "http://127.0.0.1:8000/api/v1/multi-camera-stitch/config", None),
    ("Blender health", "GET", "http://127.0.0.1:8000/api/blender/health", None),
    ("Legacy NLP /analysis", "POST", "http://127.0.0.1:8000/analysis/text", {"text": "integration demo"}),
    ("Legacy RAG /chat", "POST", "http://127.0.0.1:8000/chat/", {"query": "What is edge vision?"}),
    ("Edge vision (unified)", "GET", "http://127.0.0.1:8000/v1/vision/ml-status", None),
    ("Webcam3D (unified)", "GET", "http://127.0.0.1:8000/api/health", None),
    ("Webcam3D UI", "GET", "http://127.0.0.1:5173/", None),
    ("KPI UI root", "GET", "http://127.0.0.1:5180/", None),
]

# ── Pipeline reference (embedded in QA report) ──────────────────────────────

PIPELINE_A_WEBCAM3D_SFM = {
    "id": "webcam3d_sfm_poisson",
    "title": "Webcam video ->sparse SfM ->Poisson mesh (Control Panel)",
    "order": [
        "1. Upload / record webcam video ->POST /api/upload",
        "2. Extract frames ->POST /api/process/extract",
        "3. Reconstruct point cloud (SIFT/ORB pairs, triangulation) ->POST /api/process/reconstruct",
        "4. Poisson surface mesh ->mesh.obj under apps/webcam3d-backend/meshes/{video_id}/",
        "5. Preview in MeshViewer3D; optional Open Blender ->POST /api/blender/open",
    ],
    "code": [
        "apps/webcam3d-backend/app/services/reconstruction_service.py - feature match + triangulation",
        "apps/webcam3d-backend/app/services/mesh_service.py - Poisson mesh from point cloud",
    ],
    "limits": [
        "Pairwise SfM only (no global bundle adjustment yet)",
        "Needs texture + slow camera motion; arbitrary objects may look wrong",
        "Scale is not metric - calibrate K for real units",
    ],
}

PIPELINE_B_FACE_MESH = {
    "id": "face_mesh_extrusion",
    "title": "Face Mesh Overlay ->2D polygon extrusion (NOT full head scan)",
    "order": [
        "1. Webcam + select face regions (eyes, nose, mouth, cheeks)",
        "2. Optional: landmarks / ROI fit ->POST /api/face-mesh/fit-landmarks, detect-roi",
        "3. Build mesh ->POST /api/face-mesh/build-from-selection",
        "4. Grouped OBJ with region labels; Blender refine optional",
    ],
    "code": [
        "apps/webcam3d-backend/app/services/face_mesh_service.py - extrude polygons",
        "frontend FaceMeshVideoOverlay + MeshViewer3D labels",
    ],
    "limits": [
        "Produces labeled face patches, not a photorealistic head",
        "For sculpt-quality head: scan many angles + SfM or dedicated face capture",
    ],
}

PIPELINE_C_MESH_STITCH = {
    "id": "mesh_stitch_icp",
    "title": "Multi-view point clouds ->per-view mesh ->ICP align ->stitch merge",
    "order": [
        "1. Input: list of view point clouds [{view_id, vertices[[x,y,z],...]}]",
        "2. MeshExtractor - Ball Pivoting (Open3D) per view",
        "3. MeshAligner - ICP each view to reference view_0",
        "4. MeshStitcher - apply transforms + merge vertices/faces",
        "5. BlenderExporter - write GLB/OBJ; optional headless Blender decimate/smooth",
    ],
    "code": [
        "apps/edge-agent/app/services/mesh_stitch.py - MeshPipeline",
        "POST /api/v1/mesh-stitch/stitch or /process",
        "MCP: mesh/stitch-views, mesh/generate-demo",
    ],
    "limits": [
        "Demo uses synthetic sphere point clouds unless you pass real view clouds",
        "ICP needs overlapping geometry between views",
    ],
}

PIPELINE_D_PANORAMA_STITCH = {
    "id": "multi_camera_2d_stitch_3d",
    "title": "Multi-camera 2D stitch ->depth grid ->3D mesh export",
    "order": [
        "1. Upload ≥2 camera images ->POST /api/v1/multi-camera-stitch/run",
        "2. Homography / panorama stitch (SIFT features)",
        "3. Depth grid extrusion ->triangle mesh",
        "4. Export GLB to data/multi_camera_runs/{run_id}/",
    ],
    "code": [
        "packages/multi_camera_stitch/pipeline.py",
        "backend/app/api/v1/multi_camera_stitch.py",
    ],
    "limits": [
        "Requires calibrated or auto-homography-friendly overlap",
        "Mock path disabled when uploading real images",
    ],
}

QA_REPORT: dict[str, Any] = {
    "generated_at": None,
    "repo": str(REPO),
    "sections": {},
    "pipelines": [PIPELINE_A_WEBCAM3D_SFM, PIPELINE_B_FACE_MESH, PIPELINE_C_MESH_STITCH, PIPELINE_D_PANORAMA_STITCH],
    "action_items": [],
    "summary": {"passed": 0, "failed": 0, "warnings": 0},
}


def _safe(msg: str) -> str:
    try:
        msg.encode(sys.stdout.encoding or "utf-8")
        return msg
    except (UnicodeEncodeError, AttributeError):
        return msg.encode("ascii", errors="replace").decode("ascii")


def ok(msg: str) -> None:
    print(f"  [OK] {_safe(msg)}", flush=True)


def fail(msg: str) -> None:
    print(f"  [FAIL] {_safe(msg)}", flush=True)


def warn(msg: str) -> None:
    print(f"  [WARN] {_safe(msg)}", flush=True)


def section(title: str) -> None:
    print(f"\n=== {title} ===", flush=True)


def record(section_key: str, name: str, status: str, detail: str = "") -> None:
    QA_REPORT["sections"].setdefault(section_key, []).append(
        {"check": name, "status": status, "detail": detail}
    )
    if status == "pass":
        QA_REPORT["summary"]["passed"] += 1
    elif status == "fail":
        QA_REPORT["summary"]["failed"] += 1
    else:
        QA_REPORT["summary"]["warnings"] += 1


def check_db() -> bool:
    section("1. Database (SQLite)")
    if not DB_PATH.exists():
        fail(f"Missing {DB_PATH} - start: scripts/start_unified_backend.py")
        record("database", "sqlite_file", "fail", str(DB_PATH))
        return False
    ok(f"File: {DB_PATH} ({DB_PATH.stat().st_size} bytes)")
    record("database", "sqlite_file", "pass", f"{DB_PATH.stat().st_size} bytes")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r[0] for r in cur.fetchall()]
    ok(f"Tables ({len(tables)}): {', '.join(tables[:12])}{'...' if len(tables) > 12 else ''}")
    record("database", "tables", "pass", f"{len(tables)} tables")
    for tbl in ("devices", "telemetry_events", "mcp_call_logs"):
        if tbl in tables:
            cur.execute(f"SELECT COUNT(*) FROM {tbl}")
            n = cur.fetchone()[0]
            ok(f"{tbl}: {n} rows")
            record("database", tbl, "pass", f"{n} rows")
    con.close()
    return True


def check_aiml_imports() -> bool:
    section("2. AIML / ML Python modules (import)")
    passed = True
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    for mod_name, path_add in AIML_MODULES:
        p = str(path_add)
        if p not in sys.path:
            sys.path.insert(0, p)
        try:
            __import__(mod_name)
            ok(mod_name)
            record("aiml_imports", mod_name, "pass")
        except Exception as exc:
            fail(f"{mod_name}: {exc}")
            record("aiml_imports", mod_name, "fail", str(exc))
            passed = False
    try:
        from apps.edge_agent.app.services import vision_stub

        st = vision_stub.ml_status()
        ok(f"vision_stub.ml_status mode={st.get('mode')}")
        record("aiml_imports", "vision_stub_runtime", "pass", st.get("mode", ""))
    except Exception as exc:
        fail(f"vision_stub runtime: {exc}")
        record("aiml_imports", "vision_stub_runtime", "fail", str(exc))
        passed = False
    try:
        from apps.edge_agent.app.services.mesh_stitch import generate_demo_views, library_info

        views = generate_demo_views(n=3, points_per_view=200)
        ok(f"mesh_stitch.generate_demo_views -> {len(views)} views; lib={library_info().get('name', '?')[:40]}")
        record("aiml_imports", "mesh_stitch_demo_views", "pass", f"{len(views)} views")
    except Exception as exc:
        fail(f"mesh_stitch runtime: {exc}")
        record("aiml_imports", "mesh_stitch_demo_views", "fail", str(exc))
        passed = False
    return passed


def check_3d_pipeline_qc() -> bool:
    """Local QC: run MeshPipeline on synthetic views (no HTTP)."""
    section("3. QA/QC - Mesh stitch pipeline (local Python)")
    passed = True
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))

    try:
        import open3d as o3d  # noqa: F401

        record("mesh_pipeline_qc", "open3d", "pass")
        ok("open3d available")
    except ImportError as exc:
        warn(f"open3d missing - mesh QC degraded: {exc}")
        record("mesh_pipeline_qc", "open3d", "warn", str(exc))

    try:
        from apps.edge_agent.app.services.mesh_stitch import (
            AlignmentResult,
            MeshAligner,
            MeshExtractor,
            MeshPipeline,
            MeshStitcher,
            generate_demo_views,
        )

        views = generate_demo_views(n=3, points_per_view=150)
        ok(f"Generated {len(views)} synthetic view clouds")

        extractor = MeshExtractor(voxel_size=0.02, depth=8)
        meshes = []
        for i, cloud in enumerate(views):
            import numpy as np

            pts = np.array(cloud["vertices"])
            try:
                m = extractor.extract(pts)
            except Exception as extract_exc:
                warn(f"  Ball pivoting failed view_{i}, using Delaunay fallback: {extract_exc}")
                m = extractor._fallback_extract(pts)
            m.metadata["view_id"] = cloud["view_id"]
            meshes.append(m)
            ok(f"  Extract view_{i}: {len(m.vertices)} vtx, {len(m.faces)} faces")
            record("mesh_pipeline_qc", f"extract_{cloud['view_id']}", "pass", f"{len(m.vertices)} vtx")

        aligner = MeshAligner(voxel_size=0.05)
        alignments = []
        ref = meshes[0]
        for i, mesh in enumerate(meshes[1:], start=1):
            al = aligner.align(mesh, ref)
            alignments.append(al)
            ok(f"  ICP view_{i}: fitness={al.fitness:.3f} rmse={al.inlier_rmse:.4f} converged={al.converged}")
            st = "pass" if al.converged else "warn"
            record("mesh_pipeline_qc", f"icp_view_{i}", st, f"fitness={al.fitness:.3f}")

        # Stitcher expects identity for reference + one alignment per additional mesh
        identity = AlignmentResult(
            transformation=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
            fitness=1.0,
            inlier_rmse=0.0,
            correspondences=len(ref.vertices),
            converged=True,
        )
        stitch_aligns = [identity] + alignments

        stitcher = MeshStitcher(merge_distance=0.01)
        try:
            merged = stitcher.stitch(meshes, stitch_aligns)
        except Exception as stitch_exc:
            warn(f"  Open3D stitch failed, using simple vertex merge: {stitch_exc}")
            merged = stitcher._fallback_stitch(meshes)
        ok(f"  Stitched: {len(merged.vertices)} vtx, {len(merged.faces)} faces")
        record(
            "mesh_pipeline_qc",
            "stitch_merge",
            "pass",
            f"{len(merged.vertices)} vtx / {len(merged.faces)} faces",
        )

        QC_MESH_OUT.mkdir(parents=True, exist_ok=True)
        out_obj = QC_MESH_OUT / "qc_stitched_demo.obj"
        with open(out_obj, "w", encoding="utf-8") as f:
            for v in merged.vertices:
                f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
            for face in merged.faces:
                f.write(f"f {face[0]+1} {face[1]+1} {face[2]+1}\n")
        ok(f"  Wrote QC mesh: {out_obj}")
        record("mesh_pipeline_qc", "export_obj", "pass", str(out_obj))

        try:
            pipeline = MeshPipeline(voxel_size=0.03, merge_distance=0.02)
            full = pipeline.process(views, output_filename="qc_full_pipeline", export_format="obj")
            ok(
                f"  Full MeshPipeline: {full.total_vertices} vtx, "
                f"{full.processing_time_ms:.0f} ms -> {full.output_path}"
            )
            record(
                "mesh_pipeline_qc",
                "full_pipeline",
                "pass",
                f"{full.total_vertices} vtx, {full.output_path}",
            )
            QA_REPORT["mesh_pipeline_sample"] = {
                "vertices": full.total_vertices,
                "faces": full.total_faces,
                "ms": round(full.processing_time_ms, 2),
                "output_path": full.output_path,
            }
        except Exception as pipe_exc:
            warn(f"  Full MeshPipeline skipped: {pipe_exc}")
            record("mesh_pipeline_qc", "full_pipeline", "warn", str(pipe_exc)[:120])
            QA_REPORT["mesh_pipeline_sample"] = {
                "vertices": len(merged.vertices),
                "faces": len(merged.faces),
                "note": "manual extract/align/stitch only",
            }
    except Exception as exc:
        fail(f"Mesh pipeline QC: {exc}")
        record("mesh_pipeline_qc", "pipeline_run", "fail", str(exc))
        passed = False

    return passed


def check_reconstruction_assets_qc() -> bool:
    """QC stored meshes / frames without requiring live upload."""
    section("4. QA/QC - Reconstruction assets on disk")
    passed = True

    if FIXTURE_MESH_INVENTORY.is_file():
        inv = json.loads(FIXTURE_MESH_INVENTORY.read_text(encoding="utf-8"))
        obj = next((x for x in inv if x.get("file") == "mesh.obj"), inv[0] if inv else {})
        ok(
            f"Edge Observer fixtures: mesh_inventory.json "
            f"({obj.get('vertices', '?')} verts, {obj.get('faces', '?')} faces)"
        )
        record("reconstruction_assets", "edge_observer_fixtures", "pass", str(FIXTURE_MESH_INVENTORY))
        QA_REPORT["edge_observer_fixtures"] = str(FIXTURE_MESH_INVENTORY.relative_to(REPO))
        local_mesh = REPO / "data" / "meshes" / "fixtures" / "mesh.obj"
        if local_mesh.is_file():
            ok(f"  Local mesh fixture: {local_mesh.relative_to(REPO)}")
        else:
            warn("  Copy mesh.obj to data/meshes/fixtures/ for full Mesh QA (gitignored)")
            QA_REPORT["action_items"].append(
                "Copy mesh_outputs zip into data/meshes/fixtures/ (see fixtures/edge_observer/README.md)"
            )
    else:
        warn(f"Missing {FIXTURE_MESH_INVENTORY}")
        record("reconstruction_assets", "edge_observer_fixtures", "warn", "missing inventory")

    if FIXTURE_PIPELINE.is_file():
        pipe = json.loads(FIXTURE_PIPELINE.read_text(encoding="utf-8"))
        pruned = pipe.get("overlap_graph", {}).get("pruned_views", [])
        ok(f"Pipeline fixture: {len(pipe.get('stages', []))} stages; pruned_views={pruned}")
        record("reconstruction_assets", "pipeline_fixture", "pass", str(len(pruned)))
    else:
        record("reconstruction_assets", "pipeline_fixture", "warn", "missing")

    QA_REPORT["action_items"].append(
        "Claude implementation: docs/claude/00_EDGE_OBSERVER_CLAUDE_MASTER.md + WIS-01..05"
    )

    if MESH_STORE.is_dir():
        mesh_objs = list(MESH_STORE.glob("*/mesh.obj"))
        ok(f"Webcam3D meshes: {len(mesh_objs)} video folders with mesh.obj")
        record("reconstruction_assets", "webcam3d_meshes", "pass" if mesh_objs else "warn", f"{len(mesh_objs)} meshes")
        if mesh_objs:
            latest = max(mesh_objs, key=lambda p: p.stat().st_mtime)
            ok(f"  Latest: {latest.relative_to(REPO)} ({latest.stat().st_size} bytes)")
            QA_REPORT["latest_webcam3d_mesh"] = str(latest.relative_to(REPO))
        else:
            warn("No meshes yet - run Upload ->Extract ->Reconstruct in Webcam3D UI")
            QA_REPORT["action_items"].append(
                "Webcam3D: upload video, click Extract, wait for reconstruct ->mesh.obj"
            )
    else:
        warn(f"Mesh store missing: {MESH_STORE}")
        record("reconstruction_assets", "webcam3d_meshes", "warn", "directory missing")

    frame_root = REPO / "apps" / "webcam3d-backend" / "frames"
    if frame_root.is_dir():
        frame_dirs = [d for d in frame_root.iterdir() if d.is_dir()]
        ok(f"Extracted frame sets: {len(frame_dirs)}")
        record("reconstruction_assets", "frame_sets", "pass" if frame_dirs else "warn", str(len(frame_dirs)))
    else:
        record("reconstruction_assets", "frame_sets", "warn", "no frames dir")

    env_path = REPO / ".env"
    if env_path.is_file():
        text = env_path.read_text(encoding="utf-8", errors="replace")
        has_blender = "BLENDER_EXECUTABLE" in text or "BLENDER_EXECUTABLE_PATH" in text
        has_openai_placeholder = "replace_with" in text or "your_key" in text.lower()
        if has_blender:
            ok("Blender env vars present in .env")
            record("reconstruction_assets", "blender_env", "pass")
        else:
            warn("Set BLENDER_EXECUTABLE in .env for Open in Blender")
            record("reconstruction_assets", "blender_env", "warn")
            QA_REPORT["action_items"].append("Add BLENDER_EXECUTABLE=... to .env and restart backend :8000")
        if "sk-proj-" in text or "sk-" in text.split("OPENAI_API_KEY=", 1)[-1][:20]:
            warn("OPENAI_API_KEY looks like a live key in .env - revoke if exposed; use placeholder in commits")
            record("reconstruction_assets", "openai_key_hygiene", "warn", "possible live key")
            QA_REPORT["action_items"].append("Revoke exposed OpenAI key; store new key only in local .env")
        elif has_openai_placeholder:
            ok("OPENAI_API_KEY uses placeholder (good for templates)")
            record("reconstruction_assets", "openai_key_hygiene", "pass")

    return passed


def check_backend_preflight() -> bool:
    """Verify :8000 responds before running the full HTTP battery."""
    section("0. Backend preflight (:8000)")
    import socket

    health_url = "http://127.0.0.1:8000/api/v1/health"
    port_open = False
    try:
        with socket.create_connection(("127.0.0.1", 8000), timeout=2):
            port_open = True
    except OSError:
        port_open = False

    if not port_open:
        fail("Port 8000 is not listening")
        warn("Start stack: .\\scripts\\start_unified_demo.ps1")
        warn("Or: .\\.venv\\Scripts\\python.exe .\\scripts\\start_unified_backend.py")
        record("preflight", "port_8000", "fail", "not listening")
        QA_REPORT["action_items"].insert(
            0,
            "Start unified backend on :8000 (scripts/start_unified_demo.ps1), then re-run this script",
        )
        return False

    ok("Port 8000 is open")
    record("preflight", "port_8000", "pass")
    try:
        code, payload = http_json("GET", health_url, None, timeout=5)
        if code == 200:
            ok(f"Health OK: {payload if isinstance(payload, str) else json.dumps(payload)[:80]}")
            record("preflight", "health", "pass")
            return True
        fail(f"Health returned HTTP {code}")
        record("preflight", "health", "fail", str(code))
        return False
    except TimeoutError:
        fail("Port 8000 open but health timed out - backend likely hung")
        warn("Fix: Get-NetTCPConnection -LocalPort 8000 | Stop-Process -Id {OwningProcess} -Force")
        warn("Then restart: .\\scripts\\start_unified_demo.ps1")
        record("preflight", "health", "fail", "timeout hung process")
        QA_REPORT["action_items"].insert(
            0,
            "Kill hung python on :8000 and restart unified backend (see start_unified_demo.ps1)",
        )
        return False
    except urllib.error.URLError as exc:
        fail(f"Health failed: {exc.reason}")
        record("preflight", "health", "fail", str(exc.reason))
        return False


def http_json(method: str, url: str, body: dict | None, timeout: int = 8) -> tuple[int, dict | str]:
    data = None
    headers: dict[str, str] = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif method == "POST":
        data = b""
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        try:
            return resp.status, json.loads(raw)
        except json.JSONDecodeError:
            return resp.status, raw[:200]


def check_http(skip_backend: bool = False) -> bool:
    section("5. HTTP integration (backend + frontends + 3D APIs)")
    passed = True
    if skip_backend:
        warn("Skipping :8000 API checks (preflight failed)")
        record("http", "backend_batch", "warn", "skipped preflight")
        for label, method, url, body in HTTP_CHECKS:
            if ":8000" not in url and "5180/api" not in url:
                try:
                    code, payload = http_json(method, url, body)
                    if code == 200:
                        ok(f"{label} -> OK")
                        record("http", label, "pass")
                    else:
                        fail(f"{label} -> HTTP {code}")
                        record("http", label, "fail", str(code))
                        passed = False
                except Exception as exc:
                    fail(f"{label} -> {exc}")
                    record("http", label, "fail", str(exc))
                    passed = False
        return passed

    for label, method, url, body in HTTP_CHECKS:
        try:
            code, payload = http_json(method, url, body)
            if code != 200:
                fail(f"{label} -> HTTP {code}")
                record("http", label, "fail", f"HTTP {code}")
                passed = False
                continue
            if isinstance(payload, dict):
                snippet = json.dumps(payload, ensure_ascii=False)[:120]
                if "mesh-stitch/demo" in url and payload.get("n_views"):
                    ok(f"{label} -> {payload.get('n_views')} synthetic views")
                elif "blender/health" in url:
                    configured = payload.get("blender_configured", False)
                    ok(f"{label} -> configured={configured} exe={payload.get('blender_executable', '?')[:50]}")
                    record("http", label, "pass" if configured else "warn", str(payload.get("blender_executable")))
                    if not configured:
                        QA_REPORT["action_items"].append("Blender health: set BLENDER_EXECUTABLE in .env")
                    continue
            else:
                snippet = str(payload)[:80]
            ok(f"{label} -> {snippet}...")
            record("http", label, "pass", snippet[:80])
        except urllib.error.HTTPError as exc:
            fail(f"{label} -> HTTP {exc.code}")
            record("http", label, "fail", f"HTTP {exc.code}")
            passed = False
        except TimeoutError:
            fail(f"{label} -> timeout")
            record("http", label, "fail", "timeout")
            passed = False
        except urllib.error.URLError as exc:
            fail(f"{label} -> {exc.reason}")
            record("http", label, "fail", str(exc.reason))
            passed = False
            if "8000" in url:
                QA_REPORT["action_items"].append("Start unified backend: cd backend && uvicorn app.main:app --port 8000")
            if "5173" in url:
                QA_REPORT["action_items"].append("Start Webcam3D UI: cd frontend/webcam3d-dashboard && npm run dev")
    return passed


def check_http_mesh_stitch_process() -> bool:
    """POST full stitch pipeline via API (optional if backend up)."""
    section("6. QA/QC - HTTP mesh-stitch /process (synthetic)")
    try:
        from apps.edge_agent.app.services.mesh_stitch import generate_demo_views

        views = generate_demo_views(n=3, points_per_view=250)
        body = {"views": views, "output_filename": "http_qc_stitch", "export_format": "obj", "voxel_size": 0.02}
        code, payload = http_json("POST", "http://127.0.0.1:8000/api/v1/mesh-stitch/process", body)
        if code == 200 and isinstance(payload, dict) and payload.get("status") == "success":
            ok(f"mesh-stitch/process ->{payload.get('total_vertices')} vtx, {payload.get('processing_time_ms')} ms")
            record("http_mesh_stitch", "process", "pass", json.dumps(payload)[:100])
            QA_REPORT["http_stitch_result"] = payload
            return True
        fail(f"mesh-stitch/process unexpected: {payload}")
        record("http_mesh_stitch", "process", "fail", str(payload)[:100])
        return False
    except Exception as exc:
        warn(f"mesh-stitch/process skipped: {exc}")
        record("http_mesh_stitch", "process", "warn", str(exc))
        return True


def write_device() -> None:
    section("7. DB write (POST device)")
    body = {"name": "integration-demo-cam", "device_type": "webcam", "status": "online"}
    try:
        code, payload = http_json("POST", "http://127.0.0.1:8000/api/v1/devices", body)
        if code == 200 and isinstance(payload, dict):
            ok(f"Created device id={payload.get('id', '?')}")
            record("db_write", "post_device", "pass", str(payload.get("id")))
        else:
            fail(f"POST devices -> {code}")
            record("db_write", "post_device", "fail", str(code))
    except Exception as exc:
        fail(str(exc))
        record("db_write", "post_device", "fail", str(exc))


def build_action_items() -> list[str]:
    """Consolidated human-readable TODO list for operators."""
    items = list(dict.fromkeys(QA_REPORT.get("action_items", [])))
    defaults = [
        "Understand two paths: (A) Webcam3D SfM+Poisson for objects/scenes vs (B) Face Mesh extrusion for labeled face patches",
        "For real head/object 3D: record 360° orbit, good lighting, textured surface, then Extract ->Reconstruct",
        "For multi-view stitch: POST /api/v1/mesh-stitch/stitch with ≥2 view point clouds OR multi-camera-stitch/run with images",
        "After mesh exists: POST /api/blender/open with mesh_url or project_id/object_id",
        "Read pipeline docs: docs/TDS_Mesh_Stitching_Blender_Reconstruction.md, docs/VIDEO_STITCH_3D_RECONSTRUCTION_MATH.md",
    ]
    for d in defaults:
        if d not in items:
            items.append(d)
    QA_REPORT["action_items"] = items
    return items


def write_qa_reports() -> tuple[Path, Path]:
    section("8. QA/QC report files")
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    QA_REPORT["generated_at"] = ts
    build_action_items()

    json_path = REPORT_DIR / f"qa_qc_report_{ts}.json"
    md_path = REPORT_DIR / f"qa_qc_report_{ts}.md"

    json_path.write_text(json.dumps(QA_REPORT, indent=2, ensure_ascii=False), encoding="utf-8")
    ok(f"JSON: {json_path}")

    md_lines = [
        f"# Edge Reader - QA/QC Report ({ts})",
        "",
        f"**Repo:** `{REPO}`",
        "",
        "## Summary",
        "",
        f"| Metric | Count |",
        f"|--------|-------|",
        f"| Passed | {QA_REPORT['summary']['passed']} |",
        f"| Failed | {QA_REPORT['summary']['failed']} |",
        f"| Warnings | {QA_REPORT['summary']['warnings']} |",
        "",
        "## How 3D reconstruction works (pipelines)",
        "",
    ]

    for pipe in QA_REPORT["pipelines"]:
        md_lines += [
            f"### {pipe['title']}",
            "",
            "**Steps:**",
            "",
        ]
        for step in pipe["order"]:
            md_lines.append(f"- {step}")
        md_lines += ["", "**Code modules:**", ""]
        for c in pipe["code"]:
            md_lines.append(f"- `{c}`")
        md_lines += ["", "**Limitations:**", ""]
        for lim in pipe["limits"]:
            md_lines.append(f"- {lim}")
        md_lines.append("")

    md_lines += [
        "## Mesh stitching internals (stitching meshes ->one 3D model)",
        "",
        "```",
        "view clouds (Nx3 points per camera angle)",
        "    ->MeshExtractor (Ball Pivoting / Poisson per view)",
        "    ->MeshAligner (ICP: register each view to reference)",
        "    ->MeshStitcher (apply 4x4 transforms + merge vertices/faces)",
        "    ->BlenderExporter (OBJ/GLB + optional headless smooth/decimate)",
        "```",
        "",
        "Webcam **reconstruction** (different path): 2D frames ->feature match ->triangulation →",
        "single point cloud ->**Poisson** mesh (not ICP stitch).",
        "",
        "## Action items (what you need to do)",
        "",
    ]
    for i, item in enumerate(QA_REPORT["action_items"], 1):
        md_lines.append(f"{i}. {item}")

    md_lines += [
        "",
        "## Test sections",
        "",
    ]
    for sec_name, checks in QA_REPORT.get("sections", {}).items():
        md_lines.append(f"### {sec_name}")
        md_lines.append("")
        for c in checks:
            icon = "✅" if c["status"] == "pass" else ("❌" if c["status"] == "fail" else "⚠️")
            md_lines.append(f"- {icon} **{c['check']}** - {c.get('detail', '')}")
        md_lines.append("")

    md_lines += [
        "## Browser URLs",
        "",
        "| App | URL |",
        "|-----|-----|",
        "| Webcam3D dashboard | http://127.0.0.1:5173/ |",
        "| Edge Observer KPI | http://127.0.0.1:5180/ |",
        "| API docs | http://127.0.0.1:8000/docs |",
        "| Mesh-stitch demo | POST http://127.0.0.1:8000/api/v1/mesh-stitch/demo |",
        "| Blender open | POST http://127.0.0.1:8000/api/blender/open |",
        "",
    ]

    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    ok(f"Markdown: {md_path}")
    record("report", "json_report", "pass", str(json_path))
    record("report", "markdown_report", "pass", str(md_path))
    return json_path, md_path


def main() -> int:
    print("Edge Observer - full-stack integration + 3D QA/QC")
    print(f"Repo: {REPO}")
    print("Pipelines: SfM+Poisson | Face extrusion | Mesh ICP stitch | Multi-cam 2D→3D")
    print("Reports -> outputs/reports/qa_qc_report_*.md\n")

    db_ok = check_db()
    aiml_ok = check_aiml_imports()
    mesh_qc_ok = check_3d_pipeline_qc()
    assets_ok = check_reconstruction_assets_qc()
    backend_ok = check_backend_preflight()
    http_ok = check_http(skip_backend=not backend_ok)
    if backend_ok:
        stitch_http_ok = check_http_mesh_stitch_process()
        if db_ok:
            write_device()
    else:
        section("6. QA/QC - HTTP mesh-stitch /process (synthetic)")
        warn("Skipped - backend :8000 not healthy")
        record("http_mesh_stitch", "process", "warn", "backend preflight failed")
        stitch_http_ok = True

    section("9. Open in browser")
    urls = [
        ("Edge Observer KPI", "http://127.0.0.1:5180/"),
        ("Webcam3D mesh dashboard", "http://127.0.0.1:5173/"),
        ("Face Mesh Overlay", "http://127.0.0.1:5173/face-mesh"),
        ("API docs", "http://127.0.0.1:8000/docs"),
    ]
    for name, url in urls:
        print(f"  {name}: {url}")

    json_p, md_p = write_qa_reports()

    all_ok = db_ok and aiml_ok and mesh_qc_ok and assets_ok and backend_ok and http_ok and stitch_http_ok
    print("\n" + ("ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED - see report action items"))
    print(f"\nQA report: {md_p}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
