#!/usr/bin/env python3
"""
Start the unified backend (platform `/api/v1` + legacy MVP routes).

Prepends `apps/backend-api` on PYTHONPATH and runs `app.main:app`.
"""
import sys
from pathlib import Path

import uvicorn

if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[1]
    api_root = repo / "apps" / "backend-api"
    sys.path.insert(0, str(api_root))
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=[str(api_root)],
    )
