from __future__ import annotations


def ingest(client, payload):
    response = client.post("/emails/ingest", json=payload)
    assert response.status_code == 201
    return response.json()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["mode"] == "local-demo"


def test_local_frontend_cors(client):
    response = client.options(
        "/emails",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"


def test_ingest_is_idempotent(client, sample_email):
    first = ingest(client, sample_email)
    second = ingest(client, sample_email)
    assert first["created"] is True
    assert second["created"] is False
    assert first["email"]["id"] == second["email"]["id"]
    assert client.get("/metrics").json()["duplicate_records"] == 0


def test_approval_edits_draft_and_sends_only_locally(client, sample_email):
    email_id = ingest(client, sample_email)["email"]["id"]
    response = client.post(
        f"/emails/{email_id}/approve",
        json={"draft_response": "Reviewed local response", "actor": "tester"},
    )
    assert response.status_code == 200
    assert response.json()["processing_status"] == "sent"
    assert response.json()["draft_response"] == "Reviewed local response"
    assert len(client.mailer.messages) == 1
    assert client.get("/metrics").json()["unauthorized_sends"] == 0


def test_repeated_approval_is_prevented(client, sample_email):
    email_id = ingest(client, sample_email)["email"]["id"]
    assert client.post(f"/emails/{email_id}/approve", json={}).status_code == 200
    repeated = client.post(f"/emails/{email_id}/approve", json={})
    assert repeated.status_code == 409
    assert len(client.mailer.messages) == 1


def test_rejection_and_escalation_do_not_send(client, sample_email):
    first = ingest(client, sample_email)["email"]["id"]
    assert (
        client.post(
            f"/emails/{first}/reject", json={"reason": "not appropriate"}
        ).status_code
        == 200
    )
    second_payload = {**sample_email, "source_message_id": "test-002"}
    second = ingest(client, second_payload)["email"]["id"]
    assert (
        client.post(
            f"/emails/{second}/escalate", json={"reason": "needs specialist"}
        ).status_code
        == 200
    )
    assert client.mailer.messages == []


def test_spam_cannot_be_approved(client):
    result = ingest(
        client,
        {
            "source_message_id": "spam-001",
            "sender": "spam@example.com",
            "subject": "Lottery",
            "body": "Click here to claim free money from the lottery.",
        },
    )
    response = client.post(
        f"/emails/{result['email']['id']}/approve", json={"draft_response": "No"}
    )
    assert response.status_code == 403
    assert client.mailer.messages == []


def test_filters_history_and_metrics(client, sample_email):
    email_id = ingest(client, sample_email)["email"]["id"]
    listing = client.get("/emails", params={"category": "customer_support"})
    assert listing.status_code == 200 and len(listing.json()) == 1
    detail = client.get(f"/emails/{email_id}").json()
    assert [event["event_type"] for event in detail["history"]] == [
        "ingested",
        "processing",
        "classified",
    ]
    metrics = client.get("/metrics").json()
    assert metrics["pending_approvals"] == 1
