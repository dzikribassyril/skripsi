"""Explicitly mark old Layer 1 RUNNING rows stale, preserving saved results."""

import argparse
import sqlite3
from datetime import datetime, timedelta, timezone


def mark_stale(database: str, age_hours: float = 6) -> int:
    if age_hours <= 0:
        raise ValueError("age_hours must be positive")
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=age_hours)).isoformat()
    with sqlite3.connect(database) as db:
        cursor = db.execute(
            "UPDATE l1_runs SET status='STALE', finished_at=? WHERE status='RUNNING' AND started_at < ?",
            (datetime.now(timezone.utc).isoformat(), cutoff),
        )
        return cursor.rowcount


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database")
    parser.add_argument("--age-hours", type=float, default=6)
    args = parser.parse_args()
    print(mark_stale(args.database, args.age_hours))
