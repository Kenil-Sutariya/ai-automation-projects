from __future__ import annotations

import pytest

from inboxpilot.mailer import LocalMailpitSender, send_approved_email
from inboxpilot.routing import route_department
from inboxpilot.schemas import Category


def test_deterministic_routing():
    assert route_department(Category.INVOICE_PAYMENT) == "Finance"
    assert route_department(Category.SPAM) == "Quarantine"


def test_mailer_rejects_non_local_hosts():
    with pytest.raises(ValueError, match="local Mailpit"):
        LocalMailpitSender("smtp.example.com", 25)


def test_delivery_requires_backend_approval():
    class Sender:
        def send(self, *args):
            raise AssertionError("must not send")

    with pytest.raises(PermissionError):
        send_approved_email(
            {
                "processing_status": "pending_approval",
                "approval_status": "pending",
                "category": "customer_support",
                "draft_response": "draft",
            },
            Sender(),
        )


def test_spam_never_sends_even_if_record_is_tampered():
    class Sender:
        def send(self, *args):
            raise AssertionError("must not send")

    with pytest.raises(PermissionError, match="spam"):
        send_approved_email(
            {
                "processing_status": "approved",
                "approval_status": "approved",
                "category": "spam",
                "draft_response": "bad idea",
            },
            Sender(),
        )
