# Fieldwork · AI GTM operations

**Which accounts warrant a conversation about document automation?** I looked for the point where a customer, student or supplier still has to print, fax, mail or manually return something. A form download alone tells me very little about who needs help.

[Open the captured review desk](index.html) · [50 source records and labels](domains.csv) · [Evaluation](docs/evaluation-results.md) · [Interview walkthrough](docs/operations-playbook.md)

Download and open index.html in a browser for the read-only capture. Use the local console below for fresh public requests and persistent decisions. This independent project has no affiliation with the organizations analyzed.

![Overview of measured routing results](docs/overview.png)

## What I would change in outbound

The broad rule recommended 14 of 20 reserved pages for review. Only six met my working criteria. Requiring a manual step reduced the shortlist to five. All five matched the reference labels. One relevant page was missed.

| Decision | Example | Next step |
|---|---|---|
| Explore | [Stanford Health Care](https://stanfordhealthcare.org/for-patients-visitors/medical-records.html) describes paper and online options. | Ask a records operations lead how a signed paper request reaches the same queue as a digital one. |
| Hold | [Clark Construction](https://www.clarkconstruction.com/business-with-us/suppliers) describes a supplier portal. | Identify a specific exception before suggesting another tool. |
| Review a miss | [University of Florida](https://registrar.ufl.edu/forms) supports document upload and a mail alternative. | Test additional wording for mailed submissions on a new sample. |

**Recommendation.** Use the tighter rule to prioritize research. Review borderline accounts before dismissing them. A public page cannot tell us whether the process costs time, who has authority, or whether an organization wants to buy.

## Run the live console

**Windows** · Extract the ZIP and double-click **start_windows.cmd**. Use Python 3.12 with the Windows launcher installed. The first run installs dependencies into a local virtual environment. Keep the terminal open. If the tab does not open, visit http://127.0.0.1:8765.

**Terminal alternative** · From the repository root, use Python 3.12 in a virtual environment.

```sh
python -m pip install -r requirements.txt
python -m src.api
```

1. Click **Run 3 prospects**. The first batch checks Stanford Health Care, Turner Construction and Legal Services NYC. On a fresh database the app makes real HTTPS requests.
2. Open **Prospects**. Check the source, evidence, role hypothesis, BANT fields and execution trace. Approve only a supported draft. Rejection and escalation require a tag. Visit /outbox to inspect local approvals.
3. Open **Weekly 1:1**. Check tagged failures, rep notes and unresolved cases. Print or save the brief. No contact is made.
4. Refresh the dashboard without re-running research. Select **Refresh source** only when a fresh public request is needed. A completed decision locks that account in this local database.

**Optional Gemini** · Stop the default server. From the extracted directory on Windows, run `.venv\Scripts\python.exe -m src.enable`. On other platforms use `python -m src.enable` inside the environment. Enter the key only into the local hidden prompt. Open the console and select Gemini on an undecided eligible record. Check your project billing first. The default path has no AI or Firecrawl fees. The optional model receives filtered public text and can incur charges. It has contract tests but was not run with a provider key for this release.

## How the work is split

HTTPX and BeautifulSoup capture public HTML. Python evaluates source evidence. Weak cases stop before inference. For eligible accounts, the operator can use a template or enable four structured Gemini calls for evidence, role assessment, writing and critique. SQLite stores traces and human decisions. FastAPI serves a local-only interface.

I kept scoring, duplicate checks and reporting in Python and SQL because I want to explain individual holds to a rep and avoid spending tokens on calculations. [Architecture and decisions](docs/architecture-and-decisions.md)

![Live local review of a held account](docs/live.png)

## Evidence and verification

- 50 organizations in five sectors. 19 shortlisted, 10 held, 21 disqualified on available evidence. The captured desk uses rules and templates throughout.
- [First ten checks](evaluation/first-ten.csv) and [repeat network checks](evaluation/network-recheck.csv). One later HTTP error was held and escalated in the local console.
- The 30/20 partition is exploratory. Labels are analyst judgments. Nobody at these organizations confirmed need or purchase authority. No campaign performance, conversion lift, token savings or cost per qualified sale is claimed.
- Experiments show the packaged comparison until all 50 pages are available for a local rerun. Live results can change as public sites change.

```sh
python -m unittest discover -s tests -v
python evaluation/run_benchmark.py
python -m src.check
```

The first two commands are offline. The third independently checks the first ten roster pages over HTTPS and writes private/latest.csv. For all 50 current cached pages use `python evaluation/run_benchmark.py --local`. Use one server process. Keep local.db, keys, reviewer notes and unredacted page captures private.
