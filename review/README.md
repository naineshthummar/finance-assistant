# Independent review

**Pending.** No second set of human labels has been collected. The [blank sheet](questions.csv) contains six questions per issuer. Each links to the FY2024 PDF. Give the reviewer just the CSV and the following instructions.

## Instructions for the reviewer

Work independently using only the linked filings. Do not consult the answer key, the demo or model outputs. Leave the first four columns unchanged.

- Enter `yes` in **answerable** if the filing provides the requested figure or text, or the inputs for the exact calculation. Enter a short answer in the requested units and one or more comma-separated, one-based **PDF page numbers** in **pages**. Include both operands for calculations in the answer field.
- If the requested breakdown, entity or period is missing, enter `no`, `INSUFFICIENT` and `0` in the last three columns.
- Return a UTF-8 CSV with all 30 rows. Quote fields containing commas. If a PDF fails to open, request the same report before completing that row.

## Scoring

Run `python -m review.score completed.csv` from the repository root. Keep the completed sheet outside the repository until the reviewer agrees to publication. The scorer checks IDs, source URLs, questions and completeness. It compares binary answerability against the frozen labels and counts overlapping pages among mutually answerable cases. It does not assess free-text equivalence. Inspect disagreements manually before changing any labels.

The sample uses seed 407 and the hash-checked new-company split. Each issuer contributes two lookups, a calculation, a comparison, a text question and an unsupported request. Report raw counts and percentage agreement. Always predicting answerable would match 25 of the 30 original labels. This is a label audit, not a new held-out evaluation.
