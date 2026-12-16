# Fieldwork | Outbound research and AI quality control

**[Open the dashboard](https://richardndx.github.io/ai-gtm-operations/)** · [Before and after emails](docs/outreach.md) · [Sales playbook](docs/operations-playbook.md) · [Test results](docs/evaluation-results.md) · [Run locally](#run-it)

A sales rep has ten minutes to prepare for a call. Which account deserves that time, who might own the workflow, and what can the rep ask without assuming the prospect has a problem?

[![Explore the 50-account research dashboard](docs/overview.png)](https://richardndx.github.io/ai-gtm-operations/)

## What changed after review

**Targeting.** A contractor’s printable drawings triggered the same rule as a signed records request. Requiring evidence of a manual step cut the shortlist from 14 to five on 20 project-labeled pages. Eight false picks dropped out, along with one relevant account. The next review should sample the holds for missed opportunities.

**Messaging.** In a separate [eight-account Gemini run](docs/evaluation-results.md#outreach-quality-review), three of four drafts passed automated review. One recommended a portal to Cleveland Clinic, which already offers MyChart. I added checks for existing digital options, repeated sentences and unsupported claims. Replaying the four drafts flagged all four for editing. The checks still need testing on new accounts.

**First week at Intellistack.** I would sit with an outbound rep and review ten accepted and rejected accounts together. I’d ask which signal earned a conversation, where the wrong person was selected and what the rep rewrote. Then I’d test one approved change on fresh accounts and track rep acceptance, replies and meetings held.

The public dashboard shows a read-only capture of [50 public pages](domains.csv). The target profile is my hypothesis for document automation. Intellistack has not validated it. No outreach was sent. The local app records decisions and follow-ups separately.

## Three decisions a rep can use

| Account and public evidence | Decision | Next question |
|---|---|---|
| [Stanford Health Care](https://stanfordhealthcare.org/for-patients-visitors/medical-records.html) describes paper and online records requests. | **Research further.** Check who owns the release process. | How do staff confirm that paper and online requests reach the same queue? |
| [Clark Construction](https://www.clarkconstruction.com/business-with-us/suppliers) describes a supplier portal. | **Hold.** A generic pitch for digital forms ignores their current tool. | Does an exception still require someone to collect documents outside the portal? |
| [University of Florida](https://registrar.ufl.edu/forms) accepts uploaded forms and offers a mail option. | **Investigate a miss.** The rule did not recognize “mailed.” | Would adding that variant also flag unrelated mailing addresses? |

The product hypothesis is that forms, document generation or signatures might simplify a manual handoff. A buyer has to confirm the problem. The [outbound guide](docs/operations-playbook.md) follows one account from a first email through objections, discovery, follow-up and a decision about a sales handoff.

## How I designed it

1. **Start with evidence.** Save the page URL, capture time and hash. Extract readable text and identify document links without downloading the documents.
2. **Decide where to spend attention.** Python scores observable signals. Weak records stop. Uncertain ones go on hold. Stronger records get a suggested role and draft for review.
3. **Bound the model’s job.** Optional Gemini stages select a source quote, evaluate the role, write copy and critique it. Each handoff has a schema. A quote missing from the source blocks the draft.
4. **Keep a person accountable.** The reviewer can approve locally, reject with a tag, escalate or record feedback. Approval creates one local outbox entry. External activity requires a separate operator record.
5. **Close the loop.** Track daily goals, export seven days of activity to a spreadsheet and bring the top failure reasons, open questions and rep feedback to a weekly review.

| Design choice | Benefit | Trade-off |
|---|---|---|
| Plain Python and SQLite | Inspect one decision from source to outbox on a laptop | One operator and one server process |
| Rules before inference | Reproducible scoring and fewer opportunities for unnecessary calls | Wording variations can hide good accounts |
| Short evidence windows and 30-day caches | Less repeated work | Context and recent changes can be missed |
| Manual approval and activity references | A saved draft cannot inflate send counts | Delivery and buyer identity require external verification |

[Scoring, API boundaries and cost controls](docs/architecture-and-decisions.md)

## What happens when something fails?

Legal Services NYC loaded during the first check. A later request returned an HTTP error. The console held the account, blocked approval and recorded the escalation in the [weekly brief](docs/weekly.png). The cause of the HTTP error remains unknown. Verify the URL and access conditions before retrying.

| Risk | System behavior | Operator action |
|---|---|---|
| Missing text or failed request | Hold with an error trace | Verify the public source and retry before a final disposition |
| Unsupported quote, model rejection or malformed response | Stop or hold the record | Compare the source and rubric, then tag or escalate |
| Duplicate or superseded approval | Refuse the write | Refresh and review the newest run |
| Missing permission or questionable targeting | Operator holds or escalates | Ask RevOps or the campaign owner before proceeding |
| Request budget exhausted | Refuse the batch or hold the affected model stage | Check reservations and wait for reset |

## Does it work?

| Check | Observed result |
|---|---|
| [Source capture](evaluation/extraction.csv) | 50 selected pages. 19 review, 10 hold, 21 disqualified on available evidence. |
| [First ten](evaluation/first-ten.csv) and [repeat check](evaluation/network-recheck.csv) | 10/10 initial captures. 9/10 on repeat. |
| [Reserved-page comparison](docs/evaluation-results.md) | Precision rose from 6/14 to 5/5. Recall fell from 6/6 to 5/6. Small, project-labeled sample. |
| [Second pass on ten shortlisted accounts](evaluation/pilot.csv) | Ten sources rechecked, ten drafts awaiting review. No outreach sent. |
| Context filtering | 197,984 to 61,892 characters. Actual token savings remain unmeasured. |
| [Automated tests](tests/test_ops.py) | 24 local tests passed, including a malformed model reply, duplicate events and a stale approval. |
| Browser checks | Opened the capture at desktop and mobile widths. Tested the live batch, local approval, escalation, goals and weekly totals in Chromium. |

These checks cover research and routing. They do not measure response rates, meetings, sales or actual Gemini quality. The [operations evidence map](docs/operations-playbook.md#what-the-work-demonstrates) distinguishes working controls from proposed field exercises.

## Run it

**Windows** · [Download the source ZIP](https://github.com/richardndx/ai-gtm-operations/archive/refs/heads/main.zip), extract it and open **start_windows.cmd** with Python 3.12 and the Windows launcher installed. First use installs the dependencies locally.

**Terminal** · In a Python 3.12 virtual environment at the repository root, run

```sh
python -m pip install -r requirements.txt
python -m src.api
```

Open http://127.0.0.1:8765 and choose **Run 3 prospects**. Inspect the source in **Prospects**, review the evidence and open **Weekly 1:1**. The default path makes public web requests without paid model or Firecrawl calls.

![Local review of a held contractor account](docs/live.png)

**One-account comparison** · Run `python -m src.compare` from the project environment. The hidden prompt accepts a local Gemini key. The script compares the same Stanford page across both paths and saves `private/comparison.json`. It makes up to four provider requests, which may incur charges. Check the stage statuses for errors and cache hits before reporting live results. The comparison uses a separate local database and quota ledger.

**Optional model run** · Stop the server and run `python -m src.enable` in the same environment. Enter a key only into the hidden local prompt. Use Gemini on an undecided eligible record. Confirm billing and data-sharing settings first. Never publish local.db, notes, credentials or raw page captures.

**Reproduce the checks**

```sh
python -m unittest discover -s tests -v
python evaluation/run_benchmark.py
python -m src.check
```

The first two commands run offline. The third makes ten public requests and writes private/latest.csv. Experiments use packaged predictions until you run `python evaluation/run_benchmark.py --local` with all 50 pages cached. A changed live source may produce a different result.

## Ten-account Gemini pilot on macOS

[Eight-account checkpoint](docs/evaluation-results.md#outreach-quality-review) · 22 successful calls produced four drafts. Three passed automated review. All four needed edits on closer inspection.

Run `python batch.py` in the activated project environment with the dashboard stopped. The pilot uses ten previously shortlisted organizations, excluding Stanford. It reads public sources and saves drafts for local review. No messaging service is connected. Keep the same local.db across sessions so completed work stays recorded.

- The pilot reserves room for four model calls before starting an account, allows up to 24 calls per UTC day and runs each of the ten accounts at most once. It shares dashboard counters, including the ten-account limit. The separate Stanford comparison uses its own counters. These controls do not guarantee a dollar limit.
- A 65-second pause separates accounts. Unmatched quotes hold only that account. Provider and schema errors stop the session. Inspect the last result before continuing. Failed or interrupted accounts stay marked to prevent duplicate spend.
- For automatic continuation after a local daily limit, install `python -m pip install keyring` and run `python batch.py --schedule`. Keep Terminal open. It starts now, then waits until 9 AM local time the next day if necessary. This mode saves a credential in the macOS login Keychain under Fieldwork Gemini pilot and removes it on normal exit. If the process is killed, remove the entry in Keychain Access. The schedule does not survive a restart or recover automatically from provider errors.
- Run `python batch.py --report` to regenerate `private/batch.json` without calling Gemini. Review the file locally before sharing. No API key is included.

The report includes a next action per account. After recording events in the local dashboard, refresh with `python batch.py --report`. Only an approved, validated and manually sent opening starts the follow-up clock. After four weekdays, review the suggested question against the current source and confirm no external reply or opt-out before sending. The report uses recorded events and has no inbox access. A recorded reply pauses follow-ups. A booked meeting generates a handoff brief for the rep. The operator still confirms interest, recipient, permission and meeting details.
