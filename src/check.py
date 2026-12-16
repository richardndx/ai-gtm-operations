"""Verify HTTPX extraction on the ten reference URLs. Independent of Gemini."""

import csv
import os
import time

from .core import ROOT, fetch, seeds

if __name__ == "__main__":
    root = ROOT / "private"
    root.mkdir(exist_ok=True)
    with (root / "latest.csv").open("w", newline="", encoding="utf8") as f:
        out = csv.writer(f)
        out.writerow(
            [
                "id",
                "company",
                "status",
                "characters",
                "pdf",
                "candidate_links",
                "milliseconds",
                "source",
            ]
        )
        for a in seeds()[:10]:
            t = time.perf_counter()
            try:
                p = fetch(a["url"], trusted_proxy=os.getenv("MANAGED_DNS") == "proxy")
                result = [
                    "OK",
                    len(p.text),
                    sum(l["kind"] == "pdf" for l in p.links),
                    len(p.links),
                ]
            except Exception as exc:  # noqa: BLE001 - keep checking remaining pages
                result = [type(exc).__name__, 0, 0, 0]
            row = [
                a["id"],
                a["company"],
                *result,
                round((time.perf_counter() - t) * 1000),
                a["url"],
            ]
            print(*row, flush=True)
            out.writerow(row)
