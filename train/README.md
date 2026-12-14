# Cited answer pilot

Run from the root with a CUDA PyTorch installation. Install train/requirements.txt and use a clean checkout.

    python -m rag.ingest --train
    python -m train.data
    python -m train.fit

The build checks source PDF hashes. Training uses NVDA, KO, CAT, AMZN, JNJ, DIS and META. Procter & Gamble (PG) is held out for validation. No evaluation issuer participates. The generator samples page lines, builds lookup, difference, percentage and sentence completion tasks, adds same-company distractors and omits the relevant row for 20% of cases. This weak supervision does not establish that the generated questions are natural or that every extracted table cell is correct. Contexts are sampled during training, not retrieved by the evaluation index.

The CLI writes a PEFT adapter, answer-token training and validation loss CSV and PNG in v4-adapter, and a finance-v4.zip checkpoint. Check that the last CSV row covers 2,500 examples before publishing. Use the same frozen question file for all methods. No change to model settings based on test errors is permitted for this run.
