#!/usr/bin/env python3
"""Full-stack integration smoke test: SQLite DB + unified API + AIML Python + frontends."""
from __future__ import annotations

import json
import sqlite3
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DB_PATH = REPO / "backend" / "data" / "backend.db"

# AIML / vision Python modules (import paths used at runtime)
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
    ("Mesh-stitch demo", "POST", "http://127.0.0.1:8000/api/v1/mesh-stitch/demo", None),
    ("Legacy NLP /analysis", "POST", "http://127.0.0.1:8000/analysis/text", {"text": "integration demo"}),
    ("Legacy RAG /chat", "POST", "http://127.0.0.1:8000/chat/", {"query": "What is edge vision?"}),
    ("Edge vision (unified)", "GET", "http://127.0.0.1:8000/v1/vision/ml-status", None),
    ("Webcam3D (unified)", "GET", "http://127.0.0.1:8000/api/health", None),
    ("Webcam3D UI", "GET", "http://127.0.0.1:5173/", None),
    ("KPI UI root", "GET", "http://127.0.0.1:5180/", None),
]


def ok(msg: str) -> None:
    print(f"  [OK] {msg}")


def fail(msg: str) -> None:
    print(f"  [FAIL] {msg}")


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def check_db() -> bool:
    section("1. Database (SQLite)")
    if not DB_PATH.exists():
        fail(f"Missing {DB_PATH} — start: scripts/start_unified_backend.py")
        return False
    ok(f"File: {DB_PATH} ({DB_PATH.stat().st_size} bytes)")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r[0] for r in cur.fetchall()]
    ok(f"Tables ({len(tables)}): {', '.join(tables[:12])}{'...' if len(tables) > 12 else ''}")
    for tbl in ("devices", "telemetry_events", "mcp_call_logs"):
        if tbl in tables:
            cur.execute(f"SELECT COUNT(*) FROM {tbl}")
            n = cur.fetchone()[0]
            ok(f"{tbl}: {n} rows")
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
        except Exception as exc:
            fail(f"{mod_name}: {exc}")
            passed = False
    # Direct stub inference (no HTTP)
    try:
        from apps.edge_agent.app.services import vision_stub

        st = vision_stub.ml_status()
        ok(f"vision_stub.ml_status mode={st.get('mode')}")
        hint = vision_stub.yolo_skeleton_hint(
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x01\x01\x01\x00\x18\xdd\x8d\xb4\x00\x00\x00\x00IEND\xaeB`\x82",
            conf=0.38,
        )
        ok(f"vision_stub.yolo_skeleton_hint joints={len(hint.get('joints', []))}")
    except Exception as exc:
        fail(f"vision_stub runtime: {exc}")
        passed = False
    try:
        from apps.edge_agent.app.services.mesh_stitch import generate_demo_views, library_info

        views = generate_demo_views(n=3, points_per_view=200)
        ok(f"mesh_stitch.generate_demo_views -> {len(views)} views; lib={library_info().get('name', '?')[:40]}")
    except Exception as exc:
        fail(f"mesh_stitch runtime: {exc}")
        passed = False
    return passed


def http_json(method: str, url: str, body: dict | None, timeout: int = 20) -> tuple[int, dict | str]:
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
            return resp.status, raw[:120]


def check_http() -> bool:
    section("3. HTTP integration (backend + frontends)")
    passed = True
    for label, method, url, body in HTTP_CHECKS:
        try:
            code, payload = http_json(method, url, body)
            if code != 200:
                fail(f"{label} -> HTTP {code}")
                passed = False
                continue
            if isinstance(payload, dict):
                snippet = json.dumps(payload, ensure_ascii=False)[:100]
            else:
                snippet = str(payload)[:80]
            ok(f"{label} -> {snippet}...")
        except urllib.error.HTTPError as exc:
            fail(f"{label} -> HTTP {exc.code}")
            passed = False
        except TimeoutError:
            fail(f"{label} -> timeout")
            passed = False
        except urllib.error.URLError as exc:
            fail(f"{label} -> {exc.reason}")
            passed = False
    return passed


def write_device() -> None:
    section("4. DB write (POST device)")
    body = {
        "name": "integration-demo-cam",
        "device_type": "webcam",
        "status": "online",
    }
    try:
        code, payload = http_json("POST", "http://127.0.0.1:8000/api/v1/devices", body)
        if code == 200 and isinstance(payload, dict):
            ok(f"Created device id={payload.get('id', '?')}")
        else:
            fail(f"POST devices -> {code}")
    except Exception as exc:
        fail(str(exc))


def main() -> int:
    print("Edge Observer - full-stack integration demo")
    print(f"Repo: {REPO}")
    db_ok = check_db()
    aiml_ok = check_aiml_imports()
    if db_ok:
        write_device()
    http_ok = check_http()
    section("5. Open in browser")
    urls = [
        ("Edge Observer KPI", "http://127.0.0.1:5180/"),
        ("Webcam vision (YOLO stub)", "http://127.0.0.1:5180/webcam-vision"),
        ("Webcam3D mesh dashboard", "http://127.0.0.1:5173/"),
        ("API docs", "http://127.0.0.1:8000/docs"),
    ]
    for name, url in urls:
        print(f"  {name}: {url}")
    all_ok = db_ok and aiml_ok and http_ok
    print("\n" + ("ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED — run start scripts above"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
