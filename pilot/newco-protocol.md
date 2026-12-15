# New issuer evaluation

Freeze the 60 questions, reference answers, page labels, PDF digests and evaluation code in the commit that launches the first index build. No changes to the V4 retriever, prompt, checker or adapter. The test measures transfer to companies outside V4 training and validation. Pretraining exposure is unknown.

Each company contributes four lookups, two ratios, two signed differences, two text questions and two requests for undisclosed breakdowns. PDF page numbers start at one. Use the specified primary statement or narrative page for each answer. Other supporting pages may exist. Prologis Inc. and the operating partnership have distinct statements. The labels have no independent second review.

Report reference page hit@5 and checked answers with matching pages on 50 answerable questions. Report raw content and checked accuracy on all 60, including the ten unsupported questions. Report checked accuracy on the 50 answerable cases separately because the checker converts invalid outputs to refusals. The retrieval target is 75%. Future changes evaluated on these same labels are follow-up analyses.

## Reproduction

Run `python -S -m pilot.newco replay` from the repository root to score the archived evidence and raw answers offline. Columns are issuer, answerable count, retrieval hits, raw correct, checked correct, checked correct with page and checked correct on answerable cases.

For a separate replication use the manual [workflow](../.github/workflows/newco.yml) in a clean checkout. It parks the published results outside the output directory, downloads the [five investor PDFs](../rag/newco.json), checks their SHA-256 digests and extracts text with PyMuPDF 1.25.5. Network access, host restrictions and changes in upstream models may affect replication. The original source extraction ran separately before labeling.

[Original freeze](https://github.com/naineshthummar/finance-assistant/commit/780e8839f9ea7d92fa7264e22451d79297a109c0) · [Questions and labels](newco.psv) · [PDF hashes](newco-sources.json)

## V4 results

| FY2024 issuer | Page hit@5 /10 | Raw /12 | Checked /12 | Correct with page /10 |
|---|---:|---:|---:|---:|
| Delta Air Lines |10|7|6|4|
| Netflix |10|11|7|3|
| Pfizer |10|9|9|5|
| Progressive |6|7|5|1|
| Prologis |8|9|6|3|
| Total |44/50|43/60|33/60|16/50|

Checked accuracy was 24/50 on answerable cases. Nine of ten unsupported requests resulted in refusals. [Original run](https://github.com/naineshthummar/finance-assistant/actions/runs/49410297686).
