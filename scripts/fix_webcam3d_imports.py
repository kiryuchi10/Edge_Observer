"""One-shot import rewriter for consolidated webcam3d modules."""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOTS = [
    REPO / "backend" / "app" / "api" / "webcam3d",
    REPO / "backend" / "app" / "services" / "webcam3d",
]

REPLACEMENTS = [
    (re.compile(r"from app\.config import"), "from app.services.webcam3d.config import"),
    (re.compile(r"from app\.utils\.file_utils import"), "from app.services.webcam3d.file_utils import"),
    (re.compile(r"from app\.schemas\.(\w+) import"), r"from app.schemas.webcam3d.\1 import"),
    (re.compile(r"from app\.api\.routes_websocket import"), "from app.api.webcam3d.routes_websocket import"),
    (re.compile(r"from app\.services\.(\w+) import"), r"from app.services.webcam3d.\1 import"),
]

for root in ROOTS:
    for path in root.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        original = text
        for pattern, repl in REPLACEMENTS:
            text = pattern.sub(repl, text)
        # undo double webcam3d prefix from chained replacements
        text = text.replace("app.services.webcam3d.webcam3d.", "app.services.webcam3d.")
        if text != original:
            path.write_text(text, encoding="utf-8")
            print(f"updated {path.relative_to(REPO)}")
