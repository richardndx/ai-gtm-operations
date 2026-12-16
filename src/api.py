import json
import os
import re
from datetime import UTC, datetime, timedelta
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .activity import Activity, Goals, ledger, record, spreadsheet
from .core import ROOT, db, init, now, process, seeds

gate = Lock()
app = FastAPI(docs_url=None, redoc_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.middleware("http")
async def local(request: Request, next_handler):
    if request.method != "GET" and (
        request.headers.get("x-local-action") != "review"
        or request.headers.get("origin", "")
        not in ("", "http://" + request.headers["host"])
    ):
        return JSONResponse({"detail": "Local console only"}, status_code=403)
    return await next_handler(request)


@app.get("/", response_class=HTMLResponse)
def index():
    return (ROOT / "dashboard/index.html").read_text(encoding="utf8")


def snapshot(public=False):
    with db() as c:

        def rows(q):
            return [dict(r) for r in c.execute(q)]

        accounts = rows("""SELECT a.*,r.run_id,r.stamp,r.mode,r.state,r.score,r.reason,r.evidence,r.cache,r.latency_ms,t.persona,t.bant,d.body,d.audit,
        p.hash,json_array_length(p.page,'$.links') as links,
        (SELECT count(*) FROM json_each(p.page,'$.links') WHERE value->>'kind'='pdf') AS pdf,
        s.action,s.tag,s.note,f.note as feedback
        FROM accounts a LEFT JOIN runs r ON r.rowid=(SELECT max(rowid) FROM runs WHERE id=a.id)
        LEFT JOIN pages p ON p.id=a.id AND p.hash=r.hash LEFT JOIN contacts t USING(run_id)
        LEFT JOIN outreach_drafts d USING(run_id) LEFT JOIN decisions s USING(run_id) LEFT JOIN feedback f USING(run_id) ORDER BY a.id""")
        labels = {int(x["id"]): x["rationale"] for x in seeds()}
        for a in accounts:
            a["reference"] = labels[a["id"]] if public else ""
            a["samples"] = [
                dict(x)
                for x in c.execute(
                    """SELECT value->>'kind' as kind, value->>'label' as label,value->>'url' as url FROM pages,json_each(page,'$.links') WHERE pages.id=? AND pages.hash=? AND instr(value->>'url','?')=0 ORDER BY kind='pdf' DESC LIMIT 4""",
                    (a["id"], a["hash"]),
                )
            ]
            if public:
                for k in ["feedback", "note", "tag", "action"]:
                    a[k] = None
                if a["evidence"]:
                    a["evidence"] = re.sub(
                        r"[\d(). -]{8,}\d",
                        "[number]",
                        " ".join(a["evidence"].split()[:16]),
                    )
        report = rows(
            """SELECT r.id,r.stamp,r.run_id,r.mode,a.* FROM runs r JOIN agent_runs a USING(run_id) ORDER BY r.rowid DESC,a.rowid"""
        )
        bench = [
            dict(version=v, split=s, **json.loads(m))
            for v, s, m in c.execute("SELECT * FROM experiment_runs")
        ]
        if not bench:
            from evaluation.run_benchmark import metrics

            bench = [
                dict(version=v, split=s, **m)
                for v, s, m in metrics(
                    json.loads((ROOT / "evaluation/routing.json").read_text())
                )
            ]
        return {
            "accounts": accounts,
            "ledger": [] if public else ledger(c),
            "events": [] if public else rows("SELECT * FROM activities ORDER BY rowid"),
            "trace": report,
            "benchmark": bench,
            "gemini": not public
            and bool(os.getenv("GEMINI_API_KEY"))
            and os.getenv("ENABLE_GEMINI") == "yes",
            "budget": {
                u: n
                for u, n in c.execute(
                    "SELECT unit,sum(amount) FROM budget WHERE substr(stamp,1,10)=? GROUP BY unit",
                    (now()[:10],),
                )
            },
            "outbox": 0
            if public
            else c.execute("SELECT count(*) FROM outbox").fetchone()[0],
            "versions": rows("SELECT * FROM prompt_versions ORDER BY version"),
            "week": []
            if public
            else rows(
                """SELECT a.company,d.*,f.note AS feedback FROM decisions d JOIN runs r USING(run_id) JOIN accounts a ON r.id=a.id LEFT JOIN feedback f USING(run_id) WHERE julianday(d.stamp)>=julianday('now')-7"""
            ),
        }


@app.get("/data")
def get_data():
    return snapshot()


class Batch(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=3)
    mode: Literal["rules", "gemini"] = "rules"
    refresh: bool = False


@app.post("/run")
def run(batch: Batch):
    if len(set(batch.ids)) != len(batch.ids) or not all(
        1 <= i <= 50 for i in batch.ids
    ):
        raise HTTPException(400, "Use unique roster IDs")
    if batch.mode == "gemini" and not (
        os.getenv("GEMINI_API_KEY") and os.getenv("ENABLE_GEMINI") == "yes"
    ):
        raise HTTPException(403, "Model disabled")
    if not gate.acquire(False):
        raise HTTPException(409, "Another batch is running")
    try:
        with db() as c:
            for i in batch.ids:
                if c.execute(
                    "SELECT 1 FROM decisions JOIN runs USING(run_id) WHERE runs.id=?",
                    (i,),
                ).fetchone():
                    raise HTTPException(
                        409, "Decision locked. Choose an undecided account."
                    )
            if (
                c.execute(
                    "SELECT count(*) FROM budget WHERE unit='account' AND substr(stamp,1,10)=?",
                    (now()[:10],),
                ).fetchone()[0]
                + len(batch.ids)
                > 10
            ):
                raise HTTPException(429, "Daily limit. No batch started.")
        return {"runs": [process(i, batch.mode, batch.refresh) for i in batch.ids]}
    finally:
        gate.release()


class Review(BaseModel):
    run_id: str
    action: Literal["Approve", "Reject", "Escalate", "Feedback"]
    note: str = Field(default="", max_length=600)
    tag: Literal[
        "",
        "Wrong persona",
        "Unsupported claim",
        "Weak pain point",
        "Bad ICP fit",
        "Scrape failure",
        "Permissions",
        "Other",
    ] = ""


@app.post("/decision")
def decision(d: Review):
    with gate, db() as c:
        c.execute("BEGIN IMMEDIATE")
        r = c.execute(
            """SELECT r.*,body FROM runs r LEFT JOIN outreach_drafts USING(run_id) WHERE run_id=? AND r.rowid=(SELECT max(rowid) FROM runs WHERE id=r.id)""",
            (d.run_id,),
        ).fetchone()
        if not r or r["state"] == "Running":
            raise HTTPException(409, "Refresh the active run")
        if d.action == "Feedback":
            if not d.note.strip():
                raise HTTPException(400, "Note required")
            c.execute("INSERT OR REPLACE INTO feedback VALUES(?,?)", (d.run_id, d.note))
            return {"saved": True}
        if c.execute("SELECT 1 FROM decisions WHERE run_id=?", (d.run_id,)).fetchone():
            raise HTTPException(409, "Already reviewed")
        if d.action == "Approve":
            if (
                r["state"] != "Review"
                or not r["body"]
                or r["stamp"] < (datetime.now(UTC) - timedelta(days=30)).isoformat()
            ):
                raise HTTPException(409, "No current eligible draft")
            c.execute(
                "INSERT INTO outbox VALUES(?,?,?,?)",
                (r["id"], d.run_id, r["body"], now()),
            )
        elif not d.tag:
            raise HTTPException(400, "Choose a reason")
        c.execute(
            "INSERT INTO decisions VALUES(?,?,?,?,?)",
            (d.run_id, now(), d.action, d.tag if d.action != "Approve" else "", d.note),
        )
        return {"saved": True}


@app.get("/outbox")
def outbox():
    with db() as c:
        return [
            dict(r)
            for r in c.execute(
                "SELECT company,body,stamp FROM outbox JOIN accounts USING(id)"
            )
        ]


@app.post("/activity")
def activity(item: Activity):
    with db() as c:
        record(c, item)
    return {"saved": True}


@app.post("/goals")
def save_goals(g: Goals):
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO goals VALUES(?,?,?,?,?)",
            (now()[:10], g.research, g.validated, g.sent, g.followup),
        )
    return {"saved": True}


@app.get("/activity.csv")
def download_activity():
    with db() as c:
        return Response(
            spreadsheet(c),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=weekly-activity.csv"},
        )


def export():
    data = snapshot(True)
    if any(a["mode"] != "rules" for a in data["accounts"]):
        raise ValueError("Export a clean rules-only review database")
    source = (ROOT / "dashboard/index.html").read_text(encoding="utf8")
    (ROOT / "index.html").write_text(
        source.replace(
            "<script>",
            "<script>window.FIELDWORK_CAPTURE="
            + json.dumps(data).replace("<", "\\u003c")
            + ";\n",
            1,
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    init()
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765)
