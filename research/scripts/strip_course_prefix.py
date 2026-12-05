"""Strip the literal 'processed-course-003-' prefix from stored IDs."""

import json
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / "data" / "rps_analyzer.sqlite3"
PREFIX = "processed-course-003-"


def rewrite(value):
    if isinstance(value, str):
        return value.replace(PREFIX, "")
    if isinstance(value, list):
        return [rewrite(item) for item in value]
    if isinstance(value, dict):
        return {rewrite(key): rewrite(item) for key, item in value.items()}
    return value


def load(text):
    return json.loads(text) if text else None


def main() -> None:
    conn = sqlite3.connect(DB)
    for rowid, raw in conn.execute("select rowid, payload_json from rps_snapshot where payload_json like ?", (f"%{PREFIX}%",)).fetchall():
        conn.execute("update rps_snapshot set payload_json=? where rowid=?",
                     (json.dumps(rewrite(json.loads(raw)), ensure_ascii=False), rowid))
    for rowid, item_id, criteria in conn.execute(
            "select rowid, item_id, criteria_json from l1_item_results where item_id like ? or criteria_json like ?",
            (f"%{PREFIX}%", f"%{PREFIX}%")).fetchall():
        conn.execute("update l1_item_results set item_id=?, criteria_json=? where rowid=?",
                     (item_id.replace(PREFIX, ""),
                      json.dumps(rewrite(load(criteria)), ensure_ascii=False) if criteria else criteria,
                      rowid))
    for rowid, result in conn.execute(
            "select rowid, result_json from l2_results where result_json like ?", (f"%{PREFIX}%",)).fetchall():
        conn.execute("update l2_results set result_json=? where rowid=?",
                     (json.dumps(rewrite(json.loads(result)), ensure_ascii=False), rowid))
    conn.commit()
    remaining = sum(
        conn.execute(f"select count(*) from {table} where {col} like ?", (f"%{PREFIX}%",)).fetchone()[0]
        for table, col in (("rps_snapshot", "payload_json"), ("l1_item_results", "item_id"),
                           ("l1_item_results", "criteria_json"), ("l2_results", "result_json")))
    print(f"remaining rows with prefix: {remaining}")
    conn.close()


if __name__ == "__main__":
    main()