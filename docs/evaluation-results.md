# What changed when I stopped treating every form as a lead?

## Capture

On December 16, 2026, 50 selected public HTML pages yielded 965 unique-per-page candidate links including 642 PDF links. Links include reference material. Neither count represents leads. Sources were purposefully selected and inaccessible candidates were replaced during curation. The first ten selected URLs passed direct HTTPX and BeautifulSoup checks. On a separate repeat check nine succeeded and one returned an HTTP error. See the two CSVs in evaluation. The capture measures the pages available during collection, not general web success rates.

## Comparison

| Subset | Rule | Correct picks | False picks | Missed | Correct exclusions | Precision | Recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development, 30 | Candidate link | 12 | 16 | 0 | 2 | 42.9% | 100% |
| Development, 30 | Manual context | 12 | 2 | 0 | 16 | 85.7% | 100% |
| Reserved, 20 | Candidate link | 6 | 8 | 0 | 6 | 42.9% | 100% |
| Reserved, 20 | Manual context | 5 | 0 | 1 | 14 | 100% | 83.3% |

v1.0 accepts any candidate link. v1.1 requires relevant workflow language and manual cues. v1.2 adds explicit exclusions. v1.3 preserves routing and enables cache reuse. The final two changes did not add accuracy on this sample. These are versioned rules on stored pages, not a live model A/B test. Cached latency needs a matched timing study.

**Why the numbers need context.** A positive label means there is enough public evidence to explore a concrete manual handoff or constrained intake path. Zero means insufficient evidence on this page. Hold counts as unselected. Each sector contributes six development and four reserved organizations. Label rationales were curated from the same sources used in design, with no independent reviewer or blinded validation. Healthcare is overrepresented among positives. The reserved subset is small and should not be reused as an untouched external benchmark. Role labels are hypotheses, not verified people.

**Missed opportunity.** Florida offers secure upload and also allows forms to be mailed. The phrase matcher missed that variant. Before changing it, check more examples of mail instructions and false positives such as an unrelated mailing address. A print option for project plans at McCarthy illustrates the opposite failure. A readable document does not prove manual intake.

## Efficiency

Across 50 pages 197,984 cleaned characters became 61,892 candidate evidence characters, a 68.7% decrease. This measures text length only. Billing depends on the tokenizer, prompts, schemas, output and retries. The captured review used zero model requests. Model quality, reviewer approval rate on verified leads and cost per correctly qualified approval remain unmeasured.

For a future comparison, freeze fresh documents and obtain independent labels first. Blind reviewers to variant. Grade account fit, persona ownership, evidence support, problem relevance, value, clarity and next question. Record reviewer agreement and abstentions. Compare actual total model spend divided by correctly qualified, approved unique accounts. A zero denominator means unavailable. A final commercial pilot would require permission and measured held meetings or wins.

## Stanford buyer check

**Live Gemini 3.1 Flash-Lite run · December 16, 2026, 21:25:09 UTC**

The local comparison log recorded two successful provider calls.

| Stage | Input tokens | Output tokens | Stage time |
|---|---:|---:|---:|
| Research | 815 | 46 | 1,599.9 ms |
| Buyer | 66 | 48 | 936.5 ms |
| **Total** | **881** | **94** | **2,536.4 ms** |

At [Google’s standard text rates](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite), the paid equivalent was **$0.00036125** for the two stages, calculated as `(881 × $0.25 + 94 × $1.50) / 1,000,000`. The log does not establish a billed charge. Timing excludes page acquisition. Neither the writer nor the critic ran, so a complete draft would require a separate measurement.

**Cached replay · 21:25:54 UTC**

In the replay, both paths used the same Stanford Health Care records page, verified by matching content hashes. The rules path proposed a health information management director and generated a template for review. The Gemini 3.1 Flash-Lite path reused cached research and buyer responses. The buyer response was `Unknown`, so the workflow held the account before writing or critiquing copy.

**Operator decision.** Keep the account under consideration and verify who owns paper release requests before drafting. The original “Wrong Persona” tag also covers an unknown owner. This case shows why a reviewer should distinguish missing evidence from a confirmed mismatch.

The replay made zero new provider calls and consumed zero new model tokens. The 0.2 ms research and 0.0 ms buyer timings measure rounded local cache lookups. This check demonstrates that the workflow stops when the buyer is unknown. It leaves comparative writing quality untested.

To inspect prior non-cached attempts on a Mac from the project root, run this read-only query. Each comparison replaces the JSON summary while the local database retains stage history.

```sh
sqlite3 -readonly -header -column private/comparison.db "
SELECT stamp, agent_name, status, input_tokens, output_tokens, agent_runs.latency_ms
FROM agent_runs JOIN runs USING(run_id)
WHERE mode='gemini' AND agent_name IN ('Research','Buyer','Copy','QA')
AND status!='cache' ORDER BY runs.rowid, agent_runs.rowid"
```

## Partial pilot

On December 16, four of ten planned organizations reached the research stage. BECU, UC San Diego and UCLA Health each returned an unknown buyer. Houston Methodist stopped after research with a ValueError before buyer assessment. The original validator required an exact quote match. The report did not include the rejected model quote, so the precise discrepancy is unknown.

Seven successful Gemini calls consumed 2,065 input and 324 output tokens with no cache hits. The total recorded time across provider stages was 22.69 seconds, excluding extraction and pauses. At the rates above the paid equivalent was about $0.001 for these four partial paths. No writer or critic ran. There were no drafts or sends.

**Correction and retest.** Separate an unknown owner from a conflicting role. Supply a short verified context window for functional role assessment. A plausible department still requires contact validation. Compare continuous quotes after normalizing whitespace and hold unmatched quotes without stopping unrelated accounts. Offline regression tests cover both cases. The remaining six accounts will use the revised logic and should be reported separately.
