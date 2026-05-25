"""Start edge-agent on :8020."""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
AGENT = REPO / "apps" / "edge-agent"
os.chdir(AGENT)
if str(AGENT) not in sys.path:
    sys.path.insert(0, str(AGENT))

import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8020, reload=False)
