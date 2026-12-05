"""Separate storage for experimental hierarchical pair runs."""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone

from .layer3_hierarchy import execute
from .storage import SnapshotStore


class HierarchyStore:
    def __init__(self, database):
        self.database = str(database)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS l3_hierarchy_runs (run_id TEXT PRIMARY KEY, left_revision TEXT NOT NULL, right_revision TEXT NOT NULL, model TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, result_json TEXT)")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS l3_hierarchy_single_active ON l3_hierarchy_runs(status) WHERE status = 'RUNNING'")
            db.execute("CREATE TABLE IF NOT EXISTS l3_hierarchy_pairs (run_id TEXT NOT NULL, ordinal INTEGER NOT NULL, result_json TEXT NOT NULL, PRIMARY KEY(run_id, ordinal))")

    def execute(self, left_revision, right_revision, adapter, *, authorized=False, progress=None, override_different=False):
        if authorized is not True:
            raise PermissionError("Layer 3 needs explicit data-transfer authorization")
        snapshots = SnapshotStore(self.database)
        left, right = snapshots.load(left_revision), snapshots.load(right_revision)
        run_id = str(uuid.uuid4())
        model = getattr(adapter, "model", None) or getattr(adapter, "model_id", "unknown")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("INSERT INTO l3_hierarchy_runs VALUES (?,?,?,?,?,?,NULL)", (run_id, left_revision, right_revision, model, "RUNNING", datetime.now(timezone.utc).isoformat()))
        ordinal = 0

        def save_record(record):
            nonlocal ordinal
            with closing(sqlite3.connect(self.database)) as db, db:
                db.execute("INSERT INTO l3_hierarchy_pairs VALUES (?,?,?)", (run_id, ordinal, json.dumps(record, ensure_ascii=False)))
            ordinal += 1

        try:
            result = execute(left, right, adapter, authorized=True, progress=progress, override_different=override_different, on_record=save_record)
            result["override_different"] = override_different
            status = "PARTIAL" if any(row["label"] == "ERROR" for row in result["pairs"]) else "SUCCEEDED"
            with closing(sqlite3.connect(self.database)) as db, db:
                db.execute("UPDATE l3_hierarchy_runs SET status=?, result_json=? WHERE run_id=?", (status, json.dumps(result, ensure_ascii=False), run_id))
        except Exception:
            with closing(sqlite3.connect(self.database)) as db, db:
                db.execute("UPDATE l3_hierarchy_runs SET status='FAILED' WHERE run_id=?", (run_id,))
            raise
        return run_id

    def latest(self, left_revision, right_revision):
        with closing(sqlite3.connect(self.database)) as db, db:
            row = db.execute("SELECT run_id, model, status, result_json FROM l3_hierarchy_runs WHERE left_revision=? AND right_revision=? AND result_json IS NOT NULL ORDER BY started_at DESC LIMIT 1", (left_revision, right_revision)).fetchone()
        if row:
            return {"run_id": row[0], "model": row[1], "status": row[2], **json.loads(row[3])}
        return None
