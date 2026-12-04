from __future__ import annotations

from inboxpilot.ai import MockAIProvider
from inboxpilot.database import Database
from inboxpilot.schemas import DecisionRequest, EmailIngest, ProcessingStatus
from inboxpilot.service import EmailService
from inboxpilot.state import can_transition


class FailingMailer:
    def send(self, *args):
        raise TimeoutError("ambiguous local timeout")


def test_ambiguous_delivery_is_not_retried(tmp_path):
    service = EmailService(
        Database(tmp_path / "delivery.db"), MockAIProvider(), FailingMailer()
    )
    record, _ = service.ingest(
        EmailIngest(
            source_message_id="delivery-1",
            sender="person@example.com",
            subject="General question",
            body="What are your opening hours?",
        )
    )
    result = service.approve_and_send(record["id"], DecisionRequest())
    assert result["processing_status"] == "delivery_unknown"
    assert can_transition(ProcessingStatus.DELIVERY_UNKNOWN, ProcessingStatus.ESCALATED)
    assert not can_transition(
        ProcessingStatus.DELIVERY_UNKNOWN, ProcessingStatus.APPROVED
    )
