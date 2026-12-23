import json
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.api import ROOT, create_app
from app.database import transaction
from app.lifecycle import sweep

SAMPLE = json.loads((ROOT / "backend/fixtures/bridge.json").read_text())


class DashboardTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = str(Path(temp) / "accounts.sqlite")
        self.client = self.enterContext(TestClient(create_app(self.path)))
        self.owner = self.open_account("jo@lumen.example")

    def open_account(self, email):
        session = self.client.post("/api/register", json={
            "address": email, "password": "temporary sample passphrase"})
        headers = {"Authorization": "Bearer " + session.json()["token"]}
        state = self.client.post("/api/connect", headers=headers).json()
        self.client.post("/api/consent", headers=headers, json=state).raise_for_status()
        self.client.put("/api/preferences", headers=headers,
                        json={"enabled": True, "instructions": "Be brief."}).raise_for_status()
        return headers

    def read(self, path):
        response = self.client.get("/api/" + path, headers=self.owner)
        response.raise_for_status()
        return response.json()

    def setup_review(self):
        self.client.put("/api/rules", headers=self.owner, json={
            "delivery": "review", "signoff": "Kind regards"}).raise_for_status()
        self.client.post("/events/inbox", json=SAMPLE).raise_for_status()
        self.assertEqual(self.read("messages")[0]["replies"], 0)
        return self.read("drafts")[0]

    def test_approval_belongs_to_owner_and_is_final(self):
        draft = self.setup_review()
        self.assertTrue(draft["proposed"].endswith("Kind regards"))
        url = "/api/drafts/" + draft["id"]
        other = self.open_account("kit@north.example")
        for headers, status in [(other, 404), (self.owner, 200), (self.owner, 404)]:
            result = self.client.post(url, headers=headers, json={"action": "approve"})
            self.assertEqual(result.status_code, status)
        self.assertEqual(self.read("drafts"), [])
        self.assertEqual(self.read("messages")[0]["replies"], 1)

    def test_mute_is_rechecked_at_approval(self):
        draft = self.setup_review()
        self.client.put("/api/rules", headers=self.owner, json={
            "muted": [SAMPLE["message"]["sender"].upper().split("@")[0] + "@harbour.example"]
        }).raise_for_status()
        url = "/api/drafts/" + draft["id"]
        res = self.client.post(url, headers=self.owner, json={"action": "approve"})
        self.assertEqual(res.status_code, 409)
        self.client.post(url, headers=self.owner, json={"action": "dismiss"}).raise_for_status()
        self.assertEqual(self.read("drafts"), [])
        self.assertEqual(self.read("messages")[0]["replies"], 0)

    def test_sync_merges_and_never_replies(self):
        for _ in range(2):
            self.client.post("/api/sync", headers=self.owner).raise_for_status()
        history = self.read("find")
        self.assertEqual(len(history["items"]), 2)
        self.assertEqual([mail["replies"] for mail in history["items"]], [0, 0])
        self.assertEqual(len(self.read("find?q=agenda")["items"]), 1)
        self.assertEqual(self.read("find?q=%25")["items"], [])

    def test_clear_and_reconnect(self):
        self.setup_review()
        self.client.delete("/api/connection", headers=self.owner).raise_for_status()
        self.assertFalse(self.read("me")["enabled"])
        self.assertIsNone(self.read("me")["mailbox"])
        state = self.client.post("/api/connect", headers=self.owner).json()
        self.client.post("/api/consent", headers=self.owner, json=state).raise_for_status()
        self.assertEqual(self.read("messages"), [])
        self.assertEqual(self.read("drafts"), [])

    def test_retention_deletes_expired_history(self):
        self.setup_review()
        with transaction(self.path) as db:
            start = db.one("SELECT received_at FROM messages")["received_at"]
            self.assertEqual(sweep(db, start + 8 * 86400), 0)
        self.assertEqual(self.read("drafts"), [])
        with transaction(self.path) as db:
            self.assertEqual(sweep(db, start + 31 * 86400), 1)
        self.assertEqual(self.read("messages"), [])

    def test_templates_upsert_for_only_one_account(self):
        for _ in range(2):
            result = self.client.post("/api/templates/import", headers=self.owner,
                                      json={"catalogue": "starter"})
            self.assertEqual(len(result.json()), 2)
        other = self.open_account("kit@north.example")
        self.assertEqual(self.client.get("/api/templates", headers=other).json(), [])
        self.assertEqual(len(self.read("templates")), 2)

    def test_thread_summary_stays_in_mailbox_and_has_no_delivery(self):
        self.client.post("/api/sync", headers=self.owner).raise_for_status()
        row = self.read("find?q=agenda")["items"][0]
        path = "/api/messages/" + row["id"] + "/summary"
        other = self.open_account("kit@north.example")
        self.assertEqual(self.client.post(path, headers=other).status_code, 404)
        summary = self.client.post(path, headers=self.owner).json()
        self.assertEqual(summary["excerpt_count"], 1)
        self.assertTrue(summary["summary"])
        self.assertEqual(self.read("find?q=agenda")["items"][0]["replies"], 0)

    def test_search_cursor_is_scoped(self):
        self.client.post("/api/sync", headers=self.owner).raise_for_status()
        anchor = self.read("find")["items"][0]["id"]
        other = self.open_account("kit@north.example")
        result = self.client.get("/api/find", params={"after": anchor}, headers=other)
        self.assertEqual(result.status_code, 400)

    def test_saved_signoff_is_in_preview(self):
        self.client.put("/api/rules", headers=self.owner,
                        json={"signoff":"Thanks, Jo"}).raise_for_status()
        preview = self.client.post("/api/preview", headers=self.owner,
                                   json={"subject":"Agenda", "body":"Any changes?"})
        self.assertTrue(preview.json()["text"].endswith("Thanks, Jo"))
        self.assertIn("agenda", preview.json()["text"])

    def test_consent_is_one_time_and_bound_to_account(self):
        other = self.open_account("kit@north.example")
        state = self.client.post("/api/connect", headers=self.owner).json()
        for headers, expected in [(other, 409), (self.owner, 200), (self.owner, 409)]:
            result = self.client.post("/api/consent", headers=headers, json=state)
            self.assertEqual(result.status_code, expected)

    def test_outstanding_consent_cannot_undo_disconnect(self):
        state = self.client.post("/api/connect", headers=self.owner).json()
        self.client.delete("/api/connection", headers=self.owner).raise_for_status()
        response = self.client.post("/api/consent", headers=self.owner, json=state)
        self.assertEqual(response.status_code, 409)
        self.assertIsNone(self.read("me")["mailbox"])

    def test_grant_timeout_then_loss_of_consent(self):
        from app.consent import renew_due

        class Offline:
            def renew(self, connection):
                raise TimeoutError

        with transaction(self.path) as db:
            grant = db.one("SELECT * FROM grant_state")
            result = renew_due(db, Offline(), grant["renew_at"])
            self.assertEqual(result["deferred"], 1)
            result = renew_due(db, Offline(), grant["valid_until"])
            self.assertEqual(result["reconnect"], 1)
        self.assertFalse(self.read("me")["enabled"])
        self.assertEqual(self.read("me")["grant_status"], "reconnect")
