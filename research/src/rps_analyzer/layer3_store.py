"""Append-only Layer 3 pair and directional coverage runs."""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .layer3 import PAIR_LABELS, PAIR_STATUSES, COVERAGE_LABELS, COVERAGE_STATUSES, aggregate, plan, validate_coverage, validate_pair
from .storage import SnapshotStore


class Layer3Store:
    def __init__(self, database: str | Path):
        self.database = str(database)
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS l3_runs (run_id TEXT PRIMARY KEY,left_revision TEXT NOT NULL,right_revision TEXT NOT NULL,model TEXT NOT NULL,status TEXT NOT NULL,started_at TEXT NOT NULL,finished_at TEXT,summary_json TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS l3_pairs (run_id TEXT NOT NULL,ordinal INTEGER NOT NULL,component TEXT NOT NULL,left_id TEXT NOT NULL,right_id TEXT NOT NULL,result_json TEXT NOT NULL,error TEXT,PRIMARY KEY(run_id,ordinal))")
            db.execute("CREATE TABLE IF NOT EXISTS l3_coverage (run_id TEXT NOT NULL,ordinal INTEGER NOT NULL,component TEXT NOT NULL,direction TEXT NOT NULL,target_id TEXT NOT NULL,result_json TEXT NOT NULL,error TEXT,PRIMARY KEY(run_id,ordinal))")

    def execute(self, left_revision: str, right_revision: str, adapter: Any, *, authorized: bool = False, max_pairs: int = 10_000) -> str:
        if authorized is not True:
            raise PermissionError("Layer 3 needs explicit data-transfer authorization")
        snapshots = SnapshotStore(self.database)
        try:
            plan_data = plan(snapshots.load(left_revision), snapshots.load(right_revision), max_pairs=max_pairs)
        finally:
            del snapshots
        run_id = str(uuid.uuid4())
        model = getattr(adapter, "model", None) or getattr(adapter, "model_id", "unknown")
        pair_results, coverage_results, errors = [], [], 0
        with self._db() as db:
            db.execute("INSERT INTO l3_runs VALUES (?,?,?,?,?,?,NULL,NULL)", (run_id, left_revision, right_revision, model, "RUNNING", _now()))
        try:
            for ordinal, pair in enumerate(plan_data["pairs"]):
                task = {"kind": "pair", **pair}
                result, failure = self._retry("layer3_pair", task, adapter, validate_pair)
                errors += result is None
                record = result or {"left_id": pair["left_id"], "right_id": pair["right_id"], "component": pair["component"], "label": "ERROR", "reason": failure, "evidence": []}
                self._save_pair(run_id, ordinal, pair, record, failure)
                pair_results.append(record)
            directions = (("left_to_right", plan_data["items_a"], plan_data["items_b"], "left"), ("right_to_left", plan_data["items_b"], plan_data["items_a"], "right"))
            ordinal = 0
            for direction, targets, refs, side in directions:
                for component in targets:
                    for target in targets[component]:
                        all_candidates = refs[component]
                        related = [p for p in pair_results if (p["left_id"] == target["id"] if side == "left" else p["right_id"] == target["id"])]
                        indexed = {p["right_id"] if side == "left" else p["left_id"]: p for p in related}
                        candidates = [x for x in all_candidates if indexed[x["id"]]["label"] in {"SETARA", "BERKAITAN"}]
                        task = {"kind": "coverage", "direction": direction, "component": component, "target_id": target["id"], "target_text": target["text"], "candidates": candidates, "pair_results": related}
                        result = _derive_coverage(target, all_candidates, indexed)
                        failure = None
                        if result is None:
                            result, failure = self._retry("layer3_coverage", task, adapter, validate_coverage)
                            errors += result is None
                        record = result or {"target_id": target["id"], "label": "ERROR", "supporting_ids": [], "covered_aspects": [], "missing_aspects": [], "reason": failure}
                        with self._db() as db:
                            db.execute("INSERT INTO l3_coverage VALUES (?,?,?,?,?,?,?)", (run_id, ordinal, component, direction, target["id"], json.dumps(record, ensure_ascii=False), failure))
                        coverage_results.append({**record, "component": component, "direction": direction})
                        ordinal += 1
            valid = any(p["label"] in PAIR_LABELS for p in pair_results) or any(c["label"] in COVERAGE_LABELS for c in coverage_results)
            status = "SUCCEEDED" if not errors else "PARTIAL" if valid else "FAILED"
            summary = {"pairs": aggregate(pair_results, "label", PAIR_STATUSES), "coverage": {d: aggregate([x for x in coverage_results if x["direction"] == d], "label", COVERAGE_STATUSES) for d, *_ in directions}, "planned_pairs": len(plan_data["pairs"]), "planned_coverage": len(coverage_results), "max_calls_including_retries": plan_data["max_calls_including_retries"]}
            with self._db() as db:
                db.execute("UPDATE l3_runs SET status=?,finished_at=?,summary_json=? WHERE run_id=?", (status, _now(), json.dumps(summary, ensure_ascii=False), run_id))
        except Exception:
            with self._db() as db:
                db.execute("UPDATE l3_runs SET status='FAILED',finished_at=? WHERE run_id=?", (_now(), run_id))
            raise
        return run_id

    def _retry(self, task_name, task, adapter, validator):
        failure = None
        for _ in range(2):
            try:
                return validator(task, adapter.generate_json(task_name, task, config={"authorized": True, "enable_thinking": False, "do_sample": False})), None
            except Exception as error:
                failure = f"{type(error).__name__}: {str(error)[:300]}"
        return None, failure

    def _save_pair(self, run_id, ordinal, pair, record, failure):
        with self._db() as db:
            db.execute("INSERT INTO l3_pairs VALUES (?,?,?,?,?,?,?)", (run_id, ordinal, pair["component"], pair["left_id"], pair["right_id"], json.dumps(record, ensure_ascii=False), failure))

    def latest(self, left_revision: str, right_revision: str):
        with self._db() as db:
            row = db.execute("SELECT run_id,model,status,summary_json FROM l3_runs WHERE left_revision=? AND right_revision=? AND status IN ('SUCCEEDED','PARTIAL') ORDER BY started_at DESC LIMIT 1", (left_revision, right_revision)).fetchone()
            if not row:
                return None
            pairs = db.execute("SELECT result_json,error FROM l3_pairs WHERE run_id=? ORDER BY ordinal", (row[0],)).fetchall()
            coverage = db.execute("SELECT component,direction,result_json,error FROM l3_coverage WHERE run_id=? ORDER BY ordinal", (row[0],)).fetchall()
        return {"run_id": row[0], "model": row[1], "status": row[2], "summary": json.loads(row[3]), "pairs": [{**json.loads(r[0]), "error": r[1]} for r in pairs], "coverage": [{"component": r[0], "direction": r[1], **json.loads(r[2]), "error": r[3]} for r in coverage]}

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database, timeout=10)
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()


