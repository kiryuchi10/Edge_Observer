"""Start unified backend on :8000 with PAPERS_ROOT and backend on PYTHONPATH."""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BACKEND = REPO / "backend"
PAPERS = REPO / "papers"
PAPERS.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("PAPERS_ROOT", str(PAPERS))

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
os.chdir(BACKEND)
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
