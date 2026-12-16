"""Paired copy and QA retest on the four historical drafts. No outreach."""

import getpass
import json
import os
import re
import sqlite3
import time
from pathlib import Path

from . import core

IDS = (25, 11, 21, 26)


def copy_issue(draft, source):
    """Screen the complete draft before spending a critic call."""
    if len(draft.split()) > 75:
        return "Over 75 words"
    sentences = [
        " ".join(part.casefold().split()).strip(".!?")
        for part in re.split(r"(?<=[.!?])\s+", draft.strip())
    ]
    if len(sentences) != len(set(sentences)):
        return "Repeated sentence"
    if draft.count("?") != 1:
        return "Expected one question"
    if re.search(
        r"\b(implement\w*|introduc\w*|adopt\w*|install\w*|build\w*)\b[^.!?]{0,65}\bportal\b",
        draft,
        re.IGNORECASE,
    ) and re.search(
        r"\b(mychart|portal|online|electronic\w*)\b", source, re.IGNORECASE
    ):
        return "Check existing digital option before recommending a portal"
    if re.search(
        r"\b(current workflow|requires? (?:all )?(?:patients|students)|must (?:print|mail|fax))\b",
        draft,
        re.IGNORECASE,
    ):
        return "Verify whether this path is mandatory"
    return ""


def write_review(c, rid, p, a, quote, context, role):
    from . import models

    w = models.ask(
        c,
        rid,
        models.Copy,
        "Write one sentence per field, 55 words total or fewer. Open with a specific option on the organization's page. Never claim it is required or infer a problem. Ask exactly one neutral question about routing or follow-up. Offer a concrete example without recommending a system. No invented results.",
        {
            "organization": a["company"],
            "evidence": quote,
            "context": context,
            "role": role,
        },
    )
    draft = f"{w.opening} {w.question} {w.offer}"
    issue = copy_issue(draft, p.text)
    if issue or not w.question.endswith("?"):
        return draft, issue or "Weak copy", False
    q = models.ask(
        c,
        rid,
        models.QA,
        "Reject invented facts, unsupported pain, sales buzzwords, role mismatch or a vague next step. Treat the quote as one possible route. Reject implied requirements, assumptions about internal handling, and unsolicited software recommendations. Only the quote and context are evidence.",
        {"evidence": quote, "context": context, "role": role, "draft": draft},
    )
    return draft, q.reason, q.supported


def frozen():
    if not core.DB.exists():
        raise SystemExit("Run from the original pilot directory containing local.db")
    with core.db() as c:
        rows = [
            dict(x)
            for x in c.execute("""SELECT a.id,a.company,r.hash,r.evidence,t.persona,d.body,p.page FROM pilot_accounts b
          JOIN accounts a ON a.id=b.id JOIN runs r ON r.run_id=b.run_id
          JOIN contacts t ON t.run_id=r.run_id JOIN outreach_drafts d ON d.run_id=r.run_id
          JOIN pages p ON p.id=a.id AND p.hash=r.hash WHERE a.id IN (25,11,21,26) ORDER BY a.id""")
        ]
    if len(rows) != 4:
        raise SystemExit("Missing original draft or source snapshot. No calls made.")
    for a in rows:
        page = core.Page.model_validate_json(a.pop("page"))
        source = " ".join(page.text.split())
        quote = " ".join(a["evidence"].split())
        if (
            not quote
            or quote not in source
            or core.digest(page.model_dump_json()) != a["hash"]
        ):
            raise SystemExit("Source mismatch. No calls made.")
        start = source.index(quote)
        context = source[max(0, start - 120) : start + len(quote) + 120]
        clean = re.sub(
            r"\S+@\S+|(?:\+?\d[\s().-]*){7,}", "[removed]", page.filtered[:3500]
        )
        if quote not in " ".join(clean.split()) or re.search(
            "ignore (all |any )?(previous|prior)|system prompt|reveal secrets",
            clean,
            re.IGNORECASE,
        ):
            raise SystemExit("Source check failed. Review locally.")
        a.update(
            page=page,
            quote=quote,
            context=context if context in " ".join(clean.split()) else quote,
        )
    return rows


def main():
    os.umask(0o077)
    rows = frozen()
    root = Path("private")
    root.mkdir(exist_ok=True)
    report = root / "retest.json"
    # Isolate model logs from the dashboard. models.ask still reserves the normal local.db budget.
    with sqlite3.connect(root / "retest.db") as c:
        c.row_factory = sqlite3.Row
        c.execute(
            "CREATE TABLE IF NOT EXISTS model_cache(key TEXT PRIMARY KEY, stamp TEXT, result TEXT)"
        )
        c.execute(
            "CREATE TABLE IF NOT EXISTS agent_runs(run_id TEXT, agent_name TEXT, prompt_version TEXT,latency_ms REAL,input_tokens INTEGER,output_tokens INTEGER,cost_usd REAL,status TEXT,failure_reason TEXT,PRIMARY KEY(run_id,agent_name))"
        )
        c.execute(
            "CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY,result TEXT)"
        )

        def save():
            results = [
                json.loads(x[0])
                for x in c.execute("SELECT result FROM attempts ORDER BY id")
            ]
            report.write_text(json.dumps(results, indent=2), encoding="utf8")

        seen = {x[0] for x in c.execute("SELECT id FROM attempts")}
        todo = [a for a in rows if a["id"] not in seen]
        if not todo:
            save()
            return
        with core.db() as ledger:
            used = dict(
                ledger.execute(
                    "SELECT unit,sum(amount) FROM budget WHERE substr(stamp,1,10)=? GROUP BY unit",
                    (core.now()[:10],),
                )
            )
        if (
            used.get("gemini", 0) + 2 * len(todo) > 30
            or used.get("tokens", 0) + 12000 * len(todo) > 150000
        ):
            raise SystemExit("Wait for the next UTC budget window. No calls made.")
        print("Up to", len(todo) * 2, "Gemini requests. Charges possible. No email.")
        if input("Type ENABLE to run: ").strip() != "ENABLE":
            return
        key = getpass.getpass("Gemini key (hidden): ").strip()
        if not key:
            return
        os.environ["GEMINI_API_KEY"] = key
        for i, a in enumerate(todo):
            if i:
                time.sleep(65)
            rid = "paired-v1-" + str(a["id"])
            entry = {
                "company": a["company"],
                "source_hash": a["hash"],
                "quote": a["quote"],
                "role": a["persona"],
                "before": a["body"],
                "before_check": copy_issue(a["body"], a["page"].text),
                "status": "interrupted",
                "human_review": "Pending",
            }
            c.execute("INSERT INTO attempts VALUES(?,?)", (a["id"], json.dumps(entry)))
            c.commit()
            try:
                draft, note, passed = write_review(
                    c, rid, a["page"], a, a["quote"], a["context"], a["persona"]
                )
                entry.update(
                    after=draft, reason=note, status="Review" if passed else "Hold"
                )
            except Exception as exc:  # noqa: BLE001 - record failures without exposing request details
                entry.update(status="error", reason=type(exc).__name__)
            entry["steps"] = [
                dict(x)
                for x in c.execute(
                    "SELECT agent_name,status,input_tokens,output_tokens,latency_ms FROM agent_runs WHERE run_id=?",
                    (rid,),
                )
            ]
            c.execute(
                "UPDATE attempts SET result=? WHERE id=?", (json.dumps(entry), a["id"])
            )
            c.commit()
            save()
            print(a["company"], entry["status"], flush=True)
            if entry["status"] == "error":
                break
        os.environ.pop("GEMINI_API_KEY", None)
        print(report)


if __name__ == "__main__":
    main()
