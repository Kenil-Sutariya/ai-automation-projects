from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parseaddr
from typing import Any

import httpx

from .schemas import EmailIngest


class MailpitClient:
    def __init__(self, base_url: str, timeout: float = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def list_messages(self, limit: int = 100) -> list[dict[str, Any]]:
        with httpx.Client(timeout=self.timeout) as client:
            response = client.get(
                f"{self.base_url}/api/v1/messages", params={"limit": limit}
            )
            response.raise_for_status()
        data = response.json()
        return data.get("messages", data.get("Messages", []))

    def get_message(self, message_id: str) -> dict[str, Any]:
        with httpx.Client(timeout=self.timeout) as client:
            response = client.get(f"{self.base_url}/api/v1/message/{message_id}")
            response.raise_for_status()
        return response.json()

    @staticmethod
    def to_ingest(message: dict[str, Any]) -> EmailIngest:
        sender_value = message.get("From") or message.get("from") or {}
        if isinstance(sender_value, dict):
            sender = (
                sender_value.get("Address")
                or sender_value.get("address")
                or "unknown@example.com"
            )
        else:
            sender = parseaddr(str(sender_value))[1] or "unknown@example.com"
        message_id = str(
            message.get("ID") or message.get("id") or message.get("MessageID") or ""
        ).strip()
        if not message_id:
            raise ValueError("Mailpit message is missing an ID")
        body = (
            message.get("Text")
            or message.get("text")
            or message.get("HTML")
            or message.get("html")
            or ""
        )
        received = message.get("Created") or message.get("created")
        try:
            received_at = (
                datetime.fromisoformat(str(received).replace("Z", "+00:00"))
                if received
                else datetime.now(timezone.utc)
            )
        except ValueError:
            received_at = datetime.now(timezone.utc)
        return EmailIngest(
            source_message_id=message_id,
            sender=sender,
            subject=str(message.get("Subject") or message.get("subject") or ""),
            body=str(body),
            received_at=received_at,
        )
