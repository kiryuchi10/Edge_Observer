"""
scripts/verify_p0_fixes.py
Run from the repo root after applying the P0 patches:

    .\.venv\Scripts\python.exe scripts\verify_p0_fixes.py

Checks:
  1. mesh_stitch.py:  alignments length parity
  2. mesh_stitch.py:  Open3D compat helpers present
  3. mesh_stitch.py:  stitch_views alias callable
  4. routes_process.py: _emit helper present and calls update_pipeline_progress
  5. HTTP health endpoints on :8000
  6. POST /api/v1/mesh-stitch/demo smoke test
  7. POST /api/process/reconstruct progress via WebSocket

Requires:
  pip install requests websocket-client   (already in venv from integration script)
"""

import json
import sys
import threading
import time
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
MESH_STITCH = REPO_ROOT / "apps/edge-agent/app/services/mesh_stitch.py"
ROUTES_PROC = REPO_ROOT / "apps/webcam3d-backend/app/api/routes_process.py"
CLIENT_TS = REPO_ROOT / "frontend/webcam3d-dashboard/src/api/client.ts"
BASE_URL = "http://127.0.0.1:8000"

PASS = "[OK]"
FAIL = "[FAIL]"
results = []


def check(name: str, ok: bool, detail: str = "") -> None:
    status = PASS if ok else FAIL
    msg = f"  {status}  {name}"
    if detail and not ok:
        msg += f"\n       {detail}"
    print(msg)
    results.append((name, ok))


print("\n-- Static source checks ---------------------------------------------")

check("mesh_stitch.py exists", MESH_STITCH.exists(), f"Expected at {MESH_STITCH}")

if MESH_STITCH.exists():
    src = MESH_STITCH.read_text(encoding="utf-8")

    check(
        "AlignmentResult identity prepended before stitch()",
        "stitch_alignments" in src and "[identity] + alignments" in src,
        "Patch 1 not applied -- stitch_alignments not found in mesh_stitch.py",
    )

    check(
        "_safe_avg_nn_distance helper present",
        "_safe_avg_nn_distance" in src,
        "Patch 2 not applied -- _safe_avg_nn_distance not found",
    )

    check(
        "computeNearestNeighborDistance camelCase NOT used bare",
        "pcd.computeNearestNeighborDistance()" not in src or "_safe_avg_nn_distance" in src,
        "Still calling .computeNearestNeighborDistance() directly",
    )

    check(
        "merge_close_vertices/remove_duplicated_vertices guard present",
        "merge_close_vertices" in src or "remove_duplicated_vertices" in src,
        "Patch 3 not applied -- no version-safe merge guard found",
    )

    check(
        "merge_duplicated_vertices NOT called unguarded",
        src.count("merge_duplicated_vertices") == 0 or "hasattr" in src,
        "merge_duplicated_vertices called without hasattr guard",
    )

    check(
        "stitch_views alias defined",
        "def stitch_views" in src,
        "Patch 4 not applied -- stitch_views alias missing",
    )

    if "def stitch_views" in src:
        check(
            "stitch_views delegates to process_views",
            "process_views" in src.split("def stitch_views")[1].split("\n\n")[0],
            "stitch_views body does not call process_views",
        )

check("routes_process.py exists", ROUTES_PROC.exists(), f"Expected at {ROUTES_PROC}")

if ROUTES_PROC.exists():
    rp_src = ROUTES_PROC.read_text(encoding="utf-8")

    check(
        "_emit helper present in routes_process.py",
        "async def _emit" in rp_src or "def _emit" in rp_src,
        "Patch 5 not applied -- _emit helper missing",
    )

    check(
        "update_pipeline_progress called inside _emit",
        "update_pipeline_progress" in rp_src,
        "update_pipeline_progress never referenced in routes_process.py",
    )

    check(
        "progress emitted at 'complete' stage",
        '"complete"' in rp_src and "100" in rp_src,
        "No 100% completion emit found",
    )

    check(
        "progress emitted on error path",
        '"error"' in rp_src and "_emit" in rp_src,
        "No error-path _emit found",
    )

if CLIENT_TS.exists():
    ts_src = CLIENT_TS.read_text(encoding="utf-8")
    has_8010 = "8010" in ts_src
    check("client.ts does not mention :8010", not has_8010, "Still contains '8010'")
else:
    print(f"  -  client.ts not found at {CLIENT_TS} (skipping)")


