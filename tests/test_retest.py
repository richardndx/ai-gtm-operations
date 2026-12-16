import json
import os
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import httpx

from src import core, models, retest


class Paired(TestCase):
    def test_writer_only_and_no_respend(self):
        page = core.Page(
            url="https://example.org",
            title="Release",
            text="A mailed form is optional.",
            filtered="A mailed form is optional.",
            links=[],
        )

        def api(*args, **kwargs):
            schema = kwargs["json"]["generationConfig"]["responseJsonSchema"]
            value = (
                {
                    "opening": "You offer a mail option.",
                    "question": "How is receipt confirmed?",
                    "offer": "I can share an example.",
                }
                if schema["title"] == "Copy"
                else {"supported": True, "reason": "Grounded"}
            )
            return httpx.Response(
                200,
                request=httpx.Request("POST", "https://example.org"),
                json={
                    "candidates": [
                        {"content": {"parts": [{"text": json.dumps(value)}]}}
                    ],
                    "usageMetadata": {"promptTokenCount": 100, "totalTokenCount": 125},
                },
            )

        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(core, "DB", Path(temp) / "local.db"),
            patch("builtins.input", return_value="ENABLE"),
            patch("getpass.getpass", return_value="test"),
            patch.object(models.httpx, "post", side_effect=api) as provider,
            patch("time.sleep"),
            patch.dict(os.environ, {}),
        ):
            cwd = Path.cwd()
            mask = os.umask(0o077)
            try:
                os.chdir(temp)
                core.init()
                with core.db() as c:
                    c.execute("CREATE TABLE pilot_accounts(id INTEGER,run_id TEXT)")
                for i in retest.IDS:
                    rid = core.process(i, imported=page)
                    with core.db() as c:
                        c.execute("INSERT INTO pilot_accounts VALUES(?,?)", (i, rid))
                        c.execute(
                            "UPDATE runs SET evidence=? WHERE run_id=?",
                            (page.text, rid),
                        )
                        c.execute(
                            "INSERT OR REPLACE INTO outreach_drafts VALUES(?,?,?)",
                            (rid, "Original", "Review"),
                        )
                retest.main()
                calls = provider.call_count
                self.assertGreater(calls, 0)
                self.assertLessEqual(calls, 8)
                retest.main()
                self.assertEqual(provider.call_count, calls)
                out = json.loads(Path("private/retest.json").read_text())
                self.assertEqual(len(out), 4)
                self.assertTrue(
                    all(
                        x["status"] == "Review" and x["before"] == "Original"
                        for x in out
                    )
                )
                with core.db() as c:
                    self.assertEqual(
                        c.execute("SELECT count(*) FROM runs").fetchone()[0], 4
                    )
            finally:
                os.chdir(cwd)
                os.umask(mask)
