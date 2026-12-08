from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from .auth import create_access_token, current_user, hash_password, verify_password
from .config import settings
from .database import connection, init_db, row_to_problem, utc_now
from .schemas import AuthResponse, LoginRequest, RegisterRequest, SubmissionRequest

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="RunArena API",
    description="Secure, asynchronous code evaluation platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


def public_submission(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "problem_id": row["problem_id"],
        "problem_title": row["problem_title"] if "problem_title" in row.keys() else None,
        "language": row["language"],
        "status": row["status"],
        "verdict": row["verdict"],
        "passed_count": row["passed_count"],
        "total_count": row["total_count"],
        "runtime_ms": row["runtime_ms"],
        "output": row["output"],
        "error": row["error"],
        "created_at": row["created_at"],
        "finished_at": row["finished_at"],
    }


@app.get("/api/health")
def health() -> dict:
    try:
        with connection() as conn:
            conn.execute("SELECT 1").fetchone()
        return {"status": "ok", "service": "runarena-api"}
    except sqlite3.Error:
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    username = payload.username.strip()
    if not 3 <= len(username) <= 24:
        raise HTTPException(status_code=422, detail="Username must contain 3–24 characters.")
    if len(payload.password) < 10:
        raise HTTPException(status_code=422, detail="Password must contain at least 10 characters.")
    user_id = str(uuid.uuid4())
    created_at = utc_now()
    try:
        with connection() as conn:
            conn.execute(
                "INSERT INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (user_id, username, hash_password(payload.password), created_at),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="That username is already taken.")
    user = {"id": user_id, "username": username, "created_at": created_at}
    return {"access_token": create_access_token(user_id), "token_type": "bearer", "user": user}


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    with connection() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, created_at FROM users WHERE username = ?",
            (payload.username.strip(),),
        ).fetchone()
    if row is None or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    user = {"id": row["id"], "username": row["username"], "created_at": row["created_at"]}
    return {"access_token": create_access_token(row["id"]), "token_type": "bearer", "user": user}


@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return user


@app.get("/api/problems")
def list_problems(
    search: str = Query(default="", max_length=80),
    difficulty: str = Query(default="All", pattern="^(All|Easy|Medium|Hard)$"),
):
    query = "SELECT * FROM problems"
    conditions: list[str] = []
    args: list[Any] = []
    if difficulty != "All":
        conditions.append("difficulty = ?")
        args.append(difficulty)
    if search.strip():
        term = f"%{search.strip()}%"
        conditions.append("(title LIKE ? OR category LIKE ? OR tags_json LIKE ?)")
        args.extend([term, term, term])
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY CASE difficulty WHEN 'Easy' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, title"
    with connection() as conn:
        rows = conn.execute(query, args).fetchall()
    return {"items": [row_to_problem(row) for row in rows], "total": len(rows)}


@app.get("/api/problems/{slug}")
def get_problem(slug: str):
    with connection() as conn:
        row = conn.execute("SELECT * FROM problems WHERE slug = ?", (slug,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Problem not found.")
    return row_to_problem(row)


@app.post("/api/submissions", status_code=status.HTTP_202_ACCEPTED)
def create_submission(payload: SubmissionRequest, user: dict = Depends(current_user)):
    if len(payload.source_code.encode("utf-8")) > settings.max_source_bytes:
        raise HTTPException(status_code=413, detail=f"Source code exceeds {settings.max_source_bytes} bytes.")

    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            problem = conn.execute("SELECT id FROM problems WHERE slug = ?", (payload.problem_slug,)).fetchone()
            if problem is None:
                raise HTTPException(status_code=404, detail="Problem not found.")
            active = conn.execute(
                "SELECT COUNT(*) AS n FROM submissions WHERE user_id = ? AND status IN ('queued', 'running')",
                (user["id"],),
            ).fetchone()["n"]
            if active >= settings.max_active_submissions:
                raise HTTPException(status_code=429, detail="You already have several submissions in the judging queue.")
            recent = conn.execute(
                "SELECT COUNT(*) AS n FROM submissions WHERE user_id = ? AND created_at >= ?",
                (user["id"], (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(timespec="seconds")),
            ).fetchone()["n"]
            if recent >= settings.max_submissions_per_minute:
                raise HTTPException(status_code=429, detail="Submission rate limit reached. Try again in a minute.")

            submission_id = str(uuid.uuid4())
            created_at = utc_now()
            conn.execute(
                """INSERT INTO submissions (id, user_id, problem_id, language, source_code, status, created_at)
                   VALUES (?, ?, ?, ?, ?, 'queued', ?)""",
                (submission_id, user["id"], problem["id"], payload.language, payload.source_code, created_at),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    return {"id": submission_id, "status": "queued", "created_at": created_at}


@app.get("/api/submissions")
def list_submissions(
    limit: int = Query(default=20, ge=1, le=100),
    user: dict = Depends(current_user),
):
    with connection() as conn:
        rows = conn.execute(
            """SELECT s.*, p.title AS problem_title
               FROM submissions s JOIN problems p ON p.id = s.problem_id
               WHERE s.user_id = ? ORDER BY s.created_at DESC LIMIT ?""",
            (user["id"], limit),
        ).fetchall()
    return {"items": [public_submission(row) for row in rows]}


@app.get("/api/submissions/{submission_id}")
def get_submission(submission_id: str, user: dict = Depends(current_user)):
    with connection() as conn:
        row = conn.execute(
            """SELECT s.*, p.title AS problem_title
               FROM submissions s JOIN problems p ON p.id = s.problem_id
               WHERE s.id = ? AND s.user_id = ?""",
            (submission_id, user["id"]),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Submission not found.")
    return public_submission(row)