def _derive_coverage(target, all_candidates, pair_by_candidate):
    ids = [item["id"] for item in all_candidates]
    if not ids:
        return {"target_id": target["id"], "label": "NE", "supporting_ids": [], "covered_aspects": [], "missing_aspects": [], "reason": "Tidak ada item pembanding tercatat."}
    same = [item_id for item_id in ids if pair_by_candidate[item_id]["label"] == "SETARA"]
    if same:
        return {"target_id": target["id"], "label": "FULL", "supporting_ids": same, "covered_aspects": [{"target_quote": target["text"], "reference_ids": same}], "missing_aspects": [], "reason": "Pasangan SETARA memberi cakupan penuh deterministik."}
    labels = [pair_by_candidate[item_id]["label"] for item_id in ids]
    if any(label in {"NE", "ERROR"} for label in labels):
        return {"target_id": target["id"], "label": "NE", "supporting_ids": [], "covered_aspects": [], "missing_aspects": [], "reason": "Ada pasangan yang belum dapat ditentukan."}
    if all(label == "BERBEDA" for label in labels):
        return {"target_id": target["id"], "label": "NONE", "supporting_ids": [], "covered_aspects": [], "missing_aspects": [target["text"]], "reason": "Semua pasangan dinilai BERBEDA."}
    return None


def _now():
    return datetime.now(timezone.utc).isoformat()
