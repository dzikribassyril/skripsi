"""Minimal SQLite storage for immutable JSON snapshots."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .schema import validate_payload


class SnapshotStore:
    def __init__(self, database: str | Path):
        self.database = str(database)
        with self._connection() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS rps_snapshot ("
                "revision_id TEXT PRIMARY KEY, payload_json TEXT NOT NULL)"
            )

    def save(self, payload: dict[str, Any]) -> str:
        validate_payload(payload)
        revision_id = str(uuid.uuid4())
        snapshot = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO rps_snapshot (revision_id, payload_json) VALUES (?, ?)",
                (revision_id, snapshot),
            )
        return revision_id

    def load(self, revision_id: str) -> dict[str, Any]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT payload_json FROM rps_snapshot WHERE revision_id = ?",
                (revision_id,),
            ).fetchone()
        if row is None:
            raise KeyError(revision_id)
        return json.loads(row[0])

    def list_revisions(self) -> list[dict[str, Any]]:
        """Return saved revision IDs and parsed source metadata, newest first."""
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT revision_id, payload_json FROM rps_snapshot ORDER BY rowid DESC"
            ).fetchall()
        revisions = []
        for revision_id, payload_json in rows:
            payload = json.loads(payload_json)
            for course in payload["mata_kuliah"]:
                revisions.append({"revision_id": revision_id, **course})
        return revisions

    @contextmanager
    def _connection(self):
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database, cached_statements=0, timeout=10, check_same_thread=False)
