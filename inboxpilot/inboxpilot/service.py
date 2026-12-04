from __future__ import annotations

import smtplib
import time

from .ai import AIProvider
from .database import Database
from .mailer import LocalMailpitSender, send_approved_email
from .routing import route_department
from .schemas import DecisionRequest, EmailIngest


class EmailService:
    def __init__(self, db: Database, ai: AIProvider, mailer: LocalMailpitSender):
        self.db = db
        self.ai = ai
        self.mailer = mailer

    def ingest(self, payload: EmailIngest) -> tuple[dict, bool]:
        record, created = self.db.create_received(payload)
        if not created:
            return record, False
        self.db.mark_processing(record["id"])
        started = time.perf_counter()
        try:
            classification = self.ai.classify(
                payload.sender, payload.subject, payload.body
            )
            latency = (time.perf_counter() - started) * 1000
            record = self.db.save_classification(
                record["id"],
                classification,
                route_department(classification.category),
                self.ai.model_name,
                self.ai.is_mock,
                latency,
            )
            return record, True
        except Exception as exc:
            latency = (time.perf_counter() - started) * 1000
            return self.db.mark_failed(record["id"], str(exc), latency), True

    def approve_and_send(self, email_id: int, decision: DecisionRequest) -> dict:
        existing = self.db.get(email_id)
        if not existing:
            raise KeyError(email_id)
        if existing.get("category") == "spam":
            raise PermissionError("spam cannot be approved or sent")
        draft = (
            decision.draft_response
            if decision.draft_response is not None
            else existing.get("draft_response")
        )
        if not draft or not draft.strip():
            raise ValueError("draft response is empty")
        approved = self.db.approve(email_id, decision.actor, draft)
        try:
            send_approved_email(approved, self.mailer)
            return self.db.mark_sent(email_id)
        except (smtplib.SMTPException, OSError, TimeoutError) as exc:
            return self.db.mark_delivery_unknown(
                email_id, f"Delivery outcome uncertain: {exc}"
            )
