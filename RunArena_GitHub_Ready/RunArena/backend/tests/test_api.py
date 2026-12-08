from dataclasses import replace

from fastapi.testclient import TestClient

import app.database as database
from app.main import app


def test_auth_problem_catalog_and_submission_ownership(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "settings", replace(database.settings, database_path=str(tmp_path / "test.db")))
    with TestClient(app) as client:
        response = client.post("/api/auth/register", json={"username": "arena_user", "password": "correct-horse-battery"})
        assert response.status_code == 201
        token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["username"] == "arena_user"

        problems = client.get("/api/problems")
        assert problems.status_code == 200
        assert problems.json()["total"] >= 5
        detail = client.get("/api/problems/two-sum")
        assert detail.status_code == 200
        assert "tests" not in detail.json(), "hidden judge cases must never be exposed by the API"

        created = client.post("/api/submissions", headers=headers, json={
            "problem_slug": "two-sum", "language": "python", "source_code": "print('0 1')"
        })
        assert created.status_code == 202
        submission_id = created.json()["id"]
        status_response = client.get(f"/api/submissions/{submission_id}", headers=headers)
        assert status_response.status_code == 200
        assert status_response.json()["status"] == "queued"

        other = client.post("/api/auth/register", json={"username": "another_user", "password": "correct-horse-battery"})
        other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
        hidden = client.get(f"/api/submissions/{submission_id}", headers=other_headers)
        assert hidden.status_code == 404


def test_duplicate_user_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "settings", replace(database.settings, database_path=str(tmp_path / "dupe.db")))
    with TestClient(app) as client:
        payload = {"username": "same_user", "password": "correct-horse-battery"}
        assert client.post("/api/auth/register", json=payload).status_code == 201
        assert client.post("/api/auth/register", json=payload).status_code == 409


def test_worker_claims_each_queued_submission_once(tmp_path, monkeypatch):
    from app.auth import hash_password
    from app.database import init_db, connection, utc_now
    from app.worker import claim_next
    import uuid

    monkeypatch.setattr(database, "settings", replace(database.settings, database_path=str(tmp_path / "queue.db")))
    init_db()
    user_id = str(uuid.uuid4())
    with connection() as conn:
        conn.execute("INSERT INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
                     (user_id, "queue_user", hash_password("correct-horse-battery"), utc_now()))
        conn.execute("INSERT INTO submissions (id, user_id, problem_id, language, source_code, status, created_at) VALUES (?, ?, ?, ?, ?, 'queued', ?)",
                     ("job-1", user_id, "two-sum", "python", "print('0 1')", utc_now()))

    claimed = claim_next()
    assert claimed["id"] == "job-1"
    assert claimed["status"] == "running"
    assert claim_next() is None


def test_worker_processes_claimed_job_and_persists_final_verdict(tmp_path, monkeypatch):
    from app.database import init_db, connection, utc_now
    from app.worker import claim_next, process_one
    from app.judge import ExecutionResult
    import uuid

    monkeypatch.setattr(database, "settings", replace(database.settings, database_path=str(tmp_path / "worker.db")))
    init_db()
    user_id = str(uuid.uuid4())
    with connection() as conn:
        conn.execute("INSERT INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
                     (user_id, "worker_user", "hash", utc_now()))
        conn.execute("INSERT INTO submissions (id, user_id, problem_id, language, source_code, status, created_at) VALUES (?, ?, ?, ?, ?, 'queued', ?)",
                     ("job-2", user_id, "two-sum", "python", "", utc_now()))

    job = claim_next()
    class PassingRunner:
        def execute(self, **kwargs):
            expected = {
                "4 9\n2 7 11 15\n": "0 1",
                "3 6\n3 2 4\n": "1 2",
                "5 0\n-3 4 3 90 -4\n": "0 2",
                "6 8\n1 5 3 7 2 6\n": "1 2",
                "2 10\n5 5\n": "0 1",
            }[kwargs["input_text"]]
            return ExecutionResult(0, expected, "", False, 5)

    process_one(job, PassingRunner())
    with connection() as conn:
        row = conn.execute("SELECT status, verdict, passed_count, total_count FROM submissions WHERE id = 'job-2'").fetchone()
    assert tuple(row) == ("finished", "Accepted", 5, 5)
