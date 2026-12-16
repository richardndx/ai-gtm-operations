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
