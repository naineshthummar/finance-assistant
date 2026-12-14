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
pip install transformers==4.57.6 lm-format-enforcer==0.11.3 accelerate bitsandbytes
python -m pilot.baselines constrained --root results/comparison
python -m pilot.baselines 7b --root results/comparison
python -S -m pilot.baselines report --root results/comparison
~~~
