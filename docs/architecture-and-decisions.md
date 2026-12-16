# Architecture and decisions

## How I decide what deserves tokens

I start with a source page rather than a company name. A specific records-release page is more informative than corporate navigation. I retain its link so a rep can inspect what triggered the recommendation.

| Choice | Why | Limitation |
| --- | --- | --- |
| Explicit Python steps | Each stage can fail individually and leave a trace. | No distributed queue or automatic replay service. |
| Allowlisted roster of HTTPS pages | Predictable scope, no arbitrary URL submission in the UI. | Add new sources manually before rebuilding the local database. |
| Parse first | Script, navigation and style text are removed. Document links are detected without fetching PDFs. | Dynamic pages may fail. A hold costs less than a speculative model call. |
| Short evidence window | Up to 6,000 characters of relevant lines, of which up to 3,500 go to research. | Context loss can hide exceptions. Inspect the original before approval. |
| Deterministic routing | A rep can see how a record reached the queue. | Phrase matching cannot establish actual workload. |
| Stage-specific schemas | Research returns a quote and hypothesis, the role check returns a role and rationale, the writer returns three fields and the critic returns a decision with a reason. | A valid shape does not mean a correct answer. |
| Reuse validated responses | Hash the request, including model, schema and instructions. No re-generation for identical inputs during the cache window. | A source refresh may still reuse unchanged model inputs. |
| Separate approval and delivery | Rejections require a reason. One local outbox row per account. | No CRM integration, outreach or calendar booking. |

## Score and evidence

All five enrolled sectors receive 20 points. Workflow terms add 25, a manual-channel match adds 35, a linked PDF adds 10, and multiple manual cues add 10. Current routing caps retired or irrelevant processes at 45. Below 50 stops, 50–74 goes on hold and 75–100 permits review. Scores are rubric points, never probabilities. Size is excluded because the selected pages cannot reliably establish it. No automatic trust is placed in names, role authority or BANT fields.

## Limits

Ten dashboard account runs per UTC day, up to three per batch, six model reservations per account run and 30 per day. Daily token guard uses 150,000 estimated units from UTF-8 request bytes plus 1,024 reserved output units per request. This is an application guard, not a provider billing cap. A failed request retains its reservation. Raw request bodies and credentials do not enter the public capture. Actual provider token usage, if returned, is logged separately. Paid equivalents use $0.25 and $1.50 per million input and output tokens respectively. Check the [pricing page](https://ai.google.dev/gemini-api/docs/pricing) before enabling [structured output](https://ai.google.dev/gemini-api/docs/structured-output). Missing usage is unknown.

Page cache is 30 days. Model cache is separate. A missing page or malformed response stops that run. Source text is untrusted. No model has permission to browse, send or write to a CRM. A source quote must match captured text. A simple instruction screen and a critic reduce risk but cannot certify safety. Restrict processing to reviewed organizational pages. The opt-in managed DNS setting is only for a trusted operator-managed proxy resolving the fixed roster. Leave it unset on a laptop.

## Deployment boundary

Use the root index.html alone for a read-only static preview. It contains captured routes and short excerpts. Do not deploy the API publicly. The console runs on loopback with local SQLite. Reviewed decisions are final in the MVP. Use a separate private working directory for a fresh interview run. Rule-only snapshot regeneration requires a populated clean local database and explicit review of the output before sharing.
