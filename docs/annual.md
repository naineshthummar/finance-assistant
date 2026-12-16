[Finance Assistant](../README.md)

# Annual calculator and v3 training

## Calculator

Run the server or Docker app and scroll to **SEC calculator**. Enter AAPL, 2025 and Net margin to see 26.92% with a filing link. The static Space has its own dashboard. This calculator uses the repository's companies.json snapshot and needs no GPU. The year refers to the period end.

POST to `/annual` with `{"ticker":"AAPL","year":2025,"metric":"growth"}`. Supported metrics are `compare`, `revenue`, `net income`, `margin`, `growth` and `summary`. Python retrieves one or two annual records, calculates with decimal arithmetic and attaches SEC links. It rejects missing or ambiguous years.

Choose **Compare net margins** and enter two different tickers, or send this request to the local server.

```bash
curl -X POST http://127.0.0.1:7860/annual \
  -H 'Content-Type: application/json' \
  -d '{"ticker":"AAPL","peer":"MSFT","year":2025,"metric":"compare"}'
```

Apple reported a 26.92% net margin for the year ending September 30, 2025. Microsoft reported 36.15% for the year ending June 30, 2025. Each result links to its SEC filing. The API requires both periods to end in the selected calendar year and rejects nonpositive revenue.

For an optional local Qwen cross-check, install the AI dependencies and set ANNUAL_ADAPTER to the extracted v3 adapter directory before starting uvicorn. This loads Qwen2.5-1.5B-Instruct on demand and supplies only the retrieved table and question. The API reports matched, overridden, unavailable or disabled. The calculator always supplies the displayed number. The PDF selector still uses its separate v2 adapter.

### Optional Docker setup for the original v3 adapter

Download [finance-v3.zip](https://huggingface.co/Naineeshthummar/finance-assistant-adapters/resolve/455b021c7b2fbfe541df8d71c60f182ab7a7d782/finance-v3.zip) from Hugging Face and leave it zipped. On macOS with Docker running, use the following commands from the repository root.

    export FINANCE_V3_ZIP="$HOME/Downloads/finance-v3.zip"
    docker compose -f compose.yaml -f compose.v3.yaml up --build

The override mounts the ZIP read-only and verifies its SHA-256 before extracting the adapter. The first calculator request downloads the Qwen 1.5B base model if uncached. The standard Docker command works without this optional ZIP. The static demo does not load either adapter.

## Model results and development replay

The initial Colab run on generated table questions produced these strict text matches, including citation and formatting requirements.

| Run | Exact matches |
| --- | --- |
| Base model, test | 0/500 |
| Fine-tuned v3, validation | 281/500 |
| Fine-tuned v3, test | 282/500 (56.4%) |

**The combined replay matched 478 of 500 answers exactly (95.6%).** The calculator handled 300 supplied-table questions on each split and matched all 300 on both validation and test. The replay retained the original Qwen predictions for the other 200 test questions.

The comparison rules were developed after reviewing test errors. This is a regression benchmark on known templates. It does not estimate accuracy on unseen question styles, live retrieval or PDF reasoning.

| Test task | Qwen alone | Calculator + saved Qwen |
| --- | ---: | ---: |
| Lookup | 98/100 | 100/100 |
| Ratio | 5/75 | 75/75 |
| Summary | 0/75 | 75/75 |
| Company comparison | 1/50 | 50/50 |
| Loss and decline flags | 35/50 | 35/50 |
| Higher-period selection | 43/50 | 43/50 |
| Evidence selection | 50/50 | 50/50 |
| Unsupported question | 50/50 | 50/50 |
| **Strict total** | **282/500 (56.4%)** | **478/500 (95.6%)** |

The earlier calculator scored 429/500 (85.8%). Computing both margins from the supplied net income and revenue corrected 49 more answers. The remaining 22 misses involve loss or decline flags (15) and higher-period selection (7). Allowing 0.01 percentage point of tolerance did not change the final score.

Run from the repository root with Python 3.12.

    python archive/v3/dataset.py
    python -m benchmarks.annual test.jsonl
    python -m benchmarks.annual v3-final.json

The last command requires the Colab evaluation file. It reuses original model predictions on unrouted questions and reports strict and tolerance-based matches separately. Tolerance allows 0.01 percentage point per percentage with unchanged sign, wording, citations and monetary amounts. This replay does not test the new optional prompt.

## Training

[Open the v3 notebook in Colab](https://colab.research.google.com/github/naineshthummar/finance-assistant/blob/main/archive/v3/experiment.ipynb) with a GPU runtime and run the cells in order. Download `finance-v3.zip` before closing the runtime. This experimental adapter is separate from the existing 0.5B setup and the public dashboard.

The [dataset builder](../archive/v3/dataset.py) generates 10,000 training examples and 500 each for validation and testing. Issuers are separate across splits. Tasks include lookups, ratios, short summaries, loss and revenue-decline flags, comparisons, tables, evidence selection and declining unsupported questions. These are template-generated exercises based on SEC figures. They do not measure performance on arbitrary PDF narratives.

QLoRA freezes the quantized base model and trains 1,089,536 adapter parameters (about 0.071%). This saves GPU memory. Evaluate the adapter against the base model before using it as a replacement.
