import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from leadsignal.api import create_app
from leadsignal.models import Analysis
from leadsignal.public_source import SourceError, Wikidata
from leadsignal.store import Store


def claim(value):
    return {"rank": "normal", "mainsnak": {"datavalue": {"value": value}}}


ENTITY = {
    "id": "Q123",
    "labels": {"en": {"value": "Acme Logistics"}},
    "descriptions": {"en": {"value": "Regional parcel delivery company."}},
    "claims": {
        "P452": [claim({"id": "Q77"})],
        "P856": [claim("https://acme.example.com")],
        "P968": [claim("mailto:info@other.example.com"), claim("mailto:office@acme.example.com")],
    },
}


class PipelineTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.database = Path(directory) / "leads.db"
        self.client = self.enterContext(TestClient(create_app(self.database, demo=False, auto=False)))

    def wait_for_stage(self, lead_id, expected, client=None):
        client = client or self.client
        for _ in range(120):
            result = client.get(f"/api/leads/{lead_id}").json()
            if result["pipeline_stage"] == expected:
                return result
            time.sleep(0.025)
        self.fail(f"Expected {expected}, got {result}")

    def test_duplicates_by_domain_and_name(self):
        self.client.post("/api/leads", json={"company_name": "Acme Logistics", "website": "https://www.acme.example.com/about"})
        for payload in [
            {"company_name": "Acme", "website": "http://acme.example.com/"},
            {"company_name": "Acme-Logistics"},
        ]:
            self.assertEqual(self.client.post("/api/leads", json=payload).status_code, 409)
        content = b"company_name,website\nAcme,http://acme.example.com/\nNew Company,\nNew-Company,\n"
        response = self.client.post("/api/leads/import", files={"file": ("sample.csv", content)})
        self.assertEqual(response.json(), {"imported": 1, "duplicates": ["Acme Logistics", "New Company"]})

    def test_discovery_import_verifies_source_and_skips_duplicate(self):
        fake = AsyncMock(side_effect=[{"query": {"search": [{"title": "Q123"}]}}, {"entities": {"Q123": ENTITY}}])
        with patch.object(Wikidata, "get", new=fake):
            results = self.client.get("/api/discovery", params={"q": "logistics"}).json()
        self.assertEqual(results[0]["source_id"], "Q123")
        with patch.object(Wikidata, "entities", new=AsyncMock(return_value={"Q123": ENTITY})):
            first = self.client.post("/api/discovery/import", json={"ids": ["Q123"]})
            second = self.client.post("/api/discovery/import", json={"ids": ["Q123"]})
        self.assertEqual(first.json()["imported"], 1)
        self.assertEqual(second.json(), {"imported": 0, "duplicates": ["Acme Logistics"]})
        saved = self.client.get("/api/leads").json()[0]
        self.assertEqual(saved["source_id"], "Q123")
        self.assertIn("website", saved["sourced_fields"])
        self.assertIsNone(saved["contact_email"])

    def test_processing_failure_retry_enrichment_and_draft(self):
        original = self.client.post("/api/leads", json={
            "company_name": "Acme Logistics", "contact_name": "Jordan",
            "website": "https://acme.example.com", "description": "Reconciles delivery records manually.",
        }).json()
        path = f"/api/leads/{original['id']}"
        with Store(self.database).connect() as db:
            db.execute("UPDATE leads SET source_id = ? WHERE id = ?", ("Q123", original["id"]))
        with patch.object(Wikidata, "entities", new=AsyncMock(side_effect=SourceError("Wikidata offline"))):
            self.assertEqual(self.client.post(f"{path}/process").status_code, 202)
            failed = self.wait_for_stage(original["id"], "failed")
        self.assertEqual(failed["workflow_error"], "Wikidata offline")
        analysis = Analysis(score=82, reasoning="Manual reconciliation is documented.", opportunities=["Flag unmatched delivery records."])
        with (
            patch.object(Wikidata, "entities", new=AsyncMock(side_effect=[
                {"Q123": ENTITY},
                {"Q77": {"labels": {"en": {"value": "Logistics"}}}},
            ])),
            patch("leadsignal.ollama.analyze", new=AsyncMock(return_value=analysis)),
        ):
            self.assertEqual(self.client.post(f"{path}/process").status_code, 202)
            complete = self.wait_for_stage(original["id"], "complete")
        self.assertEqual(complete["attempts"], 2)
        self.assertIsNone(complete["workflow_error"])
        self.assertEqual(complete["contact_email"], "office@acme.example.com")
        self.assertEqual(complete["industry"], "Logistics")
        self.assertEqual(complete["description"], original["description"])
        self.assertEqual(complete["status"], "New")
        self.assertEqual(complete["analysis"]["score"], 82)
        self.assertIn("Hi Jordan", complete["draft"]["body"])
        self.assertIn("flag unmatched delivery records.", complete["draft"]["body"])

    def test_activepieces_handoff_requires_valid_attempt_token(self):
        with patch.dict("os.environ", {"ACTIVEPIECES_WEBHOOK_URL": "http://activepieces/webhook",
                                       "LEADSIGNAL_WORKFLOW_SECRET": "x" * 48}):
            app = create_app(self.database.with_name("workflow.db"), demo=False)
        with TestClient(app) as client:
            dispatch = AsyncMock(return_value=httpx.Response(200, request=httpx.Request("POST", "http://activepieces/webhook")))
            with patch.object(httpx.AsyncClient, "post", new=dispatch):
                lead = client.post("/api/leads", json={"company_name": "Example", "website": "https://example.com"}).json()
                self.wait_for_stage(lead["id"], "awaiting", client)
            payload = dispatch.call_args.kwargs["json"]
            self.assertEqual(payload["lead_id"], lead["id"])
            self.assertEqual(client.post("/api/workflows/callback", json=payload | {"token": "0" * 64}).status_code, 403)
            self.assertEqual(client.get(f"/api/leads/{lead['id']}").json()["pipeline_stage"], "awaiting")
            self.assertEqual(client.post("/api/workflows/callback", json=payload).status_code, 202)
            self.assertEqual(client.post("/api/workflows/callback", json=payload).status_code, 202)
            result = self.wait_for_stage(lead["id"], "complete", client)
            self.assertEqual(result["attempts"], 1)
            self.assertIsNone(result["contact_email"])
            self.assertIn("Hello Example team", result["draft"]["body"])
