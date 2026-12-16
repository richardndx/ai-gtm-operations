# Fieldwork | AI outbound operations

**[Open the dashboard](https://richardndx.github.io/ai-gtm-operations/)** · [Before and after emails](docs/outreach.md) · [Sales playbook](docs/operations-playbook.md) · [Pilot results](docs/evaluation-results.md) · [Run locally](#run-it)

Fieldwork helps a sales team decide which accounts to research, which messages need another look and when to pause outreach. I built it to see how much of that work I could automate without losing sight of what a prospect actually said on their website.

Turn on **Demo mode** to review sample drafts, check why an account is on hold and compare simulated models. Practice stays in your browser and uses no API credits.

[![Fieldwork dashboard showing 19 accounts ready for review, 10 on hold and 21 disqualified](docs/overview.png)](https://richardndx.github.io/ai-gtm-operations/)

The public dashboard shows a read-only snapshot of [50 organizations](domains.csv). The separate Gemini pilot covered eight accounts. No emails were sent.

## The email I would have stopped

The AI suggested a patient portal to Cleveland Clinic. Its reviewer approved the draft after seeing a quote about fax and mail. The [same page](https://my.clevelandclinic.org/patients/information/medical-records) already offered MyChart.

I rewrote the opening around the one thing the page couldn’t tell me.

> Your records page lists MyChart alongside fax and mail. When someone follows up in MyChart about a faxed request, how does your team check whether it arrived?

In the [eight-account pilot](docs/evaluation-results.md#outreach-quality-review), three of four drafts passed automated review. I found problems in all four. I added checks for existing digital options, repeated sentences and language that made an optional step sound mandatory. Replaying the drafts flagged all four. The next test is to try the checks on fresh accounts.

## How I decide who to pursue

My first rule treated a contractor’s printable drawings like a signed authorization form. I tightened it to look for a manual step that document automation could simplify.

| Account | My decision | What would change it |
|---|---|---|
| Stanford Health Care | Investigate. Patients can request records on paper or online. | Verify who owns intake and ask whether the two routes ever require duplicate work. |
| Turner Construction | [Hold](docs/operations-playbook.md#why-i-held-turner-construction). Five PDF links still left the return process unclear. | Find the submission instructions before suggesting a change. |
| University of Florida | Revisit. The rule missed the word “mailed.” | Test that wording against unrelated mailing addresses before expanding the rule. |

On [20 pages I labeled](docs/evaluation-results.md#comparison), the tighter rule cut the shortlist from 14 accounts to five. It removed eight irrelevant picks and missed one relevant account. That’s why I’d sample the holds as well as the shortlist.

## Running the queue

I built the local console around four daily targets. It tracks accounts researched, contacts validated, approved outreach sent and follow-ups completed. A cached page adds no research credit. A draft approval never counts as a send.

When the Legal Services NYC page failed on a repeat visit, I held the account and [logged the escalation](docs/weekly.png). The weekly brief brings those cases together with activity totals, rejection reasons and rep feedback. The operator can export seven days of activity as a CSV.

The [sales playbook](docs/operations-playbook.md) walks through a first call, objections and a meeting handoff. A recorded reply pauses follow-ups. The operator logs external activity manually.

## Run it

The local app uses Python, FastAPI and SQLite. Gemini is optional. It has no email sender or CRM connection.

[Setup and testing](docs/running-locally.md) · [Design decisions](docs/architecture-and-decisions.md) · [Evaluation results](docs/evaluation-results.md) · [Automated tests](tests/)