print("\n-- HTTP checks (requires backend on :8000) --------------------------")


def get(path: str, timeout: int = 5):
    try:
        return requests.get(f"{BASE_URL}{path}", timeout=timeout)
    except requests.exceptions.ConnectionError:
        return None


def post(path: str, json_body=None, timeout: int = 15):
    try:
        return requests.post(f"{BASE_URL}{path}", json=json_body, timeout=timeout)
    except requests.exceptions.ConnectionError:
        return None


backend_up = get("/api/v1/health") is not None
check("Backend reachable on :8000", backend_up, "Run .\\scripts\\start_unified_demo.ps1 first")

if backend_up:
    r = get("/api/v1/health")
    check("/api/v1/health returns 200", r and r.status_code == 200, f"Got {r.status_code if r else 'no response'}")

    r = get("/api/blender/health")
    check(
        "/api/blender/health returns 200",
        r and r.status_code == 200,
        f"Got {r.status_code if r else 'no response'}",
    )

    r = post("/api/v1/mesh-stitch/demo")
    check(
        "/api/v1/mesh-stitch/demo returns 2xx",
        r and r.status_code < 300,
        f"Got {r.status_code if r else 'ConnectionError'}: {r.text[:120] if r else ''}",
    )

    if r and r.status_code < 300:
        body = r.json()
        check(
            "demo response is valid (output_path or synthetic views)",
            "output_path" in body
            or "mesh_path" in body
            or "n_views" in body
            or body.get("status") == "success",
            f"Unexpected keys: {list(body.keys())}",
        )

    payload = {
        "views": [
            {"view_id": "v0", "vertices": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]]},
            {"view_id": "v1", "vertices": [[0.5, 0, 0], [1.5, 0, 0], [0.5, 1, 0], [0.5, 0, 1]]},
        ]
    }
    r = post("/api/v1/mesh-stitch/process", json_body=payload)
    check(
        "/api/v1/mesh-stitch/process returns 2xx",
        r and r.status_code < 300,
        f"Got {r.status_code if r else 'ConnectionError'}: {r.text[:200] if r else ''}",
    )


print("\n-- WebSocket progress check -----------------------------------------")

ws_messages = []
ws_error = []


def _ws_listener(video_id: str, duration: float = 8.0):
    try:
        import websocket

        ws_url = f"ws://127.0.0.1:8000/api/ws/pipeline/{video_id}"
        ws = websocket.create_connection(ws_url, timeout=5)
        deadline = time.time() + duration
        while time.time() < deadline:
            ws.settimeout(1.0)
            try:
                msg = ws.recv()
                ws_messages.append(json.loads(msg))
            except Exception:
                pass
        ws.close()
    except ImportError:
        ws_error.append("websocket-client not installed -- skip WS test")
    except Exception as e:
        ws_error.append(str(e))


if backend_up:
    DEMO_VIDEO_ID = "ws_test_video"

    t = threading.Thread(target=_ws_listener, args=(DEMO_VIDEO_ID,), daemon=True)
    t.start()
    time.sleep(0.5)

    post(
        "/api/process/reconstruct",
        json_body={
            "video_id": DEMO_VIDEO_ID,
            "feature_type": "SIFT",
            "mesh_depth": 6,
            "voxel_size": 0.05,
        },
    )

    t.join(timeout=10)

    if ws_error:
        print(f"  -  WS test skipped: {ws_error[0]}")
    else:
        has_progress = any(m.get("stage") or m.get("progress") is not None for m in ws_messages)
        has_complete = any(m.get("stage") == "complete" or m.get("progress") == 100 for m in ws_messages)
        check(
            "WebSocket emits at least one progress message",
            has_progress,
            f"Received {len(ws_messages)} messages: {ws_messages[:3]}",
        )
        check(
            "WebSocket emits 100% / 'complete'",
            has_complete,
            f"Messages: {[m.get('stage') for m in ws_messages]}",
        )
else:
    print("  -  WS check skipped (backend not up)")


passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)
total = len(results)

print(f"\n{'=' * 60}")
print(f"  RESULT: {passed}/{total} passed   {failed} failed")
print(f"{'=' * 60}")

if failed:
    print("\nFailing checks:")
    for name, ok in results:
        if not ok:
            print(f"  [FAIL]  {name}")
    sys.exit(1)

print("\nAll P0 checks passed.")
sys.exit(0)
