import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

import batch
from src import core, models
from src.extract import extract


class Pilot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        page = extract(
            "<title>Medical records</title><main><p>Print the authorization and mail it to the records department.</p><p>"
            + ("Request the health records authorization. " * 5)
            + "</p></main>",
            "https://example.org",
        )
        for mocked in (
            patch.dict(os.environ, {}),
            patch.object(core, "DB", folder / "test.db"),
            patch.object(batch, "REPORT", folder / "batch.json"),
            patch.object(core, "fetch", return_value=page),
        ):
            mocked.start()
            self.addCleanup(mocked.stop)
        batch.setup()

    def test_daily_stop(self):
        with core.db() as c:
            core.reserve(c, "past", "gemini", 21)
        with patch.object(models.httpx, "post") as post:
            self.assertEqual(batch.run("test"), "daily")
            post.assert_not_called()
        self.assertEqual(len(batch.pending()), 10)

    def test_quota_stop(self):
        response = httpx.Response(
            429, request=httpx.Request("POST", "https://example.org")
        )
        with patch.object(models.httpx, "post", return_value=response) as post:
            self.assertEqual(batch.run("test"), "error")
            self.assertEqual(post.call_count, 1)
        self.assertEqual(len(batch.pending()), 9)
        self.assertEqual(batch.export()["accounts"][0]["state"], "Hold")

    def test_no_repeat(self):
        with patch.object(
            models,
            "enrich",
            return_value=("source", "Unknown", "unknown", "", "Wrong Persona", False),
        ) as enrich:
            self.assertEqual(batch.run("test", lambda _: None), "complete")
            self.assertEqual(batch.run("test", lambda _: None), "complete")
            self.assertEqual(enrich.call_count, 10)
        self.assertEqual(len(batch.export()["accounts"]), 10)
        self.assertNotIn("GEMINI_API_KEY", batch.REPORT.read_text())

    def test_sales_gates(self):
        a = {
            "state": "Review",
            "body": "Draft",
            "id": 9,
            "company": "BECU",
            "persona": "Owner",
            "url": "https://example.org",
        }
        events = {"Validated": "", "Sent": "2026-12-04T12:00:00+00:00"}
        self.assertEqual(
            batch.sequence(a, "Approve", events, True)["due_utc"],
            "2026-12-10T12:00:00+00:00",
        )
        events["Reply"] = ""
        self.assertNotIn("follow_up", batch.sequence(a, "Approve", events, True))
        events["Meeting booked"] = ""
        self.assertIn("handoff", batch.sequence(a, "Approve", events, True))
        events["Stop"] = ""
        self.assertEqual(
            batch.sequence(a, "Approve", events, True)["next"], "Stop outreach"
        )

    def test_bad_quote_does_not_stop_next_account(self):
        bad = models.Research(quote="Invented requirement", hypothesis="Why now?")
        with (
            patch.object(batch, "IDS", (9, 15)),
            patch.object(models, "ask", return_value=bad) as ask,
        ):
            self.assertEqual(batch.run("test", lambda _: None), "complete")
            self.assertEqual(ask.call_count, 2)
        for account in batch.export()["accounts"]:
            self.assertEqual(account["state"], "Hold")
            self.assertEqual(account["reason"], "Unverified source quote")
            self.assertFalse(account["body"])
