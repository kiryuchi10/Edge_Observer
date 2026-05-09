#!/usr/bin/env python3
"""Generate KPI/shape XML documents from relational DB using Jinja2.

Usage examples:
  python scripts/generate_dashboard_docs.py list --database-url sqlite:///apps/backend-api/data/backend.db
  python scripts/generate_dashboard_docs.py render --output docs/generated/kpi_report.xml
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "apps" / "backend-api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.core.config import settings  # noqa: E402
from app.db.models import (  # noqa: E402
    CadJob,
    Command,
    Device,
    MeasurementJob,
    TelemetryEvent,
    ValidationRun,
)


def _fetch_context(db: Session, device_id: str | None, limit: int) -> dict[str, Any]:
    devices_stmt = select(Device).limit(limit)
    if device_id:
        devices_stmt = select(Device).where(Device.id == device_id).limit(1)
    devices = db.scalars(devices_stmt).all()
    device_ids = [d.id for d in devices]

    telemetry_stmt = select(TelemetryEvent).order_by(TelemetryEvent.created_at.desc()).limit(limit)
    commands_stmt = select(Command).order_by(Command.created_at.desc()).limit(limit)
    if device_ids:
        telemetry_stmt = telemetry_stmt.where(TelemetryEvent.device_id.in_(device_ids))
        commands_stmt = commands_stmt.where(Command.target_device_id.in_(device_ids))

    telemetry_events = db.scalars(telemetry_stmt).all()
    commands = db.scalars(commands_stmt).all()
    measurement_jobs = db.scalars(
        select(MeasurementJob).order_by(MeasurementJob.created_at.desc()).limit(limit)
    ).all()
    measurement_ids = [m.id for m in measurement_jobs]
    cad_stmt = select(CadJob).order_by(CadJob.created_at.desc()).limit(limit)
    if measurement_ids:
        cad_stmt = cad_stmt.where(CadJob.measurement_job_id.in_(measurement_ids))
    cad_jobs = db.scalars(cad_stmt).all()
    validation_runs = db.scalars(
        select(ValidationRun).order_by(ValidationRun.created_at.desc()).limit(limit)
    ).all()

    skeleton_hints: list[dict[str, Any]] = []
    for m in measurement_jobs:
        result_json = m.result_json if isinstance(m.result_json, dict) else {}
        joints = result_json.get("joints", [])
        if joints:
            for j in joints:
                skeleton_hints.append(
                    {
                        "source": "measurement_job",
                        "model": result_json.get("model", "unknown"),
                        "joint_id": j.get("id", "joint"),
                        "x": j.get("x", 0.0),
                        "y": j.get("y", 0.0),
                        "z": j.get("z", 0.0),
                    }
                )
        else:
            skeleton_hints.append(
                {
                    "source": "measurement_job",
                    "model": "fallback",
                    "joint_id": f"{m.id}-root",
                    "x": 0.0,
                    "y": 0.0,
                    "z": -0.4,
                }
            )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "database_url": str(db.get_bind().url),
        "devices": devices,
        "telemetry_events": telemetry_events,
        "commands": commands,
        "measurement_jobs": measurement_jobs,
        "cad_jobs": cad_jobs,
        "validation_runs": validation_runs,
        "skeleton_hints": skeleton_hints,
    }


def _render_xml(context: dict[str, Any], template_path: Path) -> str:
    from jinja2 import Environment, FileSystemLoader, select_autoescape

    env = Environment(
        loader=FileSystemLoader(str(template_path.parent)),
        autoescape=select_autoescape(enabled_extensions=("xml",)),
    )
    template = env.get_template(template_path.name)
    return template.render(**context)


def _json_summary(context: dict[str, Any]) -> dict[str, Any]:
    return {
        "generated_at": context["generated_at"],
        "database_url": context["database_url"],
        "counts": {
            "devices": len(context["devices"]),
            "telemetry_events": len(context["telemetry_events"]),
            "commands": len(context["commands"]),
            "measurement_jobs": len(context["measurement_jobs"]),
            "cad_jobs": len(context["cad_jobs"]),
            "validation_runs": len(context["validation_runs"]),
            "skeleton_hints": len(context["skeleton_hints"]),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="KPI dashboard document generator")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--database-url",
        default=settings.database_url,
        help="SQLAlchemy URL (default from backend settings)",
    )
    common.add_argument("--device-id", default=None, help="Optional device filter")
    common.add_argument("--limit", type=int, default=50, help="Max records per section")
    sub = parser.add_subparsers(dest="command", required=True)
    list_cmd = sub.add_parser(
        "list", help="List selected relational summary as JSON", parents=[common]
    )
    list_cmd.add_argument(
        "--output-json",
        default=None,
        help="Optional output JSON path",
    )
    render_cmd = sub.add_parser("render", help="Render XML from template", parents=[common])
    render_cmd.add_argument(
        "--template",
        default=str(REPO_ROOT / "configs" / "templates" / "xml" / "kpi_shape_report.xml.j2"),
        help="Jinja2 XML template path",
    )
    render_cmd.add_argument(
        "--output",
        default=str(REPO_ROOT / "docs" / "generated" / "kpi_shape_report.xml"),
        help="Rendered XML output path",
    )

    args = parser.parse_args()

    engine = create_engine(args.database_url)
    with Session(engine) as db:
        context = _fetch_context(db=db, device_id=args.device_id, limit=max(1, args.limit))

    if args.command == "list":
        summary = _json_summary(context)
        payload = json.dumps(summary, indent=2, ensure_ascii=False)
        if args.output_json:
            out = Path(args.output_json)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(payload, encoding="utf-8")
            print(f"[ok] summary saved: {out}")
        else:
            print(payload)
        return 0

    template_path = Path(args.template)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    xml = _render_xml(context, template_path)
    output_path.write_text(xml, encoding="utf-8")
    print(f"[ok] xml saved: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

