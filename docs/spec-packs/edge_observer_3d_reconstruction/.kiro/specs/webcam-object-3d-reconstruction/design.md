# Design — Webcam Selected Object 3D Reconstruction

## Architecture
Use Edge_Observer as the integration base. Extend it with selected-object tracking and reconstruction services.

## Backend
FastAPI routes remain thin. Service classes own algorithms. Shared types mirror backend/frontend schemas.

## Frontend
React dashboard provides operator access to all visible and hidden pipeline stages.

## Data
Append-only events preserve raw frame records, mask records, target observations, session progress, mesh artifacts, and QA/filter decisions.

## Reconstruction modes
- demo: use uploaded mesh fixtures and mock progress
- open3d: point cloud + mesh pipeline
- neuralrecon: NeuralRecon worker path
- tsdf: future RGB-D TSDF fusion path

## Safety and quality gates
Reject frames that are blurry, low-feature, low-pose-confidence, or redundant view angles.
