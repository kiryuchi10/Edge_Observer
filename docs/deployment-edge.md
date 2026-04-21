# Deployment Edge

## Target Hardware
- Raspberry Pi 4/5 as primary edge node
- optional ESP32/Arduino trigger nodes

## Runtime Baseline
- Python 3.11+
- FastAPI + Uvicorn
- OpenCV
- SQLite
- optional OCR backend (local or remote)

## Deployment Steps (MVP)
1. install Python and camera dependencies
2. create virtual environment
3. configure `.env`
4. run edge agent as systemd service
5. validate health endpoint and camera access

## Operational Defaults
- low FPS sampling
- ROI-only OCR trigger
- key snapshot persistence (not full video archive)
- local-first persistence, deferred sync

## Offline Tolerance
- session/event writes must not depend on network
- sync worker retries with exponential backoff
- failed sync stays visible in queue status

## Systemd Notes
- restart policy: `always`
- startup dependency: `network-online.target` (sync optional)
- write logs to journald + structured file logger
