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
