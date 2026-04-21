from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from shared_types import (
    EventCreate,
    EventRead,
    SessionCreate,
    SessionRead,
    SessionStatus,
    SessionStop,
)

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "edge_observer.db"


class SQLiteStore:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    camera_id TEXT NOT NULL,
                    operator TEXT,
                    experiment_type TEXT,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    stop_reason TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    roi_id TEXT,
                    event_score REAL NOT NULL,
                    extracted_text TEXT,
                    extracted_value REAL,
                    unit TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE
                )
                """
            )

    def create_session(self, payload: SessionCreate) -> SessionRead:
        now = datetime.now(timezone.utc).isoformat()
        session_id = str(uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (
                    id, device_id, camera_id, operator, experiment_type, status, started_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    payload.device_id,
                    payload.camera_id,
                    payload.operator,
                    payload.experiment_type,
                    SessionStatus.ACTIVE.value,
                    now,
                ),
            )
        return self.get_session(session_id)  # type: ignore[return-value]

    def stop_session(self, session_id: str, payload: SessionStop) -> SessionRead | None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE sessions
                SET status = ?, ended_at = ?, stop_reason = ?
                WHERE id = ?
                """,
                (SessionStatus.STOPPED.value, now, payload.reason, session_id),
            )
            if cur.rowcount == 0:
                return None
        return self.get_session(session_id)

    def get_session(self, session_id: str) -> SessionRead | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            return None
        return self._session_from_row(row)

    def list_sessions(self) -> list[SessionRead]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM sessions ORDER BY started_at DESC").fetchall()
        return [self._session_from_row(row) for row in rows]

    def delete_session(self, session_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            return cur.rowcount > 0

    def create_event(self, payload: EventCreate) -> EventRead:
        created_at = datetime.now(timezone.utc).isoformat()
        event_id = str(uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO events (
                    id, session_id, event_type, roi_id, event_score,
                    extracted_text, extracted_value, unit, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    payload.session_id,
                    payload.event_type.value,
                    payload.roi_id,
                    payload.event_score,
                    payload.extracted_text,
                    payload.extracted_value,
                    payload.unit,
                    created_at,
                ),
            )
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        return self._event_from_row(row)

    def list_events(self, session_id: str | None = None) -> list[EventRead]:
        with self._connect() as conn:
            if session_id is None:
                rows = conn.execute("SELECT * FROM events ORDER BY created_at DESC").fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM events WHERE session_id = ? ORDER BY created_at DESC",
                    (session_id,),
                ).fetchall()
        return [self._event_from_row(row) for row in rows]

    def get_event(self, event_id: str) -> EventRead | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if row is None:
            return None
        return self._event_from_row(row)

    def delete_event(self, event_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
            return cur.rowcount > 0

    def reset_for_tests(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM events")
            conn.execute("DELETE FROM sessions")

    @staticmethod
    def _session_from_row(row: sqlite3.Row) -> SessionRead:
        return SessionRead(
            id=row["id"],
            device_id=row["device_id"],
            camera_id=row["camera_id"],
            operator=row["operator"],
            experiment_type=row["experiment_type"],
            status=SessionStatus(row["status"]),
            started_at=datetime.fromisoformat(row["started_at"]),
            ended_at=datetime.fromisoformat(row["ended_at"]) if row["ended_at"] else None,
            stop_reason=row["stop_reason"],
        )

    @staticmethod
    def _event_from_row(row: sqlite3.Row) -> EventRead:
        return EventRead(
            id=row["id"],
            session_id=row["session_id"],
            event_type=row["event_type"],
            roi_id=row["roi_id"],
            event_score=row["event_score"],
            extracted_text=row["extracted_text"],
            extracted_value=row["extracted_value"],
            unit=row["unit"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )


store = SQLiteStore()
