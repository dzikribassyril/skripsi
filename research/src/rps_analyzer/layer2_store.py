"""Immutable SQLite storage and explicitly authorized Layer 2 execution."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .layer2 import plan, validate_hierarchy
from .storage import SnapshotStore


class Layer2Store:
    def __init__(self, database: str | Path):
        self.database = str(database)
        with self._connection() as db:
            db.execute("CREATE TABLE IF NOT EXISTS l2_runs (run_id TEXT PRIMARY KEY, revision_id TEXT NOT NULL, model TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, summary_json TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS l2_results (run_id TEXT NOT NULL REFERENCES l2_runs(run_id), ordinal INTEGER NOT NULL, kind TEXT NOT NULL, relation_type TEXT NOT NULL, result_json TEXT NOT NULL, error TEXT, PRIMARY KEY(run_id, ordinal))")

    def execute(self, revision_id: str, adapter: Any, *, authorized: bool = False) -> str:
        if authorized is not True:
            raise PermissionError("Layer 2 requires explicit approval to send RPS text to the configured model")
        snapshot_store = SnapshotStore(self.database)
        payload = snapshot_store.load(revision_id)
        del snapshot_store
        tasks = plan(payload)
        if not tasks:
            raise ValueError("No CPMK hierarchy available for Layer 2")
        run_id = str(uuid.uuid4())
        model = getattr(adapter, "model", None) or getattr(adapter, "model_id", "unknown")
        with self._connection() as db:
            db.execute("INSERT INTO l2_runs VALUES (?, ?, ?, 'RUNNING', ?, NULL, NULL)", (run_id, revision_id, model, _now()))
            db.commit()
        valid_results, errors = [], 0
        try:
            for ordinal, task in enumerate(tasks):
                result, failure = None, None
                for _ in range(2):
                    try:
                        raw = adapter.generate_json("layer2_hierarchy", task, config={"authorized": True, "enable_thinking": False, "do_sample": False})
                        result = validate_hierarchy(task, raw)
                        break
                    except Exception as error:
                        failure = f"{type(error).__name__}: {str(error)[:400]}"
                errors += result is None
                if result is not None:
                    valid_results.append(result)
                record = {"kind": "hierarchy", **(result if result is not None else {"cpmk_id": task["cpmk"]["id"], "label": "ERROR", "reason": failure})}
                with self._connection() as db:
                    db.execute("INSERT INTO l2_results VALUES (?, ?, ?, ?, ?, ?)", (run_id, ordinal, "hierarchy", "CPMK_HIERARCHY", json.dumps(record, ensure_ascii=False), failure))
            status = "SUCCEEDED" if errors == 0 else "PARTIAL" if valid_results else "FAILED"
            summary = {"hierarchies": len(tasks), "labels": {label: sum(result["label"] == label for result in valid_results) for label in ("ALIGNED", "PARTIAL", "NOT_ALIGNED", "NE")}}
            with self._connection() as db:
                db.execute("UPDATE l2_runs SET status=?, finished_at=?, summary_json=? WHERE run_id=?", (status, _now(), json.dumps(summary, ensure_ascii=False), run_id))
        except Exception:
            with self._connection() as db:
                db.execute("UPDATE l2_runs SET status='FAILED', finished_at=? WHERE run_id=?", (_now(), run_id))
                db.commit()
            raise
        return run_id

    def latest_successful(self, revision_id: str) -> dict[str, Any] | None:
        with self._connection() as db:
            row = db.execute("SELECT run_id, revision_id, model, status, started_at, finished_at, summary_json FROM l2_runs WHERE revision_id=? AND status IN ('SUCCEEDED','PARTIAL') ORDER BY started_at DESC LIMIT 1", (revision_id,)).fetchone()
            if not row:
                return None
            run = dict(zip(("run_id", "revision_id", "model", "status", "started_at", "finished_at", "summary_json"), row))
            run["summary"] = json.loads(run.pop("summary_json"))
            rows = db.execute("SELECT kind, relation_type, result_json, error FROM l2_results WHERE run_id=? ORDER BY ordinal", (run["run_id"],)).fetchall()
            run["results"] = [{"kind": kind, "relation_type": relation, **json.loads(result), "error": error} for kind, relation, result, error in rows]
            if isinstance(run["summary"], dict) and "hierarchies" not in run["summary"]:
                run["summary"] = {"legacy": True}
        return run

    @contextmanager
    def _connection(self):
        db = sqlite3.connect(self.database, timeout=10, cached_statements=0, check_same_thread=False)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
