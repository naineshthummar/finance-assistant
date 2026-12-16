# Structured statement experiment

The parser reads annual income statements, balance sheets and cash-flow statements from ten FY2024 PDFs. The snapshot contains 2,167 cells. Each row has an issuer, statement, section, metric, unit, fiscal period and one-based PDF page. Extraction skips ambiguous lines and can miss OCR errors, multi-line items and footnotes.

The untuned Qwen2.5-1.5B-Instruct selector sees up to 18 candidate row labels and available years, without amounts or reference answers. It selects a row and year for a lookup or two cells for a ratio or difference. Python resolves those cells, checks compatible units, converts scales, uses Decimal arithmetic and attaches the source pages. Invalid plans and refusals fall back to the original V4 response in this comparison. Selecting a valid but irrelevant cell can still produce a wrong answer.

This is a follow-up on known questions. The controller and evidence source both changed, so the results do not isolate a training effect. The reference-page criteria and original V4 outputs are unchanged.

## Run locally

- Replay the archived decisions with `python -S -m pilot.table_eval replay`. For each set the output is sample count followed by baseline checked, baseline with page, hybrid checked, hybrid with page and executed plans.
- To generate new plans, install PyTorch and transformers 4.57.6 and run `python -m pilot.table_eval generate` in a separate checkout. This replaces the local plans file.
- To reconstruct the snapshot, populate corpus/ with the five original filings and newdocs/ with the five new issuer JSON documents, then run `python -m pilot.table_eval prepare`.
- For SQL analysis install duckdb and run `python -m rag.tables` once. The filing_cells table in filings.duckdb contains one record per annual amount.
- The local API accepts a POST to `/v4/statements` with a ticker and question. This endpoint returns the plan, candidate rows and computed answer. It abstains on invalid plans. The comparison's cached fallback is only for the benchmark.

[Original inference job](https://github.com/naineshthummar/finance-assistant/actions/runs/49543770982)

## First run

| Question set | V4 checked | With selector | V4 correct with page | With selector |
|---|---:|---:|---:|---:|
| Original holdout | 10/25 | 11/25 | 7/25 | 8/25 |
| Additional companies | 33/60 | 33/60 | 16/50 | 16/50 |

The small selector returned NONE 62 times and executed only 18 of 85 plans. The new-company result did not improve. See [all raw plans](plans.json).

## Exploratory 7B run

An untuned 4-bit Qwen2.5-7B-Instruct saw the candidate values and clearer lookup instructions. The same executor and V4 fallback evaluated its [85 decisions](large.json). The model size, prompt and amount visibility changed together. The improvement cannot be attributed to model size alone.

| Set | Checked | Correct with page | Executed plans |
|---|---:|---:|---:|
| Original holdout | 13/25 | 11/25 | 14/25 |
| Additional companies | 45/60 | 34/50 | 40/60 |

On the additional companies, checked lookups rose from 14 to 19 out of 20, ratios from 2 to 6 out of 10 and differences from 2 to 7 out of 10. Text stayed at 6/10. Correct refusals fell from 9/10 to 7/10, so this remains an experiment. The live endpoint uses the smaller model.

Replay with `python -S -m pilot.table_eval large`. Regenerate on a CUDA host with the training dependencies using `python -m pilot.table_large`. These follow-up results on previously examined companies need independent replication.

## Paired citation outcome

Run `python -S -m pilot.confirmation.report`. On the original 50 answerable cases the 7B table pipeline gained 21 correct cited answers and lost three relative to V4 (16/50 to 34/50, two-sided exact McNemar p = 0.000277). Without the page criterion it gained 17 and lost three (24/50 to 38/50, p = 0.00258). The ten unsupported cases are excluded from both tests. These exploratory p-values do not correct for repeated comparisons, reuse of questions or clustering within the five issuers. The comparison changes both the model and the evidence format.

[Separate frozen numeric follow-up](../confirmation/README.md)
