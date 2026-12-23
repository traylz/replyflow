import json
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from app.api import create_app, ROOT

FIXTURE = json.loads((ROOT / "backend/fixtures/bridge.json").read_text())


class InboxTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = str(Path(tmp.name) / "review.sqlite")
        self.api = self.enterContext(TestClient(create_app(self.path)))
        self.jo = self.register("jo@lumen.example")

    def register(self, address):
        result = self.api.post("/api/register", json={
            "address": address, "password": "fixture passphrase only"})
        self.assertEqual(result.status_code, 201)
        headers = {"Authorization": "Bearer " + result.json()["token"]}
        state = self.api.post("/api/connect", headers=headers).json()
        self.api.post("/api/consent", headers=headers, json=state).raise_for_status()
        return headers

    def enable(self):
        result = self.api.put("/api/preferences", headers=self.jo, json={
            "enabled": True, "instructions": "Keep it short."})
        self.assertTrue(result.is_success)

    def receive(self):
        self.assertEqual(self.api.post("/events/inbox", json=FIXTURE).status_code, 202)
        return self.api.get("/api/messages", headers=self.jo).json()

    def test_connected_mailbox_starts_paused(self):
        inbox = self.receive()
        self.assertEqual(inbox[0]["replies"], 0)
        self.assertEqual(inbox[0]["sender"], FIXTURE["message"]["sender"])

    def test_recorded_delivery_retry(self):
        self.enable()
        first = self.receive()
        self.assertEqual(first[0]["replies"], 1)
        self.assertEqual(self.receive(), first)
        msg = self.api.get("/api/messages/" + first[0]["id"], headers=self.jo).json()
        self.assertEqual(msg["replies"][0]["destination"], FIXTURE["message"]["sender"])

    def test_dashboard_ownership(self):
        item = self.receive()[0]
        kit = self.register("kit@north.example")
        self.assertEqual(self.api.get("/api/messages", headers=kit).json(), [])
        other = self.api.get("/api/messages/" + item["id"], headers=kit)
        self.assertEqual(other.status_code, 404)

    def test_preview_does_not_send(self):
        self.enable()
        data = {"subject": "New times", "body": "Is 2 pm OK?"}
        preview = self.api.post("/api/preview", headers=self.jo, json=data)
        self.assertTrue(preview.json()["text"])
        self.assertEqual(self.api.get("/api/messages", headers=self.jo).json(), [])

    def test_revoked_session(self):
        self.assertEqual(self.api.post("/api/logout", headers=self.jo).status_code, 204)
        self.assertEqual(self.api.get("/api/me", headers=self.jo).status_code, 401)


if __name__ == "__main__":
    unittest.main()
