"""Private, operator-attested events. Approval never creates a send event."""

import csv
import io
from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field

from .core import now


class Goals(BaseModel):
    research: int = Field(ge=0, le=10)
    validated: int = Field(ge=0)
    sent: int = Field(ge=0)
    followup: int = Field(ge=0)


class Activity(BaseModel):
    run_id: str
    kind: Literal[
        "Validated",
        "Sent",
        "Follow-up",
        "Stop",
        "Reply",
        "Meeting booked",
        "Meeting held",
        "Opportunity",
    ]
    reference: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{2,79}$")


def record(c, item):
    c.execute("BEGIN IMMEDIATE")
    d = c.execute(
        "SELECT * FROM decisions WHERE run_id=? AND action='Approve'", (item.run_id,)
    ).fetchone()
    if not d:
        raise HTTPException(
            409, "Approve a supported draft before recording external activity"
        )
    if c.execute(
        "SELECT 1 FROM history WHERE reference=?", (item.reference,)
    ).fetchone():
        raise HTTPException(409, "Reference already recorded")
    prior = {
        row[0]
        for row in c.execute("SELECT kind FROM history WHERE run_id=?", (item.run_id,))
    }
    if "Stop" in prior:
        raise HTTPException(409, "Sequence stopped")
    required = {
        "Sent": "Validated",
        "Follow-up": "Sent",
        "Reply": "Sent",
        "Meeting booked": "Sent",
        "Meeting held": "Meeting booked",
        "Opportunity": "Meeting held",
    }.get(item.kind)
    if required and required not in prior:
        raise HTTPException(409, "Missing earlier event: " + required)
    if item.kind in prior and item.kind != "Follow-up":
        raise HTTPException(409, "Already logged")
    if item.kind == "Follow-up" and prior.intersection({"Reply", "Meeting booked"}):
        raise HTTPException(409, "Sequence paused for personal follow-through")
    sql = (
        "INSERT INTO activities VALUES(?,?,?,?)"
        if item.kind in {"Validated", "Sent", "Follow-up", "Stop"}
        else "INSERT INTO outcomes VALUES(?,?,?,?)"
    )
    c.execute(
        sql,
        (item.reference, item.run_id, item.kind, now()),
    )


def ledger(c):
    today = date.fromisoformat(now()[:10])
    rows = []
    for i in range(7):
        day = str(today - timedelta(days=i))
        targets = c.execute(
            "SELECT research,validated,sent,followup FROM goals WHERE day=?", (day,)
        ).fetchone()
        n = c.execute(
            """SELECT count(DISTINCT id) FROM runs WHERE substr(stamp,1,10)=?
        AND hash<>'' AND cache=0 AND state<>'Running'""",
            (day,),
        ).fetchone()[0]
        events = dict(
            c.execute(
                "SELECT kind,count(*) FROM history WHERE substr(stamp,1,10)=? GROUP BY kind",
                (day,),
            )
        )
        rows.append(
            {
                "day": day,
                "counts": [n]
                + [events.get(k, 0) for k in ["Validated", "Sent", "Follow-up"]],
                "outcomes": {
                    k: events.get(k, 0)
                    for k in ("Reply", "Meeting booked", "Meeting held", "Opportunity")
                },
                "targets": list(targets) if targets else [None] * 4,
            }
        )
    return rows


def spreadsheet(c):
    buf = io.StringIO()
    out = csv.writer(buf)
    out.writerow(["day_utc", "metric", "actual", "target", "gap_to_target"])
    for row in ledger(c):
        for k, n, t in zip(
            [
                "accounts_researched",
                "contacts_validated",
                "approved_first_touches",
                "followups_completed",
            ],
            row["counts"],
            row["targets"],
            strict=True,
        ):
            out.writerow([row["day"], k, n, t, "" if t is None else max(0, t - n)])
        for kind, count in row["outcomes"].items():
            out.writerow([row["day"], kind.lower().replace(" ", "_"), count, "", ""])
    return buf.getvalue()
