# Operating the outbound queue

## Morning review

1. Set the four UTC targets in Overview to match the team's agreed plan. The app caps research at ten runs a day. Set the target independently. Compare completed work with target and inspect specific records behind a miss.
2. Check stopped work, permission concerns and incorrect targeting before increasing volume. If a batch stalls, inspect its most recent trace and source before starting another. A failed capture never counts as completed research.
3. Check the proposed contact's responsibilities against a current, permitted source. Check CRM ownership, duplicate opportunities and suppression status separately. A suggested role is not a verified person.
4. Read the draft against the page. Verify the observation, question, proposed value and next step. Reject an inaccurate draft, leave feedback or escalate a policy question. A local approval locks the record and stores one draft.
5. Export the seven-day CSV. Compare actual activity with agreed goals. A spike in sends without held meetings should trigger a targeting and messaging review before increasing volume.

### Why I held Turner Construction

The supplier page gave me five PDF links and an invitation to become a subcontractor. I still couldn’t tell how a completed application gets back to the team. Before drafting anything, I’d check the return instructions and look for an existing supplier portal.

![Local review queue with Turner Construction on hold pending confirmation of the return method](live.png)

### Activity definitions

| Metric | When it counts | What to verify |
|---|---|---|
| Accounts researched | First fresh successful page per distinct organization per UTC day | Refreshes from cache do not count |
| Contacts validated | Operator logs Validated on an approved account with an external event reference | Check current role, remit, address and permissions in an authorized system |
| Approved outreach executed | Operator logs Sent after validation | Reference the actual authorized delivery record |
| Follow-ups completed | A unique Follow-up event after Sent | Verify no reply, opt-out or owner conflict first |

The console logs operator attestations. It has no direct CRM connection. A duplicate reference is refused. Stop prevents further local sequence entries. Never log practice events as real sales activity. Use opaque IDs, keep names and email addresses out of notes, and record events on the day they occur. A single account supports one contact sequence. Approved records cannot be re-run or reopened in this release.

## Prospecting exercise · Stanford Health Care

