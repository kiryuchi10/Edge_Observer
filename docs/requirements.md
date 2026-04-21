# Requirements

## Functional Requirements

### FR-1 Camera Ingestion
Support USB/CSI camera streams and local video files.

### FR-2 ROI Mapping
Use calibration and coordinate mapping to define and maintain ROI regions.

### FR-3 Event Detection
Detect state changes and rule-based triggers from ROI signals.

### FR-4 Selective OCR/CV
Run OCR/CV only on triggered ROI crops.

### FR-5 Session/Event Logging
Persist session-scoped event records with timestamps and metadata.

### FR-6 Snapshot Evidence
Store snapshots for meaningful events.

### FR-7 Auto Documentation
Generate Markdown and JSON reports per session.

### FR-8 Offline-First
Core pipeline must function with no network access.

### FR-9 Deferred Sync
Queue records locally and sync later to backend.

### FR-10 MCU Trigger Input
Accept Arduino/ESP32/MCU trigger signals through configurable interfaces.

## Non-Functional Requirements
- edge-friendly compute profile (low CPU/memory footprint)
- modular architecture with explicit contracts
- restart-safe and recoverable runtime behavior
- `.env` based configuration
- auditable event logs

## Data Requirements
- Raw observation remains append-only
- Features/metrics derived from raw records
- event schema versioning required for compatibility
