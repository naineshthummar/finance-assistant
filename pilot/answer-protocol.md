# Question holdout extension

The 25 existing questions are all answerable. Their retrieval results were already public when the answer key was written. Twelve accept more than one labeled page, making a page hit somewhat easier. The original run retained ranks only. Reconstruct the five passages with the unchanged retrieval pipeline and require all 125 ordered page IDs to match before generation. Within-page chunk identity cannot be verified against the original run.

Compare zero-shot base Qwen and the existing V4 adapter with the same prompt and retrieved evidence. No examples, training, prompt tuning or answer labels enter generation. Use greedy FP16 decoding in batches of two, up to 65 generated tokens. This is a question holdout on familiar reports, not a new-company test.

Freeze the key and scoring code before inference. Monetary answers without units use the filing table convention of USD millions. Headcount uses people. Percentages use percentage points. Comparisons use the positive amount of the requested increase or decline. Numeric content accepts a single value within 0.01, with explicit scale words normalized for scoring only. Accept 60,900 or the rounded 61,000 for ExxonMobil. Bracketed citations are stripped and parseable tool calls evaluated, as in development. Text requires the specified phrases or alternatives. These mechanical checks can miss correct paraphrases or accept extraneous text.

Report raw content, application answer after the unchanged checker, application answer plus only labeled citations, and application refusals, each out of 25. An abstention is a miss. Report paired exact two-sided McNemar results for content as exploratory only. This set differs in composition and units from the development set.
