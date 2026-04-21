# Research Overview

## Research Question
How can we convert camera-based experiment observation into lightweight, structured, and searchable operational records on edge hardware?

## Why This Direction
Always-on heavy video inference is impractical for Raspberry Pi class devices due to compute, thermal, and storage constraints.

## Core Hypothesis
ROI-aware, event-driven processing provides better deployability and lower cost than full-frame continuous analysis.

## Repository Contributions
### `visionMapper`
- calibration and coordinate systems
- perspective alignment
- ROI registration and geometric mapping

### `edge_reader`
- ingestion runtime and session lifecycle
- event pipeline and storage
- OCR trigger orchestration
- report/document generation

## Technical Investigation Topics
- minimal FPS and resolution for reliable event capture
- ROI stability under camera jitter/lighting drift
- trigger rules that reduce unnecessary OCR calls
- offline queue durability and retry behavior
- data model quality for downstream RAG/search

## Expected Outcomes
- reduced edge CPU usage
- better OCR relevance
- stronger event traceability
- practical offline operation
- faster report authoring with structured evidence
