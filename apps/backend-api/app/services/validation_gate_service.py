from typing import Any

from sqlalchemy.orm import Session

from ..db import models
from ..schemas.dto import ValidationGateRequest, ValidationRunCreate


def evaluate_default_gates(payload: ValidationGateRequest) -> tuple[str, dict[str, Any]]:
    """Return (pass_fail, kpi_json) using prompt thresholds."""
    kpi: dict[str, Any] = {}
    failures: list[str] = []

    if payload.dimension_error_mm is not None:
        kpi["dimension_error_mm"] = payload.dimension_error_mm
        if payload.dimension_error_mm > 1.0:
            failures.append("dimension_error_mm")

    if payload.edge_latency_ms is not None:
        kpi["edge_latency_ms"] = payload.edge_latency_ms
        if payload.edge_latency_ms > 150:
            failures.append("edge_latency_ms")

    if payload.command_ack_rate is not None:
        kpi["command_ack_rate"] = payload.command_ack_rate
        if payload.command_ack_rate < 0.98:
            failures.append("command_ack_rate")

    if payload.telemetry_loss_rate is not None:
        kpi["telemetry_loss_rate"] = payload.telemetry_loss_rate
        if payload.telemetry_loss_rate > 0.02:
            failures.append("telemetry_loss_rate")

    kpi["safety_clamp_violations"] = payload.safety_clamp_violations
    if payload.safety_clamp_violations != 0:
        failures.append("safety_clamp_violations")

    kpi["failure_reasons"] = failures
    return ("PASS" if not failures else "FAIL"), kpi


def create_validation_run(db: Session, payload: ValidationRunCreate) -> models.ValidationRun:
    row = models.ValidationRun(
        run_type=payload.run_type,
        kpi_json=payload.kpi_json,
        pass_fail=payload.pass_fail,
        report_path=payload.report_path,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def run_and_store_default_gates(db: Session, payload: ValidationGateRequest) -> models.ValidationRun:
    verdict, kpi = evaluate_default_gates(payload)
    vr = ValidationRunCreate(run_type="default_gates", kpi_json=kpi, pass_fail=verdict, report_path=None)
    return create_validation_run(db, vr)


def get_validation_run(db: Session, run_id: str) -> models.ValidationRun | None:
    return db.get(models.ValidationRun, run_id)
