# Frozen evidence comparison

Each run uses the same ranked excerpts from five FY2024 filings. The 25 holdout questions are new relative to development, but the companies are shared. The comparisons are exploratory. Each p-value compares the row against V4 on the same questions using a two-sided exact McNemar test without adjustment for multiple comparisons.

- **Content** scores raw answers before grounding.
- **Checked** scores the application response after validation, including correct refusals on development.
- **Checked + page** requires a correct checked answer with accepted citations. This excludes the ten unsupported development questions. Twelve holdout questions allow multiple reference pages.

Base and V4 replay the original 1.5B predictions. Constrained uses the same untuned 1.5B model in FP16 with a regex allowing a short answer or calculator call and one retrieved citation, or INSUFFICIENT. The grammar cannot select the correct operation or guarantee grounding. The untuned 7B model uses NF4. Both additions use greedy decoding, batch size one and the original 65-token cap. Quantization and batch size are potential confounders.

Run from the repository root with Python 3.11 or later. Replay requires only the standard library.

~~~sh
python -S -m pilot.baselines report
~~~

To regenerate separately on a CUDA host with PyTorch installed, run each model in a separate process.

~~~sh
pip install transformers==4.57.6 lm-format-enforcer==0.11.3 accelerate bitsandbytes==0.49.2
python -m pilot.baselines constrained --root results/comparison
python -m pilot.baselines 7b --root results/comparison
python -S -m pilot.baselines report --root results/comparison
~~~

The constrained run completed the grammar on 70/75 questions. One citation and four calculator calls were incomplete at the generation cap. All five outputs remain in the evaluation. A syntactically complete answer can still select the wrong row, unit or page.

[Results and paired tests](table.md)

The constrained base led on checked holdout answers and matching pages, while V4 led on raw content. Neither model established a reliable advantage over the other. The grammar provides a useful training-free baseline. Inference cost was not compared.

Kaggle T4 revisions for the new runs were Qwen2.5-1.5B-Instruct at 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 and Qwen2.5-7B-Instruct at a09a35458c702b33eeacc393d103063234e8bc28.
