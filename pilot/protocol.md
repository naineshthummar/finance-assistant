# Revised FY2024 development pilot

The [original pilot](original/protocol.md) remains available at [the original commit](https://github.com/naineshthummar/finance-assistant/tree/bf2d65c4ba209db07be745fb309b7689b3560267). Its reranker MRR@5 was 0.3725, displayed as 0.373 with decimal half-up rounding. Earlier browser rounding displayed 0.372.

The [revision](https://github.com/naineshthummar/finance-assistant/commit/942a8a959af1663a07f945f15a318d4b4ce545c1) retains 40 reviewed questions and replaces ten implausible negatives with FY2024 requests for undisclosed product, regional or customer-group breakdowns. Negative labels refer only to these filing editions. Extraction, especially OCR, can miss disclosures. No independent reviewer adjudicated these labels. Prior inspection informed the retrieval rules. This is a development set, not a fresh generalization test.

## Retrieval

Report a hit if any of the first five distinct PDF pages matches a listed page. MRR@5 averages the first reciprocal rank, with zero for misses. Exclude the ten unsupported prompts. Use issuer and fiscal year filters and generic section hints. BM25 and dense search each return up to 60 passages. Reciprocal rank fusion combines them. For the final pipeline, include up to eight likely primary statement passages in a pool of 40. Cross-encode the pool, reserve the first position for the best likely statement when one is available, then diversify by page. This evaluates the combination, not the cross-encoder in isolation.

## Generation

Use unchanged V4 and Qwen2.5-1.5B-Instruct, greedy decoding, 65 new tokens, identical evidence per condition. The base few-shot variants receive the same four training demonstrations. Supplied contexts include a reference passage and a distractor where available, or two retrieved distractors on negatives. Retrieved contexts use the top five. None of the evaluation companies participate in training.

* Content-only accuracy (50) strips bracketed citations, evaluates parseable SUB and RATIO calls independently of grounding, and requires one number within 0.01 in requested units or every labeled text phrase. Unsupported cases require the raw explicit INSUFFICIENT response. This mechanical score can penalize free-form wording.
* Invalid format (50) counts missing or out-of-context trailing citations and malformed or wrong task-specific calls. Exact INSUFFICIENT is valid syntax even when incorrect.
* Protocol compliance (50) requires valid format plus application acceptance, including numeric or operand presence in cited excerpts. An explicit abstention counts as compliant. This is not a measure of truth or entailment.
* Application accuracy (50) scores the checked answer, including automatic refusals. Citation matches (40) require a correct answer and only labeled pages. Abstention precision and recall use final application refusals. Review individual raw outputs before drawing conclusions.

No additional training was performed. Any future training should use natural filing questions from separate companies and a fresh evaluation set.

## Additional diagnostic

After the initial retrieval totals appeared, a separate diagnostic was added to check how often one of the returned passages on a labeled page contains every annotated evidence string. It uses case-insensitive substring matching and normalized spaces. These strings are partial anchors for some text questions. A match does not establish sufficiency or correct column alignment. The diagnostic has no effect on ranking or scoring.

## Paired tests and format accounting

Each raw response belongs to exactly one category. Invalid responses fail valid_format. A well-formed response that fails checked is a grounding failure unless it explicitly refused. All remaining responses are compliant. Content accuracy is independent of these three categories.

Compare V4 to each retrieved base prompt using an exact two-sided McNemar test, doubling the smaller binomial tail on the discordant outcomes and capping at one. These two exploratory comparisons were added after seeing the results. Report unadjusted p-values and discordant counts. Five issuer clusters limit inference.

## Separate question holdout

The 25 new retrieval questions were written from the report text with five per company. The [freeze commit](https://github.com/naineshthummar/finance-assistant/commit/7c7a38d76fdc5f0c7306eb2ab0417396efa85c8b) locked question text, eligible physical PDF pages, evidence anchors and grading before the search ran. The retrieval code and five filings are unchanged from the revised development pilot. Only question text, ticker and year enter retrieval. Each question earns one hit if any listed page appears in the first five distinct results. Score all 25 once, with no exclusions or tuning. Alternate pages may also contain an answer. This checks question generalization on familiar reports, not issuer generalization or answer accuracy.
