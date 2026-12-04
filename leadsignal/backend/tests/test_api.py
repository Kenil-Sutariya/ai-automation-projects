import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from leadsignal.api import create_app
from leadsignal.models import Analysis
from leadsignal.ollama import InferenceError


class LeadAPITest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.database = Path(directory) / "leads.db"
        self.client = self.enterContext(TestClient(create_app(self.database, demo=False, auto=False)))

    def create_lead(self):
        response = self.client.post("/api/leads", json={"company_name": "Acme", "description": "Reconciles invoices manually."})
        self.assertEqual(response.status_code, 201)
        return response.json()

    def test_create_validate_and_update(self):
        invalid = self.client.post("/api/leads", json={"company_name": " ", "website": "javascript:alert(1)"})
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(self.client.get("/api/leads/100").status_code, 404)
        lead = self.create_lead()
        self.assertIsNone(lead["contact_email"])
        self.assertIsNone(lead["website"])
        path = f"/api/leads/{lead['id']}"
        self.assertEqual(self.client.patch(path, json={"status": "Qualified"}).status_code, 200)
        self.assertEqual(self.client.get(path).json()["status"], "Qualified")
        with TestClient(create_app(self.database, demo=False, auto=False)) as restarted:
            self.assertEqual(restarted.get(path).json()["status"], "Qualified")

    def test_csv_import_is_atomic(self):
        invalid = b"company_name,contact_email\nFirst,\nSecond,invalid"
        response = self.client.post("/api/leads/import", files={"file": ("leads.csv", invalid)})
        self.assertEqual(response.status_code, 422)
        self.assertIn("Line 3", response.json()["detail"])
        self.assertEqual(self.client.get("/api/leads").json(), [])
        valid = b'\xef\xbb\xbfcompany_name,description\n"Smith, Inc.","Checks orders manually."\n'
        response = self.client.post("/api/leads/import", files={"file": ("leads.csv", valid)})
        self.assertEqual(response.json(), {"imported": 1, "duplicates": []})
        self.assertEqual(self.client.get("/api/leads").json()[0]["company_name"], "Smith, Inc.")

    def test_analysis_is_saved_and_failure_keeps_previous_score(self):
        lead = self.create_lead()
        path = f"/api/leads/{lead['id']}"
        result = Analysis(score=81, reasoning="Manual reconciliation is described.", opportunities=["Flag reconciliation exceptions."])
        with patch("leadsignal.ollama.analyze", new=AsyncMock(return_value=result)):
            response = self.client.post(f"{path}/analyze")
            self.assertEqual(response.status_code, 200)
        with patch("leadsignal.ollama.analyze", new=AsyncMock(side_effect=InferenceError("Unavailable"))):
            self.assertEqual(self.client.post(f"{path}/analyze").status_code, 503)
        self.assertEqual(self.client.get(path).json()["analysis"], result.model_dump())
        self.assertEqual(self.client.get(path).json()["status"], "New")

    def test_invalid_ollama_output_is_rejected(self):
        lead = self.create_lead()
        ollama_response = httpx.Response(200, json={"message": {"content": '{"score":101,"reasoning":"Invalid score","opportunities":[]}'}})
        transport = httpx.MockTransport(lambda request: ollama_response)
        client = httpx.AsyncClient(base_url="http://ollama", transport=transport)
        with patch("leadsignal.ollama.httpx.AsyncClient", return_value=client):
            response = self.client.post(f"/api/leads/{lead['id']}/analyze")
        self.assertEqual(response.status_code, 503)
        self.assertIsNone(self.client.get(f"/api/leads/{lead['id']}").json()["analysis"])

    def test_demo_seed_runs_once(self):
        for _ in range(2):
            with TestClient(create_app(self.database, demo=True)) as app:
                self.assertEqual(len(app.get("/api/leads").json()), 8)
