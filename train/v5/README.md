# V5 numeric evidence experiment

This is a single-seed follow-up. V4 stays available separately. The training task is numeric filing QA with distractors, tool calls, page citations and missing evidence. The model learns from reconstructed rows, whereas evaluation uses the original retrieved excerpts. The experiment does not cover every kind of narrative question.

## Data

The source snapshot uses FY2024 statements from NVIDIA, Coca-Cola, Caterpillar, Amazon, Johnson & Johnson, Disney and Meta. Procter & Gamble is reserved for validation. The original and additional evaluation companies are excluded. This split does not establish what Qwen saw during pretraining.

Two T4 workers used Qwen2.5-7B-Instruct in NF4 to paraphrase programmatically generated questions. Automated checks require the metric, years and relevant units or operation cues. Invalid rewrites revert to the source question. Financial amounts, tool calls and citations come from parsed cells. Filtering removed 66 examples with questionable units or incomplete metric names. The final set has 2,180 training examples (2,048 accepted paraphrases) and 250 validation examples (229 accepted paraphrases). A sample of 200 is exported for human review. No independent review is claimed.

## Reproduce

Use a fresh CUDA environment with PyTorch, two T4s and the packages in train/requirements.txt. Run from the repository root. The compressed training cells are included. To rebuild them separately, put the original training issuer documents in training_docs and run `python -m train.v5.rows`.

~~~sh
CUDA_VISIBLE_DEVICES=0 python -m train.v5.teacher 0 2 &
first=$!
CUDA_VISIBLE_DEVICES=1 python -m train.v5.teacher 1 2 &
second=$!
wait "$first" && wait "$second" || exit 1
python -m train.v5.teacher merge 2
python -m train.fit --config train/v5/config.json
python -m train.v5.evaluate
~~~

For one GPU replace both teacher launches and waits with `python -m train.v5.teacher 0 1` and use `merge 1`. Greedy predictions can differ with batching and hardware. Remove stale rewrite files before changing the worker count. Generated questions require review for paraphrase drift and accounting meaning.

QLoRA uses rank 16, alpha 32, dropout 0.05, query and value projections, seed 407 and one pass. The script writes the adapter, loss CSV and plot to v5-adapter and packages them in finance-v5.zip. The evaluation script scores the saved contexts without rebuilding retrieval. No rank, dataset-size or seed sweep is included.

## Observed results

| Set | Model | Raw | Checked | Correct with reference page |
|---|---|---:|---:|---:|
| Additional companies | V4 |43/60|33/60|16/50|
| Additional companies | V5 |39/60|32/60|15/50|
| Original holdout | V4 |15/25|10/25|7/25|
| Original holdout | V5 |14/25|11/25|9/25|

V5 improved page matches on the original holdout but lost one on the additional companies. V4 remains the default adapter. The original holdout is a follow-up comparison, and the 60-case test was already inspected during development. V5 ran in FP16 on a T4, while the 60-case V4 run used CPU FP32. These results do not isolate the effect of training.

[Raw answers](predictions.json) · [Loss CSV](loss.csv) · [Kaggle version 3, owner access](https://www.kaggle.com/code/naineesh/finance-assistant-v4-filing-qa?scriptVersionId=383252547)

Run `python -S -m train.v5.report` for offline replay. To regenerate the plot use `python -m train.v5.report --plot` with matplotlib installed.

![Training and validation loss over 273 steps](loss.png)

The initial batch of eight exceeded GPU memory before the first update. The completed run used two examples per microbatch, gradient checkpointing and token-weighted accumulation for an effective batch of eight. At step 273 validation loss was 0.00996. Low loss on synthetic row examples did not translate to a consistent gain with retrieved evidence.

Adapter SHA-256 is `d9e42dfd928e72e85590c4cfde12b192ee999d14a0682d82813d809423eda044`. The ZIP SHA-256 is `8f471b41c768d83b89d5db4d871cc8cae425db96b9f349e2f46c52dec0d835f8`.

Verify the original Kaggle ZIP locally with `python -S -m train.v5.publish finance-v5.zip`. Verification is offline. The optional `--publish` flag requires huggingface_hub and authenticated owner access. It creates a new public repository only if the V5 name is unused. It never writes to the V4 repository.
