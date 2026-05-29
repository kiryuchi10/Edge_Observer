"""Launch Blender GUI from the unified backend (subprocess)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def resolve_blender_executable(explicit: str | None = None) -> str | None:
    """Resolve Blender binary from env (BLENDER_EXECUTABLE or BLENDER_EXECUTABLE_PATH)."""
    candidates = [
        explicit,
        os.getenv("BLENDER_EXECUTABLE"),
        os.getenv("BLENDER_EXECUTABLE_PATH"),
        r"C:\Program Files\Blender Foundation\Blender 4.5\blender-launcher.exe",
        "blender",
    ]
    for c in candidates:
        if not c:
            continue
        p = Path(c)
        if p.is_file():
            return str(p.resolve())
        if c == "blender":
            return c
    return None


class BlenderController:
    """
    Backend Blender launcher.

    Flow: React button → POST /api/blender/open → subprocess.Popen([exe, file?])
    """

    def __init__(self) -> None:
        self.blender_executable = resolve_blender_executable()
        self.default_file = os.getenv("BLENDER_DEFAULT_FILE", "")
        self.allow_local_file_open = _env_bool("ALLOW_LOCAL_FILE_OPEN", default=True)

    def open_blender(self, file_path: str | None = None) -> dict[str, Any]:
        if not self.allow_local_file_open:
            return {
                "status": "error",
                "message": "Local file opening is disabled (ALLOW_LOCAL_FILE_OPEN=false).",
            }

        exe = self.blender_executable
        if not exe:
            return {
                "status": "error",
                "message": "Blender executable not found. Set BLENDER_EXECUTABLE in .env.",
            }

        target_file = file_path or self.default_file
        command: list[str] = [exe]

        opened_path: str | None = None
        if target_file:
            target_path = Path(target_file)
            if target_path.is_file():
                opened_path = str(target_path.resolve())
                command.append(opened_path)

        try:
            proc = subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
            )
            return {
                "status": "success",
                "message": "Blender opened" if opened_path else "Blender opened (empty scene)",
                "pid": proc.pid,
                "path": opened_path,
                "command": command,
                "blender": exe,
            }
        except FileNotFoundError:
            return {
                "status": "error",
                "message": "Blender executable not found. Check BLENDER_EXECUTABLE in .env.",
                "command": command,
            }
        except Exception as exc:
            return {
                "status": "error",
                "message": str(exc),
                "command": command,
            }
