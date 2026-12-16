# Run Fieldwork locally

[Back to the project](../README.md) · [Review an account](operations-playbook.md#morning-review)

## Try it without installing anything

Open the [dashboard](https://richardndx.github.io/ai-gtm-operations/) and turn on **Demo mode**.

1. In **Overview**, choose a model and simulate three accounts.
2. Open **Ready for review** to judge a draft. Open **On hold** to see what needs checking before approval.
3. In **Models**, compare sample token counts, response times and costs. **Rule tests** shows how changing the selection rules affects which accounts you find.
4. Open **Weekly review** to see your decisions and feedback.

The demo uses 30 synthetic accounts. Model profiles use different example accounts and illustrative prices. They cannot establish which provider performs best. The demo sends no messages and makes no API calls. Switch it off to return to the original data. Reset the demo or reload the page to clear practice changes.

## Windows

[Download the source ZIP](https://github.com/richardndx/ai-gtm-operations/archive/refs/heads/main.zip), extract it and open **start_windows.cmd** with Python 3.12 and the Windows launcher installed. First use installs the dependencies locally.

## Terminal

In a Python 3.12 virtual environment at the repository root, run

```sh
python -m pip install -r requirements.txt
python -m src.api
```

Open http://127.0.0.1:8765 and choose **Run 3 prospects**. Inspect the source in **Prospects**, review the evidence and open **Weekly review**. The default path makes public web requests without paid model or Firecrawl calls.

## Compare rules and Gemini

Run `python -m src.compare` from the project environment. The hidden prompt accepts a local Gemini key. The script compares the same Stanford page across both paths and saves `private/comparison.json`. It makes up to four provider requests, which may incur charges. Check the stage statuses for errors and cache hits before reporting live results. The comparison uses a separate local database and quota ledger.

## Use Gemini in the dashboard

Stop the server and run `python -m src.enable` in the same environment. Enter a key only into the hidden local prompt. Use Gemini on an undecided eligible record. Confirm billing and data-sharing settings first. Never publish local.db, notes, credentials or raw page captures.

## Reproduce the checks

```sh
python -m unittest discover -s tests -v
python evaluation/run_benchmark.py
python -m src.check
```

The first two commands run offline. The third makes ten public requests and writes private/latest.csv. Experiments use packaged predictions until you run `python evaluation/run_benchmark.py --local` with all 50 pages cached. A changed live source may produce a different result.

## Ten-account Gemini pilot on macOS

[Eight-account checkpoint](evaluation-results.md#outreach-quality-review) · 22 successful calls produced four drafts. Three passed automated review. All four needed edits on closer inspection.

Run `python batch.py` in the activated project environment with the dashboard stopped. The pilot uses ten previously shortlisted organizations, excluding Stanford. It reads public sources and saves drafts for local review. No messaging service is connected. Keep the same local.db across sessions so completed work stays recorded.

- The pilot reserves room for four model calls before starting an account, allows up to 24 calls per UTC day and runs each of the ten accounts at most once. It shares dashboard counters, including the ten-account limit. The separate Stanford comparison uses its own counters. These controls do not guarantee a dollar limit.
- A 65-second pause separates accounts. Unmatched quotes hold only that account. Provider and schema errors stop the session. Inspect the last result before continuing. Failed or interrupted accounts stay marked to prevent duplicate spend.
- For automatic continuation after a local daily limit, install `python -m pip install keyring` and run `python batch.py --schedule`. Keep Terminal open. It starts now, then waits until 9 AM local time the next day if necessary. This mode saves a credential in the macOS login Keychain under Fieldwork Gemini pilot and removes it on normal exit. If the process is killed, remove the entry in Keychain Access. The schedule does not survive a restart or recover automatically from provider errors.
- Run `python batch.py --report` to regenerate `private/batch.json` without calling Gemini. Review the file locally before sharing. No API key is included.

The report includes a next action per account. After recording events in the local dashboard, refresh with `python batch.py --report`. Only an approved, validated and manually sent opening starts the follow-up clock. After four weekdays, review the suggested question against the current source and confirm no external reply or opt-out before sending. The report uses recorded events and has no inbox access. A recorded reply pauses follow-ups. A booked meeting generates a handoff brief for the rep. The operator still confirms interest, recipient, permission and meeting details.

## Compare the revised emails

The [matched retest](evaluation-results.md#paired-writer-and-critic-retest) uses the four original drafts and their saved page hashes. Run `python -m src.retest` from the pilot directory with that database. It shares the dashboard budget and may make up to eight provider requests. Inspect `private/retest.json` for errors, cache hits and the two versions of each message.
