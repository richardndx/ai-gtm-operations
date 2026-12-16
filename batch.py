"""Finite Gemini pilot. Run from the repo root. No outbound transport."""

import argparse
import fcntl
import getpass
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from src import core, models

IDS = (9, 15, 6, 16, 25, 11, 21, 26, 31, 41)
DAILY = 24
SERVICE = "Fieldwork Gemini pilot"
REPORT = Path("private/batch.json")


ANGLES = {
    9: ("signed member forms", "Do branch and online submissions land in one queue?"),
    15: ("student form routing", "Which requests most often reach the wrong office?"),
    6: (
        "release authorizations",
        "How do patients confirm a printed form reached the right team?",
    ),
    16: (
        "hospital selection",
        "Does a paper request follow the same location rules as DocuSign?",
    ),
    25: ("registrar forms", "Which forms still require a physical signature?"),
    11: ("faxed records requests", "How does your team flag a missing signature?"),
    21: (
        "mailed record requests",
        "Can staff see if a mailed form has already arrived?",
    ),
    26: (
        "records outside Connect",
        "How do staff check paper requests alongside portal requests?",
    ),
    31: ("mailed release forms", "How can a patient without MyChart confirm receipt?"),
    41: ("records requests", "Who routes requests that arrive in person?"),
}


def sequence(a, decision, events, current):
    if "Stop" in events or decision in {"Reject", "Escalate"}:
        return {"next": "Stop outreach"}
    if a["state"] != "Review" or not a["body"] or not current:
        return {"next": "Hold for evidence or owner review"}
    topic, question = ANGLES[a["id"]]
    if "Opportunity" in events:
        return {"next": "Sales owns the opportunity"}
    if "Meeting held" in events:
        return {"next": "Confirm sales acceptance and record the agreed next step"}
    if "Meeting booked" in events:
        return {
            "next": "Brief the rep before the meeting",
            "handoff": f"{a['company']} · {a['persona']} · {topic}. Verify the actual contact, pain, volume, timing and decision process. Source: {a['url']}",
            "discovery": question,
        }
    if "Reply" in events:
        return {
            "next": "Pause the sequence. Classify the reply manually. Stop on opt-out. Verify referrals before contact.",
            "if_interested": f"Would a 15-minute walkthrough of {topic} with the person who owns the process be useful?",
            "discovery": question,
        }
    if decision != "Approve":
        return {
            "next": "Review first email and verify the channel",
            "subject": f"Question about {topic}",
        }
    if "Validated" not in events:
        return {"next": "Verify the contact and role"}
    if "Sent" not in events:
        return {
            "next": "Check permission and review the first email before manual delivery"
        }
    if "Follow-up" in events:
        return {"next": "Wait for a reply. No further sequence messages."}
    due = datetime.fromisoformat(events["Sent"])
    for _ in range(4):
        due += timedelta(days=1)
        while due.weekday() > 4:
            due += timedelta(days=1)
    return {
        "next": "Review follow-up"
        if core.now() >= due.isoformat()
        else "Wait until follow-up date",
        "due_utc": due.isoformat(),
        "follow_up": f"One quick question about {topic} at {a['company']}. {question} If this is already covered, I'll leave it here.",
    }


def play(c, a):
    rid = a["run_id"]
    decision = c.execute(
        "SELECT action FROM decisions WHERE run_id=?", (rid,)
    ).fetchone()
    events = dict(c.execute("SELECT kind,stamp FROM activities WHERE run_id=?", (rid,)))
    if c.execute("SELECT 1 FROM sqlite_master WHERE name='outcomes'").fetchone():
        events.update(
            c.execute("SELECT kind,stamp FROM outcomes WHERE run_id=?", (rid,))
        )
    current = c.execute(
        "SELECT run_id FROM runs WHERE id=? ORDER BY rowid DESC LIMIT 1", (a["id"],)
    ).fetchone()
    return sequence(
        a,
        decision[0] if decision else None,
        events,
        bool(
            current
            and current[0] == rid
            and datetime.fromisoformat(core.now()) - datetime.fromisoformat(a["stamp"])
            < timedelta(days=30)
        ),
    )


