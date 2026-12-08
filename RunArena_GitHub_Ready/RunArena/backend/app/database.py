from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .config import settings
from .problems import PROBLEMS


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    with connection() as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS problems (
                id TEXT PRIMARY KEY,
                slug TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                category TEXT NOT NULL,
                tags_json TEXT NOT NULL,
                description TEXT NOT NULL,
                input_format TEXT NOT NULL,
                output_format TEXT NOT NULL,
                constraints_json TEXT NOT NULL,
                examples_json TEXT NOT NULL,
                tests_json TEXT NOT NULL,
                time_limit_ms INTEGER NOT NULL,
                memory_limit_mb INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS submissions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                problem_id TEXT NOT NULL REFERENCES problems(id),
                language TEXT NOT NULL,
                source_code TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                verdict TEXT,
                passed_count INTEGER NOT NULL DEFAULT 0,
                total_count INTEGER NOT NULL DEFAULT 0,
                runtime_ms INTEGER,
                output TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                started_at TEXT,
                finished_at TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_submissions_user_created
                ON submissions(user_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_submissions_queue
                ON submissions(status, created_at);
            """
        )

        seeded = conn.execute("SELECT COUNT(*) AS n FROM problems").fetchone()["n"]
        if seeded == 0:
            for p in PROBLEMS:
                tests = [{"input": item[0], "expected_output": item[1]} for item in p["tests"]]
                conn.execute(
                    """INSERT INTO problems (
                        id, slug, title, difficulty, category, tags_json, description,
                        input_format, output_format, constraints_json, examples_json,
                        tests_json, time_limit_ms, memory_limit_mb
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        p["id"], p["slug"], p["title"], p["difficulty"], p["category"],
                        json.dumps(p["tags"]), p["description"], p["input_format"],
                        p["output_format"], json.dumps(p["constraints"]),
                        json.dumps(p["examples"]), json.dumps(tests),
                        p["time_limit_ms"], p["memory_limit_mb"],
                    ),
                )


def row_to_problem(row: sqlite3.Row, include_tests: bool = False) -> dict:
    result = {
        "id": row["id"], "slug": row["slug"], "title": row["title"],
        "difficulty": row["difficulty"], "category": row["category"],
        "tags": json.loads(row["tags_json"]), "description": row["description"],
        "input_format": row["input_format"], "output_format": row["output_format"],
        "constraints": json.loads(row["constraints_json"]),
        "examples": json.loads(row["examples_json"]),
        "time_limit_ms": row["time_limit_ms"], "memory_limit_mb": row["memory_limit_mb"],
    }
    if include_tests:
        result["tests"] = json.loads(row["tests_json"])
    return result


def get_problem_by_slug(slug: str, include_tests: bool = False) -> dict | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM problems WHERE slug = ?", (slug,)).fetchone()
        return row_to_problem(row, include_tests) if row else None
