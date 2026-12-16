"""Compare one public source with Gemini in an isolated local ledger."""

import getpass
import json
import os

from . import core, models


def compare():
    core.init()
    baseline = core.process(1, refresh=True)
    with core.db() as c:
        row = c.execute("SELECT * FROM runs WHERE run_id=?", (baseline,)).fetchone()
        if row["state"] != "Review":
            return {"rules": row["state"], "reason": row["reason"], "model": "skipped"}
        page = core.Page.model_validate_json(
            c.execute("SELECT page FROM pages WHERE id=1").fetchone()[0]
        )
    rid = core.process(1, "gemini", imported=page)
    with core.db() as c:

        def summary(run):
            return dict(
                c.execute(
                    "SELECT stamp,hash,state,reason,persona,body,audit FROM runs LEFT JOIN contacts USING(run_id) LEFT JOIN outreach_drafts USING(run_id) WHERE run_id=?",
                    (run,),
                ).fetchone()
            )

        steps = [
            dict(r)
            for r in c.execute(
                "SELECT agent_name,status,input_tokens,output_tokens,latency_ms,failure_reason FROM agent_runs WHERE run_id=? AND agent_name NOT IN ('Extract','ICP') ORDER BY rowid",
                (rid,),
            )
        ]
        return {
            "account": "Stanford Health Care",
            "rules": summary(baseline),
            "provider": models.MODEL,
            "gemini": summary(rid),
            "steps": steps,
            "successful_provider_calls": sum(s["status"] == "ok" for s in steps),
        }


if __name__ == "__main__":
    print(
        "One public Stanford page, up to four Gemini requests. Your provider may charge for usage. No emails."
    )
    if input("Type ENABLE to proceed: ") != "ENABLE":
        raise SystemExit()
    key = getpass.getpass("Gemini API key (hidden): ").strip()
    if not key:
        raise SystemExit("No key entered")
    os.environ["GEMINI_API_KEY"] = key
    folder = core.ROOT / "private"
    folder.mkdir(exist_ok=True)
    core.DB = folder / "comparison.db"
    report = json.dumps(compare(), indent=2)
    (folder / "comparison.json").write_text(report, encoding="utf8")
    print(report)
