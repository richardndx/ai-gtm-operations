import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from evaluation.run_benchmark import metrics
from src import api, core, drafting, models
from src.extract import extract


class Ops(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = patch.object(core, "DB", Path(tmp.name) / "test.db")
        path.start()
        self.addCleanup(path.stop)
        core.init()
        self.client = TestClient(api.app, headers={"X-Local-Action": "review"})
        self.page = extract(
            "<title>Medical records</title><main><nav>noise</nav><script>secret</script><p>Print the authorization and mail it to the records department.</p><p>"
            + ("Request the health records authorization. " * 5)
            + '</p><a href="/files/X.PDF?q=1#test">Instructions</a><a href="apply">apply</a><form action="/intake"></form></main>',
            "https://example.org/info",
        )

    def test_links(self):
        self.assertEqual(
            [a["kind"] for a in self.page.links], ["pdf", "candidate", "form"]
        )
        self.assertNotIn("noise", self.page.text)
        self.assertNotIn("secret", self.page.text)
        self.assertEqual(
            self.page.links[0]["url"], "https://example.org/files/X.PDF?q=1"
        )

    def test_thin(self):
        with self.assertRaises(ValueError):
            extract("<main>Loading</main>", "https://example.org/")

    def test_data(self):
        self.assertEqual(len({x["domain"] for x in core.seeds()}), 50)
        self.assertEqual(sum(x["split"] == "holdout" for x in core.seeds()), 20)
        rows = json.loads((core.ROOT / "evaluation/routing.json").read_text())
        self.assertEqual(list(metrics(rows))[-1][2]["fn"], 1)

    def test_cache(self):
        with patch.object(core, "fetch", return_value=self.page) as f:
            core.process(1)
            core.process(1)
            self.assertEqual(f.call_count, 1)
        self.assertEqual(api.snapshot()["accounts"][0]["cache"], 1)

    def test_safety(self):
        self.assertEqual(
            self.client.post("/run", json={"ids": [1, 1]}).status_code, 400
        )
        self.assertEqual(
            self.client.post(
                "/run", headers={"origin": "https://example.com"}, json={"ids": [1]}
            ).status_code,
            403,
        )
        with patch.dict(os.environ, {"ENABLE_GEMINI": "no"}):
            self.assertEqual(
                self.client.post(
                    "/run", json={"ids": [1], "mode": "gemini"}
                ).status_code,
                403,
            )

    def test_approval(self):
        rid = core.process(1, imported=self.page)
        data = {"run_id": rid, "action": "Approve"}
        self.assertEqual(self.client.post("/decision", json=data).status_code, 200)
        self.assertEqual(self.client.post("/decision", json=data).status_code, 409)
        self.assertEqual(len(api.outbox()), 1)
        self.assertEqual(self.client.post("/run", json={"ids": [1]}).status_code, 409)

    def test_failure(self):
        with patch.object(core, "fetch", side_effect=ValueError("bad")):
            rid = core.process(1)
        self.assertEqual(
            self.client.post(
                "/decision", json={"run_id": rid, "action": "Approve"}
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.post(
                "/decision", json={"run_id": rid, "action": "Reject"}
            ).status_code,
            400,
        )
        self.assertTrue(
            self.client.post(
                "/decision",
                json={"run_id": rid, "action": "Escalate", "tag": "Scrape failure"},
            ).is_success
        )

    def test_limits(self):
        with core.db() as c:
            for i in range(6):
                core.reserve(c, "x", "gemini")
            with self.assertRaises(ValueError):
                core.reserve(c, "x", "gemini")
            with self.assertRaises(ValueError):
                core.reserve(c, "x", "tokens", 150001)
            with self.assertRaises(ValueError):
                core.reserve(c, "x", "firecrawl")

    def test_model_contract(self):
        quote = "Print the authorization and mail it to the records department."
        replies = iter(
            [
                {"quote": quote, "hypothesis": "Is receipt confirmed?"},
                {"role": core.ROLES["Healthcare"], "why": "Records ownership"},
                {
                    "opening": "Your instructions list a paper option.",
                    "question": "How is receipt confirmed?",
                    "offer": "I can share a request example.",
                },
                {"supported": False, "reason": "Needs human context"},
            ]
        )

        def post(*args, **kwargs):
            import httpx

            return httpx.Response(
                200,
                request=httpx.Request("POST", "https://example.org"),
                json={
                    "candidates": [
                        {"content": {"parts": [{"text": json.dumps(next(replies))}]}}
                    ],
                    "usageMetadata": {"promptTokenCount": 200, "totalTokenCount": 300},
                },
            )

        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test"}),
            patch.object(models.httpx, "post", side_effect=post) as f,
        ):
            core.process(1, "gemini", imported=self.page)
            core.process(1, "gemini", imported=self.page)
            self.assertEqual(f.call_count, 4)
            self.assertEqual(api.snapshot()["accounts"][0]["state"], "Hold")

    def test_stale(self):
        rid = core.process(1, imported=self.page)
        core.process(1, imported=self.page)
        self.assertEqual(
            self.client.post(
                "/decision", json={"run_id": rid, "action": "Approve"}
            ).status_code,
            409,
        )

    def test_reply_and_meeting_evidence(self):
        rid = core.process(1, imported=self.page)
        self.client.post("/decision", json={"run_id": rid, "action": "Approve"})
        for i, (kind, status) in enumerate(
            [
                ("Reply", 409),
                ("Validated", 200),
                ("Sent", 200),
                ("Meeting held", 409),
                ("Reply", 200),
                ("Follow-up", 409),
                ("Meeting booked", 200),
                ("Meeting held", 200),
                ("Opportunity", 200),
                ("Opportunity", 409),
            ]
        ):
            response = self.client.post(
                "/activity",
                json={"run_id": rid, "kind": kind, "reference": f"event-{i}"},
            )
            self.assertEqual(response.status_code, status)
        self.assertIn("meeting_held,1,", self.client.get("/activity.csv").text)
        self.assertEqual(api.snapshot(True)["events"], [])
        self.assertEqual(api.snapshot()["ledger"][0]["outcomes"]["Reply"], 1)

    def test_compare_shared_evidence(self):
        from src.compare import compare

        with (
            patch.object(core, "fetch", return_value=self.page),
            patch.object(
                models,
                "enrich",
                return_value=(
                    "source",
                    "buyer",
                    "unknown",
                    "What happens next?",
                    "review",
                    True,
                ),
            ),
        ):
            result = compare()
        self.assertEqual(result["rules"]["hash"], result["gemini"]["hash"])
        self.assertEqual(result["successful_provider_calls"], 0)

    def test_activity_sequence(self):
        rid = core.process(1, imported=self.page)

        def event(kind, ref):
            return self.client.post(
                "/activity", json={"run_id": rid, "kind": kind, "reference": ref}
            ).status_code

        self.assertEqual(event("Validated", "TEST-1"), 409)
        self.client.post("/decision", json={"run_id": rid, "action": "Approve"})
        self.assertEqual(event("Sent", "TEST-2"), 409)
        self.assertEqual(event("Validated", "TEST-1"), 200)
        self.assertEqual(event("Follow-up", "TEST-3"), 409)
        self.assertEqual(event("Sent", "TEST-2"), 200)
        self.assertEqual(event("Follow-up", "TEST-2"), 409)
        self.assertEqual(event("Follow-up", "TEST-3"), 200)
        self.assertEqual(event("Stop", "TEST-4"), 200)
        self.assertEqual(event("Follow-up", "TEST-5"), 409)
        self.assertEqual(api.snapshot()["ledger"][0]["counts"], [1, 1, 1, 1])
        self.assertEqual(api.snapshot(True)["events"], [])
        self.assertNotIn("TEST-", self.client.get("/activity.csv").text)

    def test_goals_and_csv(self):
        goals = {"research": 3, "validated": 2, "sent": 1, "followup": 1}
        self.assertEqual(self.client.post("/goals", json=goals).status_code, 200)
        self.assertEqual(api.snapshot()["ledger"][0]["targets"], [3, 2, 1, 1])
        self.assertIn(
            "accounts_researched,0,3,3", self.client.get("/activity.csv").text
        )
        self.assertEqual(
            self.client.post("/goals", json={**goals, "research": 11}).status_code, 422
        )

    def test_malformed_model_holds(self):
        import httpx

        reply = httpx.Response(
            200,
            request=httpx.Request("POST", "https://example.org"),
            json={"candidates": [{"content": {"parts": [{"text": "bad json"}]}}]},
        )
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test"}),
            patch.object(models.httpx, "post", return_value=reply),
        ):
            rid = core.process(1, "gemini", imported=self.page)
            self.assertEqual(api.snapshot()["accounts"][0]["state"], "Hold")
            self.assertEqual(
                self.client.post(
                    "/decision", json={"run_id": rid, "action": "Approve"}
                ).status_code,
                409,
            )

    def test_unsupported_quote_stops_before_writer(self):
        import httpx

        content = json.dumps(
            {"quote": "Invented customer need", "hypothesis": "What happened?"}
        )
        reply = httpx.Response(
            200,
            request=httpx.Request("POST", "https://example.org"),
            json={"candidates": [{"content": {"parts": [{"text": content}]}}]},
        )
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test"}),
            patch.object(models.httpx, "post", return_value=reply) as mock,
        ):
            core.process(1, "gemini", imported=self.page)
            self.assertEqual(mock.call_count, 1)
            self.assertEqual(api.snapshot()["accounts"][0]["state"], "Hold")

    def test_unverified_buyer_and_wrapped_quote(self):
        research = models.Research(
            quote="Print the authorization\nand mail it to the records department.",
            hypothesis="How is this routed?",
        )
        buyer = models.Buyer(role="Unknown", why="No clear owner")
        with patch.object(models, "ask", side_effect=[research, buyer]) as ask:
            core.process(1, "gemini", imported=self.page)
        result = api.snapshot()["accounts"][0]
        self.assertEqual(ask.call_count, 2)
        self.assertEqual(result["reason"], "Buyer unverified")
        self.assertEqual(result["state"], "Hold")
        self.assertIsNone(result["body"])

    def test_copy_screen(self):
        check = drafting.copy_issue
        self.assertEqual(
            check("What happens next? Try this. What happens next? Try this.", ""),
            "Repeated sentence",
        )
        self.assertIn(
            "digital option",
            check(
                "How does that work? Consider implementing a secure digital portal.",
                "Log in to MyChart",
            ),
        )
        self.assertIn(
            "mandatory",
            check(
                "The current workflow requires paper. Who handles it?",
                "Paper is optional.",
            ),
        )
        self.assertEqual(
            check(
                "Your page lists a mail option. How do you confirm receipt? I can share a checklist.",
                "Request online or by mail.",
            ),
            "",
        )