def setup():
    core.init()
    with core.db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS pilot_accounts(
          id INTEGER PRIMARY KEY, stamp TEXT, run_id TEXT UNIQUE, status TEXT)""")


def export():
    with core.db() as c:
        accounts = []
        for (
            row
        ) in c.execute("""SELECT p.id,a.company,a.url,p.stamp,p.status,r.state,r.reason,
                r.evidence,t.persona,d.body,d.audit,p.run_id FROM pilot_accounts p
                JOIN accounts a USING(id) LEFT JOIN runs r ON r.run_id=p.run_id
                LEFT JOIN contacts t ON t.run_id=p.run_id
                LEFT JOIN outreach_drafts d ON d.run_id=p.run_id ORDER BY p.stamp"""):
            account = dict(row)
            account["sequence"] = play(c, account)
            account["steps"] = [
                dict(x)
                for x in c.execute(
                    """SELECT agent_name,status,input_tokens,output_tokens,latency_ms,failure_reason
                FROM agent_runs WHERE run_id=? ORDER BY rowid""",
                    (account.pop("run_id"),),
                )
            ]
            accounts.append(account)
    steps = [
        s
        for a in accounts
        for s in a["steps"]
        if s["agent_name"] in ("Research", "Buyer", "Copy", "QA")
    ]
    result = {
        "provider": models.MODEL,
        "accounts": accounts,
        "successful_calls": sum(s["status"] == "ok" for s in steps),
        "cache_hits": sum(s["status"] == "cache" for s in steps),
        "reported_input": sum(s["input_tokens"] or 0 for s in steps),
        "reported_output": sum(s["output_tokens"] or 0 for s in steps),
        "missing_usage": sum(
            s["input_tokens"] is None or s["output_tokens"] is None for s in steps
        ),
    }
    REPORT.parent.mkdir(exist_ok=True)
    temp = REPORT.with_suffix(".tmp")
    temp.write_text(json.dumps(result, indent=2), encoding="utf8")
    temp.replace(REPORT)
    return result


def pending():
    with core.db() as c:
        skip = {
            r[0]
            for r in c.execute("""SELECT id FROM pilot_accounts UNION
          SELECT id FROM decisions JOIN runs USING(run_id)""")
        }
    return [i for i in IDS if i not in skip]


def run(key, pause=time.sleep):
    os.environ["GEMINI_API_KEY"] = key
    for i in pending():
        with core.db() as c:
            c.execute("BEGIN IMMEDIATE")
            used = dict(
                c.execute(
                    """SELECT unit,sum(amount) FROM budget
                WHERE substr(stamp,1,10)=? GROUP BY unit""",
                    (core.now()[:10],),
                )
            )
            if (
                used.get("account", 0) >= 10
                or used.get("gemini", 0) + 4 > DAILY
                or used.get("tokens", 0) + 30000 > 150000
            ):
                return "daily"
            if c.execute(
                "SELECT 1 FROM decisions JOIN runs USING(run_id) WHERE id=?", (i,)
            ).fetchone():
                continue
            c.execute(
                "INSERT INTO pilot_accounts VALUES(?,?,NULL,'Interrupted or pending')",
                (i, core.now()),
            )
        rid = core.process(i, "gemini")
        with core.db() as c:
            c.execute(
                "UPDATE pilot_accounts SET run_id=?,status='Processed' WHERE id=?",
                (rid, i),
            )
            errors = [
                r[0]
                for r in c.execute(
                    "SELECT failure_reason FROM agent_runs WHERE run_id=? AND status='error'",
                    (rid,),
                )
            ]
            row = c.execute(
                "SELECT state,reason FROM runs WHERE run_id=?", (rid,)
            ).fetchone()
        report = export()
        print(
            f"{i} · {row[0]} · {row[1]} · {report['successful_calls']} successful calls so far",
            flush=True,
        )
        if any(
            e in ("HTTPStatusError", "ConnectError", "ReadTimeout", "ConnectTimeout")
            for e in errors
        ) or row[1].startswith("Model or validation failed"):
            return "error"
        if pending():
            pause(65)
    return "complete"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="On macOS, resume after the daily limit at 9 AM local time. Keep Terminal open.",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Rebuild the report without contacting any provider",
    )
    args = parser.parse_args()
    os.chdir(core.ROOT)
    os.umask(0o077)
    REPORT.parent.mkdir(exist_ok=True)
    lock = REPORT.with_suffix(".lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("Pilot already running")
    setup()
    if args.report or not pending():
        export()
        print("See private/batch.json")
        return
    print(
        "Pending accounts:",
        ", ".join(a["company"] for a in core.seeds() if int(a["id"]) in pending()),
    )
    print(
        "Up to 24 Gemini requests per UTC day, 40 total for this roster. Charges possible on paid projects. No messages sent."
    )
    if args.schedule:
        if sys.platform != "darwin":
            raise SystemExit("Scheduled mode requires macOS")
        from keyring.backends.macOS import Keyring

        vault = Keyring()
        print(
            "Scheduled mode saves your key in the macOS login Keychain until completion. Keep Terminal open."
        )
    if input("Type ENABLE to start: ").strip() != "ENABLE":
        return
    key = vault.get_password(SERVICE, "pilot") if args.schedule else None
    if not key:
        key = getpass.getpass("Gemini key (hidden): ").strip()
        if not key:
            raise SystemExit("No key entered")
        if args.schedule:
            vault.set_password(SERVICE, "pilot", key)
    try:
        while True:
            try:
                status = run(key)
            finally:
                os.environ.pop("GEMINI_API_KEY", None)
                export()
            print(status, "· private/batch.json", flush=True)
            if status == "error":
                raise SystemExit(
                    "Stopped on provider or validation failure. Inspect the last account before continuing. No automatic retry."
                )
            if status != "daily" or not args.schedule:
                if status == "daily":
                    print("Run again after midnight UTC to continue.")
                break
            del key
            wake = (datetime.now() + timedelta(days=1)).replace(
                hour=9, minute=0, second=0, microsecond=0
            )
            print("Next attempt", wake, flush=True)
            time.sleep(max(0, wake.timestamp() - time.time()))
            key = vault.get_password(SERVICE, "pilot")
            if not key:
                raise SystemExit("Keychain entry unavailable")
    finally:
        if args.schedule:
            vault.delete_password(SERVICE, "pilot")


if __name__ == "__main__":
    main()
