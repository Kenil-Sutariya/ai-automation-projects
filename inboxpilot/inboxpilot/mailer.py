from __future__ import annotations

import smtplib
from email.message import EmailMessage


class LocalMailpitSender:
    """SMTP sender restricted to a loopback Mailpit destination."""

    def __init__(self, host: str, port: int):
        if host not in {"127.0.0.1", "localhost", "::1", "mailpit-outbox"}:
            raise ValueError("outbox SMTP host must be local Mailpit")
        if not 1 <= port <= 65535:
            raise ValueError("invalid SMTP port")
        self.host = host
        self.port = port

    def send(self, recipient: str, subject: str, body: str, source_id: str) -> None:
        message = EmailMessage()
        message["From"] = "inboxpilot@example.com"
        message["To"] = recipient
        message["Subject"] = f"Re: {subject}" if subject else "Re: Your message"
        message["X-InboxPilot-Source-ID"] = source_id
        message.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=10) as smtp:
            smtp.send_message(message)


def send_approved_email(record: dict, sender: LocalMailpitSender) -> None:
    if (
        record.get("processing_status") != "approved"
        or record.get("approval_status") != "approved"
    ):
        raise PermissionError("email must be approved before delivery")
    if record.get("category") == "spam":
        raise PermissionError("spam replies are prohibited")
    if not record.get("draft_response", "").strip():
        raise ValueError("approved draft cannot be empty")
    sender.send(
        record["sender"],
        record["subject"],
        record["draft_response"],
        record["source_message_id"],
    )
