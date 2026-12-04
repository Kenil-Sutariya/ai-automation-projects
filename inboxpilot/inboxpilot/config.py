from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _integer(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    environment: str = os.getenv("INBOXPILOT_ENV", "development")
    db_path: Path = Path(os.getenv("INBOXPILOT_DB_PATH", "data/inboxpilot.db"))
    ai_provider: str = os.getenv("INBOXPILOT_AI_PROVIDER", "mock")
    ollama_url: str = os.getenv("INBOXPILOT_OLLAMA_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("INBOXPILOT_OLLAMA_MODEL", "qwen2.5:3b")
    mailpit_inbox_api: str = os.getenv(
        "INBOXPILOT_MAILPIT_INBOX_API", "http://127.0.0.1:8025"
    )
    outbox_smtp_host: str = os.getenv("INBOXPILOT_OUTBOX_SMTP_HOST", "127.0.0.1")
    outbox_smtp_port: int = _integer("INBOXPILOT_OUTBOX_SMTP_PORT", 1026)
    api_url: str = os.getenv("INBOXPILOT_API_URL", "http://127.0.0.1:8000")
    ai_timeout_seconds: int = _integer("INBOXPILOT_AI_TIMEOUT_SECONDS", 45)
    ai_retries: int = _integer("INBOXPILOT_AI_RETRIES", 1)


settings = Settings()
