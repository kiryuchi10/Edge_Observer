# Project Charter

## Project Name
Edge Observer (repositioned from Edge Reader)

## Source Repositories
- `visionMapper`
- `edge_reader`

## Mission
Raspberry Pi and MCU-friendly edge platform that transforms experiment/equipment video signals into structured events, snapshots, and auto-generated documentation.

## Problem Statement
Manual observation and delayed note-taking in lab/industrial environments lead to:
- missing evidence
- inconsistent timestamps
- poor reproducibility
- slow reporting and weak searchability

## Product Vision
Integrate:
- `visionMapper` for ROI mapping, calibration, and coordinate transforms
- `edge_reader` for edge runtime, event logging, OCR orchestration, and report generation

## Scope (MVP)
- camera ingestion + frame sampling
- ROI-based event detection
- selective OCR triggers
- local SQLite metadata storage
- snapshot capture
- Markdown/JSON report generation
- deferred sync queue for unstable networks

## Non-Goals (MVP)
- full-frame continuous heavy inference on edge
- cloud-only dependency
- replacing full MES/LIMS

## Success Criteria
- stable operation on Raspberry Pi
- event-driven capture with ROI guidance
- offline-capable session/event persistence
- reproducible reports from structured logs

## Design Principles
- edge-first
- event-driven
- lightweight-by-default
- modular boundaries
- hardware-aware
- offline-tolerant
