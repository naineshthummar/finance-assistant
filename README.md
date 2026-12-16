# Finance Assistant

Finance Assistant answers questions about SEC 10-K filings using structured financial tables, a calculator and page citations.  
A 7B row selector with V4 fallback raised correct answers with a matching page from **16/50 to 34/50** in an exploratory analysis and from **3/25 to 22/25** on [fresh numeric questions](pilot/confirmation/README.md) selected from extractable rows in the same five filings. Fine-tuning showed no clear advantage over constrained decoding.  
[Open the interactive demo](https://huggingface.co/spaces/Naineeshthummar/finance-assistant) · [Watch the walkthrough](media/pilot.mp4)

**This is not investment advice.**

**[Explore the saved 7B answers](https://huggingface.co/spaces/Naineeshthummar/finance-assistant)** · Inspect all 25 precomputed questions, including misses, selected rows, arithmetic and PDF links. Below the replay, ask a live question about one of ten companies. Try “How much did Apple spend on research and development in 2024?”

| Qwen 1.5B Q4_K_M · 20 warm requests | p50 | p95 | Peak host RAM |
|---|---:|---:|---:|
| [GitHub Actions CPU, two threads](live/cpu.json) | 4.58 s | 5.45 s | 1,919 MiB |
| [Kaggle Tesla T4, one GPU](live/gpu.json) | 0.335 s | 0.586 s | 1,432 MiB |

| [Live Space audit](live/audit/v2/README.md) | Checked correct | Correct with matching page | Refusals | Timeouts |
|---|---:|---:|---:|---:|
| New companies · default | 36/60 | 26/50 | 34 | 0 |
| New companies · Qwen enabled | 36/60 | 26/50 | 30 | 4 |
| Original holdout · either mode | 7/25 | 7/25 | 18 | 0 |
| Fresh mixed set · either mode | 10/20 | 5/15 | 15 | 0 |

**Default lookup improved from 11/85 to 43/85 checked responses** on the [previously audited questions](live/audit/README.md). These are development results because the earlier audit informed the changes. The 43 successes include 33 answers with matching pages and 10 correct refusals. Optional Qwen 1.5B runs only on unresolved eligible questions. It added no correct answers and timed out four times. Both modes missed every narrative and cover-page question on the fresh mixed set.

The latency figures are local Python inference measurements, including refusals. A separate T4 run peaked at 1,427 MiB of GPU memory. Browser performance varies by device. These timings predate the ratio guard described in the method. [Method and limitations](live/README.md#measurement) · [CPU run](https://github.com/naineshthummar/finance-assistant/actions/runs/49758333709)

**[Structured tables](pilot/table-results/README.md)** · In a follow-up on the same five additional companies, a 7B row selector with Decimal arithmetic and V4 fallback raised correct answers with a matching page from 16/50 to 34/50. There were 21 gains and 3 losses on the paired citation outcome (two-sided exact McNemar p = 0.00028). With five companies, the [issuer-level sign-flip test](pilot/confirmation/README.md#sensitivity-to-shared-companies) gave p = 0.0625 for each study. Correct refusals fell from 9/10 to 7/10. [V5 training](train/v5/README.md) produced mixed results, so V4 remains the default adapter.

[Five additional companies](pilot/newco-protocol.md) · V4 retrieved a labeled page for 44/50 answerable questions. It returned 33/60 correct checked responses, including nine refusals. Only 16/50 answers were correct with a labeled page.

**[Four-model comparison](pilot/baselines/table.md)** · On 25 held-out questions, constrained 1.5B produced 12 correct checked answers versus 10 for V4 (paired p = 0.625). With matching pages, the counts were 9 versus 7 (p = 0.50). This small sample establishes neither superiority nor equivalence. [Methods and replay](pilot/baselines/README.md)

[Design decisions](docs/design-decisions.md) · [Independent review pending](review/README.md) · [Python checks](.github/workflows/quality.yml) · [Historical experiments](archive/README.md)

[Architecture](pilot/architecture.md) · [Evaluation protocol](pilot/protocol.md) · [Run locally](pilot/README.md) · [Training](train/README.md)

[Download the V4 adapter](https://huggingface.co/Naineeshthummar/finance-assistant-v4)

![Filing Lab with ranked evidence](media/pilot.png)

## FY2024 filings

The pilot uses five FY2024 filings. Fiscal years follow each company’s Form 10-K. The reports have different period ends.

| Company | Ticker | Fiscal year | Year ended |
| --- | --- | --- | --- |
| [Apple](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) | AAPL | FY2024 | September 28, 2024 |
| [JPMorgan Chase](https://www.sec.gov/Archives/edgar/data/19617/000001961725000270/jpm-20241231.htm) | JPM | FY2024 | December 31, 2024 |
| [Walmart](https://www.sec.gov/Archives/edgar/data/104169/000010416924000056/wmt-20240131.htm) | WMT | FY2024 | January 31, 2024 |
| [Tesla](https://www.sec.gov/Archives/edgar/data/1318605/000162828025003063/tsla-20241231.htm) | TSLA | FY2024 | December 31, 2024 |
| [ExxonMobil](https://www.sec.gov/Archives/edgar/data/34088/000003408825000010/xom-20241231.htm) | XOM | FY2024 | December 31, 2024 |

## Deliverables

- Filing search with page citations and a retrieval inspector
- Base and fine-tuned model comparison on 50 frozen questions
- Benchmark results table with baselines and limitations.
- Reproducible training scripts, loss curves and published PEFT adapter
- Docker setup, tests, architecture diagram and demo video

## Retrieval on 25 new questions

**22/25 (88%)** had a labeled page in the top five. MRR@5 was 0.663. This is a question holdout on the same five FY2024 reports, with five questions per company. The [questions and labels](https://github.com/naineshthummar/finance-assistant/commit/7c7a38d76fdc5f0c7306eb2ab0417396efa85c8b) were frozen before the [single search run](https://github.com/naineshthummar/finance-assistant/actions/runs/49280408867). No retrieval settings changed. Twelve of the 25 questions accept more than one labeled page, which makes a hit somewhat easier.

The earlier **38/40 (95%)** is a development result. This tests new questions about familiar reports. It does not establish generalization to new companies. Each question moves the score by four percentage points.

[Inspect the ranked pages](https://github.com/naineshthummar/finance-assistant/blob/main/pilot/holdout-results.json) · [Check the scoring protocol](https://github.com/naineshthummar/finance-assistant/blob/main/pilot/protocol.md)

### Answer generation on the same 25 questions

Both models saw the same five reconstructed passages per question. All 125 page positions matched the saved retrieval rankings. The earlier run did not retain the exact within-page excerpts. All 25 questions are answerable, so every refusal is a miss.

| Model | Content only | App correct | Correct + labeled page | App refusals |
|---|---:|---:|---:|---:|
| Zero-shot Qwen | 11/25 | 1/25 | 1/25 | 24/25 |
| V4 | 15/25 | 10/25 | 7/25 | 10/25 |

**Post-hoc holdout analysis.** V4 returned a correct answer that passed the checker on **10/25 questions versus 1/25** for zero-shot Qwen (40% vs 4%, p = 0.004). Requiring a matching labeled page gave **7/25 versus 1/25** (28% vs 4%, p = 0.031). These results describe the complete application, including citation and grounding checks.

The paired wins and losses for V4 were 9–0 and 6–0, respectively. These two exploratory tests were added after reviewing the outputs. All p-values are two-sided exact McNemar tests without adjustment for multiple comparisons. The 25 questions share five reports.

[Public Kaggle output excerpt](https://github.com/naineshthummar/finance-assistant/blob/main/pilot/kaggle-holdout.log) · [Kaggle Version 2, final notebook cell (requires access)](https://www.kaggle.com/code/naineesh/finance-assistant-v4-filing-qa?scriptVersionId=382941547)

For content alone, V4 was uniquely correct on five questions and base Qwen alone on one. The content difference was not statistically significant (two-sided exact McNemar p = 0.219). This small exploratory comparison uses familiar companies. The 50-question development set includes refusals and different unit conventions, so its percentages are not directly comparable.

The frozen scorer missed some valid content. It stripped the base answer `[164,000]` as a citation. For Tesla’s change in selling, general and administrative costs, it required a single dollar amount. It rejected both the base answer containing $350 million and 7% and V4’s 7% answer. These scores are unchanged.

[Answer key and protocol](https://github.com/naineshthummar/finance-assistant/blob/main/pilot/answer-protocol.md) · [Raw predictions](https://github.com/naineshthummar/finance-assistant/blob/main/pilot/holdout-predictions.json) · [Frozen passages](https://github.com/naineshthummar/finance-assistant/blob/main/pilot/holdout-contexts.json.gz)

Run `python -S -m pilot.holdout_answers` for offline scoring. The answer key and code were [frozen before inference](https://github.com/naineshthummar/finance-assistant/commit/4487e715e005c62b533282609d5d14a6033db127). No model was retrained.

## Revised FY2024 development pilot

On the 50 development questions with retrieved evidence, V4 scored significantly higher on content than few-shot Qwen (58% vs 32%, paired p = 0.00235). The difference from zero-shot Qwen (58% vs 46%, p = 0.07031) was not statistically significant at the 5% level. Protocol compliance rose from 18% with zero-shot Qwen to 60% with V4.

Both comparisons use two-sided exact McNemar tests on content-only scores. V4 won 15 questions and lost two against few-shot, and won seven and lost one against zero-shot. These exploratory tests treat questions as independent despite sharing five issuers.

Few-shot answered 16 of 40 answerable questions correctly on content, versus 14 for zero-shot. It explicitly declined **none** of the ten unsupported questions, versus nine for zero-shot. That accounts for the lower overall score. The synthetic examples may not match natural filing excerpts, but the cause was not tested.

**Citation limitation.** V4 got 20/40 answerable questions right on content alone. Only 14/40 had a correct application answer and a matching labeled page. [Review all 11 grounding rejections](pilot/grounding-audit.md). Nine drafts were wrong or unsupported. One correct value was missing from its cited excerpt. One correct billions-to-millions conversion was rejected. Neither correct value cited a labeled page, so the frozen 14/40 does not change.

All six runs used the original V4 adapter or its unmodified base model in one T4 session with greedy FP16 decoding. No retraining was performed.

| Evidence | Generator | Content only | Invalid format | Failed grounding | Compliant | App accuracy | Correct + page / 40 |
|---|---|---:|---:|---:|---:|---:|---:|
| Supplied | Base zero-shot | 46% | 74% | 0% | 26% | 24% | 1 |
| Supplied | Base few-shot | 48% | 30% | 14% | 56% | 42% | 16 |
| Supplied | V4 | 74% | 12% | 12% | 76% | 64% | 17 |
| Retrieved | Base zero-shot | 46% | 82% | 0% | 18% | 20% | 0 |
| Retrieved | Base few-shot | 32% | 44% | 22% | 34% | 34% | 4 |
| Retrieved | V4 | 58% | 18% | 22% | 60% | 56% | 14 |

**Invalid format + failed grounding + compliant = 100%.** Failed grounding means the response passed the format check but the app rejected it, for example because a number or calculator operand was missing from the cited passages. That happened on 11 of 50 responses for both retrieved few-shot and V4. The other columns measure separate outcomes.

Each run covers 50 questions, including ten requests for undisclosed FY2024 breakdowns. Content scoring ignores citations and evaluates parseable calculator calls. The format check tests citations and task-specific tool syntax. Compliance also checks numeric grounding and accepts explicit refusals. The app can turn invalid answers into refusals. The last column requires the correct answer and a labeled page on the 40 answerable cases.

Supplied evidence includes a reference passage for answerable questions. Retrieved evidence uses the actual search results. The prompts are a development benchmark because prior errors informed retrieval changes. Page matching can miss valid alternatives and does not establish that an answer is supported.

| Search | Page hit@5 | MRR@5 | Passage with all annotated strings |
|---|---:|---:|---:|
| BM25 | 37/40 (92.5%) | 0.677 | 33/40 |
| Hybrid | 37/40 (92.5%) | 0.681 | 33/40 |
| Hybrid + statement hints + reranker | 38/40 (95%) | 0.892 | 35/40 |

Retrieval uses section hints and repeated table headers. The final stage reranks 40 candidates and returns five distinct pages. It reserves a position for a likely primary statement when available. The pipeline passed the 30/40 page target with 38/40 hits. The more demanding string check found every annotated anchor in one returned passage on a labeled page for 35/40 questions. This extra diagnostic cannot prove that the correct table column was extracted. The [original pilot](https://github.com/naineshthummar/finance-assistant/tree/bf2d65c4ba209db07be745fb309b7689b3560267) used easier negatives and a different search pipeline.

### Reproduce the scores offline

Run `python -m pilot.rescore` from a clean clone using Python 3.12. It checks the [50 frozen contexts](pilot/contexts.json.gz), rescores all 300 saved outputs and prints both paired tests. No model downloads are required.

[Raw outputs](pilot/predictions.json) · [Scoring rules](pilot/protocol.md) · [Training loss](train/loss.png) · [Adapter license](https://huggingface.co/Naineeshthummar/finance-assistant-v4/blob/main/LICENSE)

## Ask your own question

With Docker running, start the local service from the repository root.

```bash
V4_ADAPTER=Naineeshthummar/finance-assistant-v4 docker compose -f compose.pilot.yaml up --build
```

Open [localhost:7861](http://127.0.0.1:7861) after indexing. The first request downloads the base model separately. The public Space replays saved examples. [Reproduce the benchmark](pilot/README.md).

## Current dashboard

Explore annual revenue, net income and margins across US SEC filings. Compare companies by fiscal year and follow the filing links to verify the numbers.

**[Open the dashboard](https://huggingface.co/spaces/Naineeshthummar/finance-assistant)** · [Watch the demo](https://raw.githubusercontent.com/naineshthummar/finance-assistant/main/media/finance-assistant.mp4) · [Dashboard guide](docs/dashboard.md)

Search for TSLA, select **Net margin** and compare it with Apple. Check each period end before interpreting the difference. The dashboard uses a [snapshot](docs/data.md) of 3,857 issuers and 4,538 ticker records. It runs in the browser without Qwen.

[![Dashboard showing Tesla revenue and company comparisons](media/comparison.jpg)](docs/dashboard.md)

## License

The [project code](LICENSE) and [V4 adapter weights](https://huggingface.co/Naineeshthummar/finance-assistant-v4/blob/main/LICENSE) use Apache-2.0. Third-party filings, excerpts, datasets and dependencies retain their respective terms.
