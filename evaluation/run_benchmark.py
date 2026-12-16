"""Runs only the reproducible routing comparison. No model or networking."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.core import VERSIONS, Page, assess, db, init, seeds


def run(c):
    rows = c.execute("SELECT * FROM pages").fetchall()
    pages = {r["id"]: Page.model_validate_json(r["page"]) for r in rows}
    if len(pages) != 50:
        raise ValueError(
            "Need all 50 captured pages. Use the packaged compact routing replay instead."
        )
    samples = []
    for a in seeds():
        p = pages[int(a["id"])]
        samples.append(
            {
                **{k: a[k] for k in ["id", "split", "company", "is_icp"]},
                "raw": len(p.text),
                "filtered": len(p.filtered),
                **{v: assess(p, v)[1] for v in VERSIONS},
            }
        )
    return samples


def metrics(samples):
    for split in ("tune", "holdout"):
        group = [r for r in samples if r["split"] == split]
        for v in VERSIONS:
            tp = sum(r[v] == "Review" and int(r["is_icp"]) == 1 for r in group)
            pos = sum(int(r["is_icp"]) for r in group)
            predicted = sum(r[v] == "Review" for r in group)
            yield (
                v,
                split,
                {
                    "n": len(group),
                    "tp": tp,
                    "fp": predicted - tp,
                    "fn": pos - tp,
                    "tn": len(group) - predicted - pos + tp,
                    "precision": round(tp / predicted, 4) if predicted else None,
                    "recall": round(tp / pos, 4) if pos else None,
                    "characters": sum(
                        r["raw" if v == "v1.0" else "filtered"] for r in group
                    ),
                },
            )


if __name__ == "__main__":
    f = Path(__file__).with_name("routing.json")
    if "--local" in sys.argv:
        init()
        with db() as c:
            rows = run(c)
            for v, s, m in metrics(rows):
                c.execute(
                    "INSERT OR REPLACE INTO experiment_runs VALUES(?,?,?)",
                    (v, s, json.dumps(m)),
                )
        if "--export" in sys.argv:
            f.write_text(json.dumps(rows, indent=2))
    else:
        rows = json.loads(f.read_text())
    for result in metrics(rows):
        print(*result)
