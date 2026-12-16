import csv
import hashlib
import json
import os
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .extract import Page, fetch

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "local.db"
VERSIONS = {
    "v1.0": "Baseline: any PDF or candidate link",
    "v1.1": "Require workflow context and a manual step",
    "v1.2": "Suppress retired forms, stop weak accounts, pass short evidence",
    "v1.3": "Reuse unchanged validated results for 30 days",
}
ROLES = {
    "Healthcare": "Health information management director",
    "Legal": "Legal intake director",
    "Construction": "Trade partner onboarding lead",
    "Education": "Registrar operations lead",
    "Financial services": "Account servicing operations lead",
}


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def seeds():
    with open(ROOT / "domains.csv", encoding="utf8") as f:
        return list(csv.DictReader(f))


@contextmanager
def db():
    con = sqlite3.connect(DB, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def init():
    with db() as c:
        c.executescript((ROOT / "src/schema.sql").read_text())
        c.executemany(
            "INSERT OR IGNORE INTO accounts VALUES(:id,:company,:domain,:url,:industry,:split)",
            seeds(),
        )
        c.executemany(
            "INSERT OR REPLACE INTO prompt_versions VALUES(?,?)", VERSIONS.items()
        )


def reserve(c, rid, unit, amount=1):
    limits = {"account": 10, "gemini": 30, "tokens": 150000, "firecrawl": 0}
    # Independent atomic transaction. Failed work still consumes the reservation.
    with db() as b:
        b.execute("BEGIN IMMEDIATE")
        used = b.execute(
            "SELECT coalesce(sum(amount),0) FROM budget WHERE unit=? AND substr(stamp,1,10)=?",
            (unit, now()[:10]),
        ).fetchone()[0]
        if used + amount > limits[unit]:
            raise ValueError("Daily " + unit + " limit")
        if (
            unit == "gemini"
            and b.execute(
                "SELECT count(*) FROM budget WHERE run_id=? AND unit='gemini'", (rid,)
            ).fetchone()[0]
            >= 6
        ):
            raise ValueError("Call limit")
        b.execute("INSERT INTO budget VALUES(?,?,?,?)", (now(), rid, unit, amount))


def log(c, rid, name, start, status="ok", reason="", tin=0, tout=0):
    c.execute(
        "INSERT INTO agent_runs VALUES(?,?,?,?,?,?,?,?,?)",
        (
            rid,
            name,
            "v1.3",
            round((time.perf_counter() - start) * 1000, 1),
            tin,
            tout,
            (tin * 0.25 + tout * 1.5) / 1e6
            if tin is not None and tout is not None
            else None,
            status,
            reason,
        ),
    )
    c.commit()


def save_page(c, i, p):
    h = digest(p.model_dump_json())
    c.execute(
        "INSERT OR REPLACE INTO pages VALUES(?,?,?,?)",
        (i, now(), h, p.model_dump_json()),
    )
    c.commit()
    return h


MANUAL = re.compile(
    r"\b(print(?:ed)?|paper form|fax|efax|mail it|by mail|in person|sign the (?:pdf|form)|signed form|must submit.*writing|bring it to|phone intake|intake line|call us to apply)\b",
    re.IGNORECASE,
)
FLOW = re.compile(
    "authoriz|release|medical record|application|intake|enrollment|registration|subcontract|prequalif|sign the pdf|petition|submit|apply for|student forms",
    re.IGNORECASE,
)
RETIRED = re.compile(
    "no longer accepted|no longer available|retired form", re.IGNORECASE
)


def assess(p, version="v1.3"):
    lines = p.text.splitlines()
    manual = [
        x
        for x in lines
        if MANUAL.search(x)
        and not re.search(
            "no print|^print$|print forms &|email|fax:|e-mail address", x, re.IGNORECASE
        )
    ]
    relevant = bool(FLOW.search(p.text))
    retired = bool(RETIRED.search(p.text))
    pdf = sum(x["kind"] == "pdf" for x in p.links)
    # All enrolled sectors are in scope. Unknown organization size gets no extra points.
    score = (
        20
        + 25 * relevant
        + 35 * bool(manual)
        + 10 * bool(pdf)
        + 10 * bool(manual and len(manual) > 1)
    )
    if version == "v1.0":
        score = 75 if p.links else 20
    if version in ("v1.2", "v1.3") and (retired or not relevant):
        score = min(45, score)
    ev = (
        next((x for x in lines if RETIRED.search(x)), None)
        or next(iter(manual), None)
        or next((x for x in lines if FLOW.search(x)), None)
        or p.title
    )
    state = "Review" if score >= 75 else "Hold" if score >= 50 else "Disqualified"
    reason = (
        "Manual channel worth investigating"
        if score >= 75
        else "Retired process"
        if retired
        else "Insufficient manual evidence"
        if score < 50
        else "Confirm return method"
    )
    return score, state, reason, ev[:280]


OPENERS = {
    "Healthcare": (
        "medical records requests",
        "handle requests that arrive outside the patient portal",
        "a release form with an electronic signature",
    ),
    "Construction": (
        "subcontractor prequalification",
        "track supporting documents that arrive separately",
        "a supplier document checklist",
    ),
    "Financial services": (
        "account forms",
        "check that a returned packet has every signature",
        "a signed application checklist",
    ),
    "Education": (
        "registrar forms",
        "route forms that require a signature",
        "a student request and approval flow",
    ),
    "Legal": (
        "legal intake",
        "prepare for an intake call",
        "a short pre-call intake form",
    ),
}


def compose(sector):
    subject, question, offer = OPENERS[sector]
    return f"I was looking at your {subject} page. How does your team {question}? I can send an example of {offer} if useful."


def process(i, mode="rules", refresh=False, imported=None):
    rid = uuid.uuid4().hex
    start = time.perf_counter()
    with db() as c:
        a = dict(c.execute("SELECT * FROM accounts WHERE id=?", (i,)).fetchone())
        if not imported:
            reserve(c, rid, "account")
        c.execute(
            "INSERT INTO runs(run_id,id,stamp,mode,version,state) VALUES(?,?,?,?,?,?)",
            (rid, i, now(), mode, "v1.3", "Running"),
        )
        c.commit()
        score = 0
        state = "Hold"
        reason = ""
        ev = ""
        h = ""
        hit = 0
        try:
            prev = c.execute("SELECT * FROM pages WHERE id=?", (i,)).fetchone()
            if imported:
                p = imported
            elif (
                not refresh
                and prev
                and prev["stamp"] > (datetime.now(UTC) - timedelta(days=30)).isoformat()
            ):
                p = Page.model_validate_json(prev["page"])
                hit = 1
            else:
                p = fetch(a["url"], trusted_proxy=os.getenv("MANAGED_DNS") == "proxy")
            h = prev["hash"] if hit else save_page(c, i, p)
            log(c, rid, "Extract", start, "cache" if hit else "ok")
            t = time.perf_counter()
            score, state, reason, ev = assess(p)
            log(c, rid, "ICP", t, state)
            sector = a["industry"]
            role = ROLES[sector]
            draft = ""
            audit = ""
            need = "Unconfirmed"
            if mode == "gemini" and state == "Review":
                from .models import enrich

                ev, role, need, draft, audit, passed = enrich(c, rid, p, a, ev, role)
                if not passed:
                    state, reason = "Hold", audit
            elif state == "Review":
                t = time.perf_counter()
                draft = compose(sector)
                audit = "Template only. Verify role, channel and opening before local approval."
                log(c, rid, "Template", t)
            if state == "Review" and (
                not draft
                or "?" not in draft
                or re.search(r"\d+%|guarantee|https?://", draft, re.IGNORECASE)
            ):
                state, reason = "Hold", "Draft policy failure"
            bant = {
                "Budget": "Unknown",
                "Authority": "Unverified role hypothesis",
                "Need": need,
                "Timing": "Unknown",
            }
            c.execute(
                "INSERT INTO contacts VALUES(?,?,0,?)", (rid, role, json.dumps(bant))
            )
            if draft:
                c.execute(
                    "INSERT INTO outreach_drafts VALUES(?,?,?)", (rid, draft, audit)
                )
        except Exception as e:  # noqa: BLE001 - quarantine individual runs
            state = "Hold"
            reason = (
                ("Extraction" if not h else "Model or validation")
                + " failed: "
                + type(e).__name__
            )
            log(c, rid, "Exception", start, "error", reason)
        c.execute(
            "UPDATE runs SET hash=?,score=?,state=?,reason=?,evidence=?,latency_ms=?,cache=? WHERE run_id=?",
            (
                h,
                score,
                state,
                reason,
                ev,
                round((time.perf_counter() - start) * 1000, 1),
                hit,
                rid,
            ),
        )
    return rid
