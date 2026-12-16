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


def setup():
    core.init()
    with core.db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS pilot_accounts(
          id INTEGER PRIMARY KEY, stamp TEXT, run_id TEXT UNIQUE, status TEXT)""")


def export():
    with core.db() as c:
        accounts = []
        for row in c.execute("""SELECT p.id,a.company,p.stamp,p.status,r.state,r.reason,
                r.evidence,t.persona,d.body,d.audit,p.run_id FROM pilot_accounts p
                JOIN accounts a USING(id) LEFT JOIN runs r ON r.run_id=p.run_id
                LEFT JOIN contacts t ON t.run_id=p.run_id
                LEFT JOIN outreach_drafts d ON d.run_id=p.run_id ORDER BY p.stamp"""):
            account = dict(row)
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
