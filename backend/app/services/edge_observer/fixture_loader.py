"""Load Edge Observer JSON fixtures (no binary demo data)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
FIXTURE_DIR = REPO_ROOT / "fixtures" / "edge_observer"
MESH_FIXTURE_DIR = REPO_ROOT / "data" / "meshes" / "fixtures"
OUTPUT_DIR = REPO_ROOT / "outputs" / "edge_observer" / "sessions"


def load_json(name: str) -> dict[str, Any]:
    path = FIXTURE_DIR / name
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def pipeline_fixture() -> dict[str, Any]:
    return load_json("pipeline_fixtures.json")


def frame_records() -> dict[str, Any]:
    return load_json("frame_records.json")


def mesh_inventory_list() -> list[dict[str, Any]]:
    return load_json("mesh_inventory.json")


def local_mesh_path(filename: str) -> Path:
    return MESH_FIXTURE_DIR / filename


def session_dir(session_id: str) -> Path:
    d = OUTPUT_DIR / session_id
    d.mkdir(parents=True, exist_ok=True)
    return d
