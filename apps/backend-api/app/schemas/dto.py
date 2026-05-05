from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


# --- Device ---
class DeviceCreate(BaseModel):
    name: str
    device_type: str
    connection_uri: Optional[str] = None
    status: str = "offline"
    capabilities: Optional[dict[str, Any]] = None
    metadata_json: Optional[dict[str, Any]] = None


class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    device_type: Optional[str] = None
    connection_uri: Optional[str] = None
    status: Optional[str] = None
    capabilities: Optional[dict[str, Any]] = None
    metadata_json: Optional[dict[str, Any]] = None


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    device_type: str
    connection_uri: Optional[str] = None
    status: str
    capabilities: Optional[dict[str, Any]] = None
    metadata_json: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


# --- Telemetry ---
class TelemetryCreate(BaseModel):
    device_id: Optional[str] = None
    metric_name: str
    metric_value: Optional[float] = None
    unit: Optional[str] = None
    payload_json: Optional[dict[str, Any]] = None


class TelemetryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    device_id: Optional[str] = None
    metric_name: str
    metric_value: Optional[float] = None
    unit: Optional[str] = None
    payload_json: Optional[dict[str, Any]] = None
    created_at: datetime


# --- Command ---
class CommandCreate(BaseModel):
    target_device_id: Optional[str] = None
    command_type: str
    payload_json: Optional[dict[str, Any]] = None


class CommandRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    target_device_id: Optional[str] = None
    command_type: str
    payload_json: Optional[dict[str, Any]] = None
    status: str
    ack_payload_json: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


# --- Measurement ---
class MeasurementCreate(BaseModel):
    source_type: str
    image_path: Optional[str] = None
    calibration_id: Optional[str] = None
    result_json: Optional[dict[str, Any]] = None
    confidence: Optional[float] = None
    status: str = "pending"


class MeasurementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_type: str
    image_path: Optional[str] = None
    calibration_id: Optional[str] = None
    result_json: Optional[dict[str, Any]] = None
    confidence: Optional[float] = None
    status: str
    created_at: datetime


# --- Calibration ---
class CalibrationCreate(BaseModel):
    name: Optional[str] = None
    device_id: Optional[str] = None
    pixels_per_mm: Optional[float] = None
    camera_matrix_json: Optional[dict[str, Any]] = None
    distortion_json: Optional[dict[str, Any]] = None


class CalibrationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: Optional[str] = None
    device_id: Optional[str] = None
    pixels_per_mm: Optional[float] = None
    camera_matrix_json: Optional[dict[str, Any]] = None
    distortion_json: Optional[dict[str, Any]] = None
    created_at: datetime


# --- CAD ---
class CadJobCreate(BaseModel):
    measurement_job_id: Optional[str] = None
    shape_type: Optional[str] = None
    parameters_json: Optional[dict[str, Any]] = None
    blender_script: Optional[str] = None
    export_path: Optional[str] = None
    export_format: Optional[str] = None
    status: str = "pending"


class CadJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    measurement_job_id: Optional[str] = None
    shape_type: Optional[str] = None
    parameters_json: Optional[dict[str, Any]] = None
    blender_script: Optional[str] = None
    export_path: Optional[str] = None
    export_format: Optional[str] = None
    status: str
    created_at: datetime


# --- Validation ---
class ValidationRunCreate(BaseModel):
    run_type: str
    kpi_json: Optional[dict[str, Any]] = None
    pass_fail: str
    report_path: Optional[str] = None


class ValidationRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run_type: str
    kpi_json: Optional[dict[str, Any]] = None
    pass_fail: str
    report_path: Optional[str] = None
    created_at: datetime


class ValidationGateRequest(BaseModel):
    """Optional aggregates for default gate evaluation."""

    dimension_error_mm: Optional[float] = None
    edge_latency_ms: Optional[float] = None
    command_ack_rate: Optional[float] = None
    telemetry_loss_rate: Optional[float] = None
    safety_clamp_violations: int = 0


# --- Spec document ---
class SpecDocumentCreate(BaseModel):
    title: Optional[str] = None
    document_type: Optional[str] = None
    source_job_id: Optional[str] = None
    markdown_body: Optional[str] = None


class SpecDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: Optional[str] = None
    document_type: Optional[str] = None
    source_job_id: Optional[str] = None
    markdown_body: Optional[str] = None
    created_at: datetime
