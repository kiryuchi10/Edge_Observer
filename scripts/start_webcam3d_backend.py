"""Start Webcam3D modeling + mesh API on :8010 (separate from unified backend :8000)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BACKEND = REPO / "apps" / "webcam3d-backend"
os.chdir(BACKEND)
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8010, reload=False)
