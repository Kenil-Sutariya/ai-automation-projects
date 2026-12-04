from __future__ import annotations

import httpx

from inboxpilot.mailpit import MailpitClient


def test_mailpit_message_conversion():
    payload = MailpitClient.to_ingest(
        {
            "ID": "mailpit-1",
            "From": {"Address": "sender@example.com"},
            "Subject": "Hello",
            "Text": "Body",
            "Created": "2026-12-03T10:00:00Z",
        }
    )
    assert payload.source_message_id == "mailpit-1"
    assert payload.sender == "sender@example.com"
    assert payload.body == "Body"


def test_mailpit_connectivity_contract(monkeypatch):
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"messages": [{"ID": "one"}]}

    class Client:
        def __init__(self, *args, **kwargs):
            assert kwargs["timeout"] == 2

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def get(self, url, params):
            assert url == "http://127.0.0.1:8025/api/v1/messages"
            assert params == {"limit": 5}
            return Response()

    monkeypatch.setattr(httpx, "Client", Client)
    assert MailpitClient("http://127.0.0.1:8025", timeout=2).list_messages(5) == [
        {"ID": "one"}
    ]
