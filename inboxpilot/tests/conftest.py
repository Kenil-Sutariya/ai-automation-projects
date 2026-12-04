from __future__ import annotations

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from inboxpilot.api import create_app
from inboxpilot.config import settings


class RecordingMailer:
    def __init__(self):
        self.messages: list[dict] = []

    def send(self, recipient: str, subject: str, body: str, source_id: str) -> None:
        self.messages.append(
            {
                "recipient": recipient,
                "subject": subject,
                "body": body,
                "source_id": source_id,
            }
        )


@pytest.fixture
def client(tmp_path):
    config = replace(
        settings,
        db_path=tmp_path / "test.db",
        ai_provider="mock",
        outbox_smtp_host="127.0.0.1",
        outbox_smtp_port=1026,
    )
    app = create_app(config)
    with TestClient(app) as test_client:
        mailer = RecordingMailer()
        app.state.service.mailer = mailer
        test_client.mailer = mailer
        yield test_client


@pytest.fixture
def sample_email():
    return {
        "source_message_id": "test-001",
        "sender": "customer@example.com",
        "subject": "Order delivery question",
        "body": "Please help with delivery for order ORD-4242.",
    }
