import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(all(importlib.util.find_spec(p) for p in ("fastapi","langgraph","httpx")), "install API and test dependencies")
class ApiTests(unittest.TestCase):
    def test_reviewer_access_and_idempotent_refund(self):
        from fastapi.testclient import TestClient
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {
            "TRIAGE_DB": str(Path(root)/"api.sqlite"), "TRIAGE_MODEL":"", "REVIEWER_KEY":"demo-reviewer"
        }):
            from api import app
            with TestClient(app) as client:
                headers = {"Idempotency-Key":"api-demo"}
                body = {"customer":"demo-1","message":"Refund my invoice"}
                result = client.post("/tickets",headers=headers,json=body)
                self.assertEqual(result.status_code,200,result.text)
                ticket = result.json()
                self.assertEqual(ticket["status"],"approval")
                endpoint = f"/tickets/{ticket['id']}/decision"
                self.assertEqual(client.post(endpoint,json={"choice":"approve"}).status_code,403)
                reviewer = {"X-Reviewer-Key":"demo-reviewer"}
                self.assertEqual(client.get("/reviews",headers=reviewer).json()[0]["id"],ticket["id"])
                self.assertEqual(client.post(endpoint,headers=reviewer,json={"choice":"approve"}).json()["status"],"closed")
                replay = client.post("/tickets",headers=headers,json=body).json()
                self.assertEqual(replay["id"],ticket["id"])
                self.assertEqual([a["event"] for a in replay["audit"]].count("tool:refund"),1)