**Observation.** The [medical records instructions](https://stanfordhealthcare.org/for-patients-visitors/medical-records.html) describe paper and digital options. That may serve patient preference. It does not establish a bottleneck. Start with the health information management team. Verify who owns release intake before contacting anyone. A general IT executive may own infrastructure without owning this process.

**Draft for review, never sent**

> Subject · Paper and online records requests
>
> I noticed Stanford Health Care gives patients both paper and online ways to request records. When a signed paper authorization arrives, how does your team confirm it reaches the same queue as an online request? I can send a one-page example of how a form and signature can feed a single review process if that would help.

**Why this opening.** The buyer can confirm or correct one observation without committing to a demo. It offers a concrete next step and avoids an unsupported claim about delays, savings or patient outcomes. No patient information is needed.

**Call opening.** “Hi, I’m Richard. I’m calling about how paper records requests reach your team. Do you have a moment, or is there someone else who owns intake?” If they agree, ask them to describe a typical exception without patient details. Ask who resolves it, how often it occurs and what the team measures. Reflect the answer back before offering a solution.

| If the buyer says… | My next move |
|---|---|
| “We already have eSignature.” | “How do requests that start on paper enter that process?” If the workflow is covered, close the sequence. |
| “Patients need the paper option.” | “That makes sense. Does the team have to re-enter anything after receiving it?” Preserve access. Do not pitch eliminating paper. |
| “Send me something.” | Confirm the issue they want illustrated and send only approved material. Ask permission to follow up. |
| “Wrong person.” | Request the appropriate function, pause and verify independently before a new touch. |
| “No budget this quarter.” | Ask whether the issue is still a priority and whether a specific later check-in would help. No meeting credit. |
| “Remove me.” | Stop immediately, follow the CRM suppression procedure and verify it propagated. |

**Follow-up rule.** After four weekdays from a recorded first send, check the inbox and opt-out status before considering one follow-up. A logged reply or booking pauses the sequence. Close the sequence if there’s no response to that follow-up. The local app relies on the operator to record events and never sends email.

### BANT and handoff

Budget, decision authority, a confirmed need and purchase timing are all unknown for this account. A downloadable authorization form confirms none of them.

- **Budget.** Is a change funded or still exploratory?
- **Authority.** Who owns the workflow, and who would sign off on a pilot?
- **Need.** What still requires manual intervention? How often does it happen?
- **Timing.** Is there a process review or deadline driving a decision?

If a relevant owner confirms material pain and agrees to explore it, ask for a 15-minute working session around a redacted example. Send the rep the account, verified contact reference, source, buyer's actual words, known impact, unresolved BANT questions, current solution, objections, agreed time with time zone and next owner. If fit is weak, stop. Record held meeting, accepted opportunity and closed deal separately in the CRM.

## Handling errors and changing the workflow

**Observed incident.** The first ten pages loaded. On a later run the Legal Services NYC page returned an HTTP error. The account moved to Hold. I recorded an escalation in the [weekly view](weekly.png). No draft was released. The response does not establish why the source failed. Recheck the public URL and access conditions before considering a replacement.

| Issue | Routine action within an approved change | Escalation |
|---|---|---|
| Bad source | Verify the URL and rerun an undecided record | Data owner if the source moved or access is restricted |
| Wrong role | Check team ownership and document the mismatch | Campaign owner for a new persona or segment |
| Unsupported claim | Compare source, remove claim in a candidate draft and replay | Hold affected copy if evidence is missing |
| Stalled model | Check run trace and call budget | Engineering for persistent errors or integration changes |
| Suppression conflict | Pause affected work | RevOps for access and permission resolution |

**Tested change.** The original rule accepted any candidate link. Requiring manual-process context removed eight false picks from 20 reserved records. One good account was lost. [See counts and limitations](evaluation-results.md).

**Next proposed change.** Florida’s mail option was missed. Ask the campaign owner to approve a narrow change recognizing “forms may be mailed.” Use the existing cases as regression tests and separately label fresh pages with mailing addresses, retired forms and mixed digital options. Reject an expansion that turns unrelated mailing addresses into eligible prospects.

**Composer test plan.** Compare a basic request to write a relevant email with an instruction requiring one exact observation, one conditional discovery question and a small offer. Keep company evidence and model constant. Blind reviewers to version. Grade account fit, role, evidence, problem relevance, value, brevity and next question. Any unsupported claim blocks release. Log reviewer, source, version, result, correction, sign-off and rollback decision. No live prompt uplift is claimed.

## Weekly 1:1

The console produces recent activity, target comparisons, tagged decisions, escalations and feedback attached to recent decisions. Review older unresolved decisions separately. Tags are reported symptoms until investigated.

- **Results.** Inspect the CSV against agreed daily targets. Separate external work from local approvals.
- **Root cause.** The broad rule accepted unrelated documents. The network failure still needs diagnosis.
- **Corrective action.** Keep evidence filtering, review borderline accounts and seek approval for a narrow language change.
- **Decision needed.** Does an optional paper route justify outreach when a portal exists?
- **Coaching.** Practice the incumbent-vendor objection with a rep. Ask which facts would have made the last handoff useful.

## Discovery beyond outbound

These are proposed discovery interviews and pilot tests. No team adoption is claimed.

| Partner | Question to investigate | Pilot and acceptance measure |
|---|---|---|
| Marketing and SDR | Where do high-intent inbound submissions wait? | Suggest an owner using company and territory. Measure time to first response and wrong assignments. |
| Sales | Which handoffs get returned, and why? | Require confirmed need and an agreed next step. Compare rep acceptance and meetings held. |
| Customer Success | Which onboarding blockers surface too late? | Summarize overdue tasks for account-owner review. Check missed blockers and false alerts. |
| Partnerships | When does a referral overlap an existing deal? | Match referral and opportunity IDs. Hold conflicts and measure duplicates. |
| RevOps | Which field is authoritative for consent and ownership? | Reconcile a read-only sample and block disputed records. Review exceptions before enabling writes. |

For each pilot, shadow one workflow, identify the owner and trigger, agree a baseline and stop conditions with the manager, run in review-only mode, then seek sign-off before widening scope.

## What the work demonstrates

| Area | Evidence | Boundary |
|---|---|---|
| Recurring operations and reporting | Daily goals, run traces, CSV, tagged decisions, seven-day brief | Local operator actions, no team production SLA |
| Targeting and personalization | 50 public records, rule comparison, source-linked review and draft | Company evidence and suggested roles, no verified decision-maker list |
| Troubleshooting and iteration | Real HTTP failure, tested holds, duplicate and schema checks | [Live research and buyer checks](evaluation-results.md#stanford-buyer-check). Writer and critic tested with controlled responses. |
| CRM and spreadsheets | Local activity history, event IDs, spreadsheet export | No Salesforce or HubSpot deployment |
| Prospecting and coaching | Specific opening, objection paths, BANT questions and handoff criteria | Practice material, no completed enterprise calls or quota history |
| Sales, Marketing, CS, Partnerships and RevOps | Proposed workflow interviews, controls and measures | No stakeholder sign-off or deployed cross-team agents |
| Commercial success | Measure qualified meetings held per delivered account, rep acceptance and signed value in a real pilot | No observed reply, meeting, opportunity or revenue outcome |
