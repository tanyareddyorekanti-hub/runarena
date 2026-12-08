from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timedelta, timezone

from .config import settings
from .database import connection, init_db, utc_now
from .judge import DockerSandbox, evaluate_submission

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [judge-worker] %(message)s")
logger = logging.getLogger("runarena.worker")


def claim_next() -> dict | None:
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM submissions WHERE status = 'queued' ORDER BY created_at ASC LIMIT 1"
        ).fetchone()
        if row is None:
            conn.commit()
            return None
        now = utc_now()
        conn.execute(
            "UPDATE submissions SET status = 'running', started_at = ? WHERE id = ? AND status = 'queued'",
            (now, row["id"]),
        )
        conn.commit()
        result = dict(row)
        result["status"] = "running"
        result["started_at"] = now
        return result


def finish(submission_id: str, result: dict) -> None:
    with connection() as conn:
        conn.execute(
            """UPDATE submissions SET status = 'finished', verdict = ?, passed_count = ?,
               total_count = ?, runtime_ms = ?, output = ?, error = ?, finished_at = ?
               WHERE id = ?""",
            (
                result["verdict"], result["passed_count"], result["total_count"],
                result["runtime_ms"], result.get("output", ""), result.get("error", ""),
                utc_now(), submission_id,
            ),
        )


def fail(submission_id: str, message: str) -> None:
    with connection() as conn:
        conn.execute(
            """UPDATE submissions SET status = 'finished', verdict = 'System Error',
               error = ?, finished_at = ? WHERE id = ?""",
            (message[:2000], utc_now(), submission_id),
        )


def process_one(job: dict, sandbox: DockerSandbox) -> None:
    logger.info("Judging submission %s (%s)", job["id"], job["language"])
    with connection() as conn:
        problem_row = conn.execute("SELECT * FROM problems WHERE id = ?", (job["problem_id"],)).fetchone()
    if problem_row is None:
        fail(job["id"], "Problem definition is missing.")
        return
    problem = dict(problem_row)
    import json
    tests = json.loads(problem["tests_json"])
    try:
        result = evaluate_submission(
            source_code=job["source_code"],
            language=job["language"],
            tests=tests,
            time_limit_ms=problem["time_limit_ms"],
            memory_limit_mb=problem["memory_limit_mb"],
            runner=sandbox,
        )
        finish(job["id"], result)
        logger.info("Submission %s => %s (%s/%s)", job["id"], result["verdict"], result["passed_count"], result["total_count"])
    except Exception as exc:
        logger.exception("Submission %s failed", job["id"])
        fail(job["id"], f"Judge worker error: {type(exc).__name__}. Check worker logs and sandbox image.")


def recover_stale_jobs() -> None:
    threshold = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(timespec="seconds")
    with connection() as conn:
        conn.execute(
            """UPDATE submissions SET status = 'finished', verdict = 'System Error',
               error = 'Judge worker stopped while processing this submission. Please resubmit.',
               finished_at = ? WHERE status = 'running' AND started_at < ?""",
            (utc_now(), threshold),
        )


def main() -> None:
    init_db()
    sandbox = DockerSandbox(settings.runner_image)
    logger.info("RunArena judge worker online. Sandbox image: %s", settings.runner_image)
    while True:
        try:
            recover_stale_jobs()
            job = claim_next()
            if job is None:
                time.sleep(settings.worker_poll_seconds)
                continue
            process_one(job, sandbox)
        except KeyboardInterrupt:
            logger.info("Worker shutting down")
            break
        except Exception:
            logger.exception("Worker loop error")
            time.sleep(2)


if __name__ == "__main__":
    main()
