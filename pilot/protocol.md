# FY2024 pilot scoring protocol

Freeze the exact questions and evidence pages before training. Use one-based physical PDF pages, including covers. An author reviewed extraction samples and labeled these cases. No second reviewer has adjudicated them. No test issuers are used for adapter training or validation.

Score page hit@5 and reciprocal rank of the first listed page on the 40 answerable cases. A different page may support the same claim. Compare BM25, BM25 plus BGE, and fusion plus cross-encoder. Filter only on user-selected issuer and fiscal year.

For supplied evidence, give the same answer-bearing passage and distractors to the base zero-shot, base few-shot and LoRA model. For the ten unsupported prompts use distractors only. For end-to-end runs use the same top five results for both models. Strip citations, require the exact requested value within 0.01 in requested units or every labeled text phrase, and exact INSUFFICIENT for unsupported questions. Report correct page plus correct answer separately. An exact abstention on a supported case is a miss. Human review of entailment is separate from matching a page. Report limitations and raw counts. Do not select settings on these questions.
