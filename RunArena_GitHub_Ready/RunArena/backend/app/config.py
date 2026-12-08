from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_path: str = os.getenv("DATABASE_PATH", "/data/runarena.db")
    secret_key: str = os.getenv("SECRET_KEY", "development-only-change-this-secret-key-32chars")
    token_minutes: int = int(os.getenv("TOKEN_MINUTES", "720"))
    runner_image: str = os.getenv("RUNNER_IMAGE", "runarena-sandbox:1.0")
    max_source_bytes: int = int(os.getenv("MAX_SOURCE_BYTES", "50000"))
    max_active_submissions: int = int(os.getenv("MAX_ACTIVE_SUBMISSIONS", "3"))
    max_submissions_per_minute: int = int(os.getenv("MAX_SUBMISSIONS_PER_MINUTE", "12"))
    worker_poll_seconds: float = float(os.getenv("WORKER_POLL_SECONDS", "1.0"))
    environment: str = os.getenv("ENVIRONMENT", "development")


settings = Settings()

if settings.environment == "production" and (settings.secret_key.startswith("development-only") or settings.secret_key.startswith("replace-this") or len(settings.secret_key) < 32):
    raise RuntimeError("Set a strong SECRET_KEY before running in production.")
