"""Candidate catalog and search queries for RPS collection."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

COURSES = {
    "ai": ["kecerdasan buatan", "artificial intelligence"],
    "basis-data": ["basis data", "sistem basis data", "database systems"],
    "jaringan-komputer": ["jaringan komputer", "computer networks"],
    "pbo": ["pemrograman berorientasi objek", "object oriented programming"],
    "struktur-data": ["struktur data", "data structures"],
    "algoritma-pemrograman": ["algoritma dan pemrograman", "algoritma pemrograman"],
    "rekayasa-perangkat-lunak": ["rekayasa perangkat lunak", "software engineering"],
    "sistem-operasi": ["sistem operasi", "operating systems"],
    "pemrograman-web": ["pemrograman web", "web programming", "pengembangan web"],
}


def queries(course: str) -> list[str]:
    if course not in COURSES:
        raise ValueError(f"Unknown course group: {course}")
    return [f'"rencana pembelajaran semester" "{name}" CPMK' for name in COURSES[course]]


class Catalog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS candidates (url TEXT PRIMARY KEY, course_group TEXT NOT NULL, source_page TEXT, title TEXT, query TEXT, discovered_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'discovered', metadata TEXT NOT NULL DEFAULT '{}')")

    def add(self, url: str, course_group: str, *, source_page: str | None = None, title: str | None = None, query: str | None = None) -> bool:
        if course_group not in COURSES:
            raise ValueError("Unknown course group")
        parsed = urlsplit(url)
        if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Candidate must be a public HTTP(S) URL")
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("INSERT OR IGNORE INTO candidates (url, course_group, source_page, title, query, discovered_at) VALUES (?, ?, ?, ?, ?, ?)", (url, course_group, source_page, title, query, datetime.now(timezone.utc).isoformat()))
            return cursor.rowcount == 1

    def get(self, url: str) -> dict:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM candidates WHERE url=?", (url,)).fetchone()
        if row is None:
            raise KeyError(url)
        result = dict(row)
        result['metadata'] = json.loads(result['metadata'])
        return result

    def update(self, url: str, status: str, metadata: dict) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("UPDATE candidates SET status=?, metadata=? WHERE url=?", (status, json.dumps(metadata, ensure_ascii=False), url))
            if not cursor.rowcount:
                raise KeyError(url)
