"""SQLite persistence and execution for Layer 1 runs."""

from __future__ import annotations

import json
import hashlib
import sqlite3
import re
import uuid
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
from threading import Event
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .layer1 import RUBRIC, aggregate, plan, validate_result
from .openai_compatible_adapter import PROMPT_VERSION


_GENERIC_REASON = re.compile(r"(?:not enough information|insufficient information|no description available|kriteria(?:\s+lo0[1-4])?\s+(?:tidak dijelaskan|belum dijelaskan)|tidak cukup informasi|informasi tidak cukup)", re.IGNORECASE)


def _validate_reason_language(cells: list[dict[str, Any]]) -> None:
    for cell in cells:
        reason = cell["reason"]
        if _GENERIC_REASON.search(reason):
            raise ValueError("reason: generic placeholder is not accepted")
        if not re.search(r"\b(?:yang|dan|dengan|karena|menunjukkan|belum|tidak|pada|untuk|secara|terdapat|menggunakan|memuat|dapat|sesuai)\b", reason, re.IGNORECASE):
            raise ValueError("reason: must be expressed in Indonesian")


class RunStore:
    def __init__(self, database: str | Path):
        self.database = str(database)
        with self._connection() as db:
            db.executescript(
                "CREATE TABLE IF NOT EXISTS l1_runs ("
                "run_id TEXT PRIMARY KEY, revision_id TEXT NOT NULL, model TEXT NOT NULL, "
                "rubric_version TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, "
                "finished_at TEXT, total INTEGER NOT NULL, processed INTEGER NOT NULL DEFAULT 0, "
                "summary_json TEXT, seed INTEGER, prompt_version TEXT, model_revision TEXT, cancel_requested INTEGER NOT NULL DEFAULT 0);"
                "CREATE TABLE IF NOT EXISTS l1_item_results ("
                "run_id TEXT NOT NULL REFERENCES l1_runs(run_id), ordinal INTEGER NOT NULL, "
                "item_id TEXT NOT NULL, item_type TEXT NOT NULL, status TEXT NOT NULL, "
                "attempts INTEGER NOT NULL, criteria_json TEXT, error TEXT, "
                "PRIMARY KEY (run_id, ordinal));"
            )
            columns = {row[1] for row in db.execute("PRAGMA table_info(l1_runs)")}
            for name, definition in (("processed", "INTEGER NOT NULL DEFAULT 0"), ("seed", "INTEGER"), ("prompt_version", "TEXT"), ("model_revision", "TEXT"), ("cancel_requested", "INTEGER NOT NULL DEFAULT 0"), ("compatibility_key", "TEXT")):
                if name not in columns:
                    db.execute(f"ALTER TABLE l1_runs ADD COLUMN {name} {definition}")
            db.commit()

    @staticmethod
    def _compatibility_key(adapter: Any, model: str | None, seed: int | None) -> str | None:
        from .openai_compatible_adapter import OpenAICompatibleAdapter
        revision = getattr(adapter, "revision", None) or getattr(adapter, "model_revision", None)
        if type(adapter) is not OpenAICompatibleAdapter or not adapter.base_url or not model or model == "unknown" or not revision:
            return None
        config = [adapter.base_url, model, revision, seed, PROMPT_VERSION, "layer1_rubric", False, False]
        return hashlib.sha256(json.dumps(config, ensure_ascii=False).encode()).hexdigest()

    def compatible_previous_run(self, run_id: str) -> dict[str, Any] | None:
        with self._connection() as db:
            current = db.execute("SELECT revision_id,started_at FROM l1_runs WHERE run_id=?", (run_id,)).fetchone()
            if current is None:
                raise KeyError(run_id)
            revision, started = current
            row = db.execute("SELECT p.run_id FROM l1_runs p WHERE p.revision_id=? AND p.status='SUCCEEDED' AND p.started_at<? AND p.processed=p.total AND p.total>0 AND (SELECT COUNT(*) FROM l1_item_results i WHERE i.run_id=p.run_id AND i.status='OK')=p.total AND (SELECT COUNT(*) FROM l1_item_results i WHERE i.run_id=p.run_id)=p.total ORDER BY p.started_at DESC, p.run_id DESC LIMIT 1", (revision, started)).fetchone()
        return self.get_run(row[0]) if row else None

    def execute(self, revision_id: str, adapter: Any, *, authorized: bool = False, rubric_version: str = "rps-rubric-1.0", model: str | None = None, seed: int | None = None, run_id: str | None = None, registered: bool = False) -> str:
        """Load a saved snapshot and run it; retry each failed item once, then persist ERROR."""
        if not authorized:
            raise PermissionError("Run requires explicit authorization to send RPS text to the configured model")
        if not hasattr(adapter, "generate_json"):
            raise TypeError("adapter must provide generate_json")
        if not revision_id:
            raise ValueError("revision_id is required")
        try:
            from .storage import SnapshotStore
            payload = SnapshotStore(self.database).load(revision_id)
        except KeyError:
            raise KeyError(f"Unknown snapshot revision: {revision_id}") from None
        tasks = plan(payload)
        if not tasks:
            raise ValueError("No outcome or material items to assess; no run created")
        run_id = run_id or str(uuid.uuid4())
        run_model = model or getattr(adapter, "model", None) or getattr(adapter, "model_id", "unknown")
        model_revision = getattr(adapter, "revision", None) or getattr(adapter, "model_revision", None)
        effective_seed = seed if seed is not None else getattr(adapter, "seed", None)
        started = _now()
        with self._connection() as db:
            if registered:
                claimed = db.execute("UPDATE l1_runs SET status='RUNNING',model=?,rubric_version=?,seed=?,prompt_version=?,model_revision=?,compatibility_key=? WHERE run_id=? AND revision_id=? AND status='QUEUED'", (run_model, rubric_version, effective_seed, PROMPT_VERSION, model_revision, self._compatibility_key(adapter, run_model, effective_seed), run_id, revision_id)).rowcount
                if not claimed:
                    raise ValueError("Run is not available for claim")
            else:
                db.execute(
                    "INSERT INTO l1_runs (run_id, revision_id, model, rubric_version, status, started_at, total, seed, prompt_version, model_revision, compatibility_key) "
                    "VALUES (?, ?, ?, ?, 'RUNNING', ?, ?, ?, ?, ?, ?)",
                    (run_id, revision_id, run_model, rubric_version, started, len(tasks), effective_seed, PROMPT_VERSION, model_revision, self._compatibility_key(adapter, run_model, effective_seed)),
                )

        rate_limited = Event()

        def assess(task):
            request_payload = {key: task[key] for key in ("item_id", "item_type", "original_text", "criteria", "context")}
            model_payload = {
                **request_payload,
                "criteria": [
                    {"id": criterion_id, "descriptors": next(
                        criterion["scores"] for criterion in RUBRIC["rubrics"][task["item_type"]]
                        if criterion["id"] == criterion_id
                    )}
                    for criterion_id in task["criteria"]
                ],
            }
            validated = failure = None
            attempts = 0
            for attempt in (1, 2):
                with self._connection() as db:
                    cancelled = db.execute("SELECT cancel_requested FROM l1_runs WHERE run_id=?", (run_id,)).fetchone()[0]
                if cancelled or rate_limited.is_set():
                    break
                attempts = attempt
                try:
                    response = adapter.generate_json(
                        "layer1_rubric", model_payload,
                        config={"authorized": True, "enable_thinking": False, "do_sample": False},
                    )
                    validated = validate_result(task, response)
                    _validate_reason_language(validated)
                    failure = None
                    break
                except Exception as error:
                    failure = f"{type(error).__name__}: {str(error)[:500]}"
                    if getattr(error, "code", None) == 429 or "HTTP 429" in failure or "rate limit" in failure.lower():
                        rate_limited.set()
                        break
            return attempts, validated, failure

        try:
            # ponytail: five concurrent requests; adjust after provider limits are verified.
            with ThreadPoolExecutor(max_workers=5) as pool:
                pending = {}
                next_ordinal = 0
                while pending or next_ordinal < len(tasks):
                    while len(pending) < 5 and next_ordinal < len(tasks) and not rate_limited.is_set():
                        with self._connection() as db:
                            cancelled = db.execute("SELECT cancel_requested FROM l1_runs WHERE run_id=?", (run_id,)).fetchone()[0]
                        if cancelled:
                            break
                        ordinal = next_ordinal
                        next_ordinal += 1
                        pending[pool.submit(assess, tasks[ordinal])] = ordinal
                    if not pending:
                        break
                    done, _ = wait(pending, return_when=FIRST_COMPLETED)
                    for future in done:
                        ordinal = pending.pop(future)
                        task = tasks[ordinal]
                        attempts, validated, failure = future.result()
                        if not attempts:
                            continue
                        with self._connection() as db:
                            db.execute(
                                "INSERT INTO l1_item_results "
                                "(run_id, ordinal, item_id, item_type, status, attempts, criteria_json, error) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                                (run_id, ordinal, task["item_id"], task["item_type"], "OK" if validated is not None else "ERROR", attempts,
                                 json.dumps(validated, ensure_ascii=False) if validated is not None else None, failure),
                            )
                            db.execute("UPDATE l1_runs SET processed = processed + 1 WHERE run_id = ? AND status = 'RUNNING'", (run_id,))
            self._finish(run_id)
        except Exception:
            self._mark_terminal(run_id, "FAILED")
            raise
        return run_id

    def register(self, revision_id: str, adapter: Any) -> str:
        from .storage import SnapshotStore
        tasks = plan(SnapshotStore(self.database).load(revision_id))
        if not tasks:
            raise ValueError("No outcome or material items to assess")
        run_id = str(uuid.uuid4())
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM l1_runs WHERE revision_id=? AND status IN ('QUEUED','RUNNING')", (revision_id,)).fetchone():
                raise ValueError("An assessment is already active")
            db.execute("INSERT INTO l1_runs (run_id,revision_id,model,rubric_version,status,started_at,total,prompt_version) VALUES (?,?,?,?, 'QUEUED',?,?,?)", (run_id, revision_id, getattr(adapter, 'model', None) or 'unknown', 'rps-rubric-1.0', _now(), len(tasks), PROMPT_VERSION))
        return run_id

    @staticmethod
    def mark_stale(database: str | Path, run_id: str, *, older_than_hours: float = 6) -> bool:
        if older_than_hours <= 0:
            raise ValueError("older_than_hours must be positive")
        cutoff = (datetime.now(timezone.utc).timestamp() - older_than_hours * 3600)
        with sqlite3.connect(str(database)) as db:
            row = db.execute("SELECT started_at, status, processed FROM l1_runs WHERE run_id=?", (run_id,)).fetchone()
            if row is None:
                raise KeyError(run_id)
            started = datetime.fromisoformat(row[0]).timestamp()
            if row[1] != "RUNNING" or started >= cutoff:
                return False
            return db.execute("UPDATE l1_runs SET status='STALE', finished_at=? WHERE run_id=? AND status='RUNNING' AND processed=?", (_now(), run_id, row[2])).rowcount == 1

    def request_cancel(self, run_id: str) -> None:
        with self._connection() as db:
            cursor = db.execute("UPDATE l1_runs SET cancel_requested=1 WHERE run_id=? AND status IN ('QUEUED','RUNNING')", (run_id,))
            if cursor.rowcount == 0 and db.execute("SELECT 1 FROM l1_runs WHERE run_id=?", (run_id,)).fetchone() is None:
                raise KeyError(run_id)

    def cancel_pending(self, run_id: str) -> None:
        """Request cancellation, completed safely between item calls."""
        self.request_cancel(run_id)

    def get_run(self, run_id: str) -> dict[str, Any]:
        with self._connection() as db:
            run = db.execute("SELECT * FROM l1_runs WHERE run_id = ?", (run_id,)).fetchone()
            if run is None:
                raise KeyError(run_id)
            columns = [item[1] for item in db.execute("PRAGMA table_info(l1_runs)")]
            items = db.execute(
                "SELECT ordinal,item_id,item_type,status,attempts,criteria_json,error "
                "FROM l1_item_results WHERE run_id = ? ORDER BY ordinal", (run_id,)
            ).fetchall()
        result = dict(zip(columns, run))
        result["summary"] = json.loads(result.pop("summary_json")) if result.get("summary_json") else None
        result["progress"] = {
            "processed": result["processed"],
            "total": result["total"],
            "remaining": result["total"] - result["processed"],
        }
        result["items"] = [
            {"ordinal": row[0], "item_id": row[1], "item_type": row[2], "status": row[3], "attempts": row[4],
             "criteria": json.loads(row[5]) if row[5] else None, "error": row[6]}
            for row in items
        ]
        return result

    def _finish(self, run_id: str) -> None:
        with self._connection() as db:
            rows = db.execute("SELECT status,criteria_json FROM l1_item_results WHERE run_id = ?", (run_id,)).fetchall()
            items = [json.loads(row[1]) for row in rows if row[0] == "OK"]
            errors = sum(row[0] == "ERROR" for row in rows)
            total = db.execute("SELECT total FROM l1_runs WHERE run_id = ?", (run_id,)).fetchone()[0]
            status = "SUCCEEDED" if errors == 0 and len(rows) == total else "PARTIAL" if items else "FAILED"
            if db.execute("SELECT cancel_requested FROM l1_runs WHERE run_id=?", (run_id,)).fetchone()[0]:
                status = "CANCELLED"
            cells = [cell for item in items for cell in item]
            summary = {"items_total": total, "items_ok": len(items), "items_error": errors, "by_type": aggregate(cells)}
            db.execute("UPDATE l1_runs SET status=?,finished_at=?,summary_json=? WHERE run_id=? AND status='RUNNING'", 
                       (status, _now(), json.dumps(summary, ensure_ascii=False), run_id))
            db.commit()

    def _mark_terminal(self, run_id: str, status: str) -> None:
        with self._connection() as db:
            db.execute("UPDATE l1_runs SET status=?,finished_at=? WHERE run_id=? AND status='RUNNING'", (status, _now(), run_id))
            db.commit()

    @contextmanager
    def _connection(self):
        db = sqlite3.connect(self.database, cached_statements=0, timeout=10, check_same_thread=False)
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
