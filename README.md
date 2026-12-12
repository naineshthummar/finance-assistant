---
title: Finance Assistant
sdk: docker
app_port: 7860
---

# Finance Assistant

Search annual filings, compare company performance, and trace each figure to its source.

**[Open the live dashboard](https://huggingface.co/spaces/Naineeshthummar/finance-assistant)** · **[Watch the 36-second demo](https://raw.githubusercontent.com/naineshthummar/finance-assistant/main/media/finance-assistant.mp4)** · [Download MP4](https://github.com/naineshthummar/finance-assistant/raw/refs/heads/main/media/finance-assistant.mp4)

## Company directory

**3,857 distinct SEC issuers · 4,538 ticker records · Up to five annual periods per issuer**

[Download the searchable Excel directory](https://raw.githubusercontent.com/naineshthummar/finance-assistant/main/data/Finance-Assistant-Companies.xlsx) · [Browse the source data](https://github.com/naineshthummar/finance-assistant/blob/e9d731b474b8e6fe2d9d0f453e5d70b52aea2eb1/companies.json)

Filter by company name or ticker to find the SEC identifier (CIK), first and last period ends, and number of annual periods available. The directory groups tickers by CIK. For example, Alphabet’s GOOG and GOOGL share one issuer. The workbook reflects the linked snapshot and does not refresh automatically.

## Interactive KPIs

A stock ticker is a short code that identifies a security on an exchange. For example, enter `AAPL` for Apple or `MSFT` for Microsoft.

In the [interactive dashboard source](static/index.html), choose a KPI to chart revenue, net income, net margin or year-over-year revenue growth. Select a bar or use the year selector to inspect a fiscal year. Turn on **Match the selected year across companies** to flag missing records. Check the filing dates because fiscal years can end in different months.

Try Apple’s net margin. Select 2024 and then 2025. Net income divided by revenue rose from 24.0% to 26.9%, a gain of about 2.9 percentage points. Growth requires two consecutive years of revenue.

## Dashboard walkthrough

Find `TSLA`, compare Apple and Tesla’s 2025 net margins, then ask **“And 2024?”** to keep both companies and change the year. Follow the SEC links to check each company’s fiscal period.

[![Finance Assistant showing Tesla revenue history, the comparison table and cited Apple and Tesla net margins](media/comparison.jpg)](https://raw.githubusercontent.com/naineshthummar/finance-assistant/main/media/finance-assistant.mp4)

<details>
<summary>View the starting dashboard and Tesla lookup</summary>

| Apple overview | Tesla lookup |
| --- | --- |
| [![Apple revenue and margin dashboard](media/overview.jpg)](media/overview.jpg) | [![Tesla revenue trend and filing link](media/tesla.jpg)](media/tesla.jpg) |

</details>

The walkthrough shows the public dashboard. The optional Qwen evidence selector runs separately in the local or Colab setup.

## System architecture

[![SEC financial statements feed the dashboard through DuckDB and SQL. PDF passages are ranked with BM25 and MiniLM, combined by reciprocal rank fusion, then passed to a QLoRA-tuned Qwen evidence selector.](media/finance-assistant-architecture.webp)](media/finance-assistant-architecture.webp)

The public dashboard uses financial data and keyword search. The Docker and Colab versions add semantic retrieval and Qwen. Qwen can select a supporting passage or abstain. The application attaches the source citation.

## Run the AI version with Docker Compose

[![Docker verification](https://github.com/naineshthummar/finance-assistant/actions/workflows/docker.yml/badge.svg)](https://github.com/naineshthummar/finance-assistant/actions/workflows/docker.yml)

Use Git and Docker with the Compose v2 plugin. The CPU service binds to localhost only. No GPU or API key is required. From a fresh checkout run

```bash
git clone https://github.com/naineshthummar/finance-assistant.git
cd finance-assistant
docker compose up --build
```

Open [Finance Assistant on localhost](http://127.0.0.1:7860). The Docker UI is the lightweight PDF and evidence-selection interface. The hosted dashboard is separate. Compose downloads the adapter at startup and verifies its SHA-256 before extraction. It downloads MiniLM and Qwen from Hugging Face on the first matching query, including the example query sent when you open the app. The first request can take several minutes. Server health checks confirm HTTP readiness only.

Use a public text-based PDF. Ask for a figure on a specific page and check the returned quote. **Qwen selection** means the model chose a retrieved passage or abstained. It does not generate a financial opinion.

To stop, press Ctrl+C or run `docker compose down` from the repository directory. The named volume retains model downloads. To see startup errors, run `docker compose logs assistant`. If the adapter download fails, use the manual setup below. For memory errors, increase the memory assigned to Docker or build without AI.

[Verified Linux CPU run](https://github.com/naineshthummar/finance-assistant/actions/runs/49027577832) · Qwen selected page 2 and the correct USD 79 million revenue figure before and after container recreation. This controlled fixture checks integration, not general model accuracy.

The [Docker verification workflow](.github/workflows/docker.yml) builds the search-only and AI images on a fresh Linux runner. It checks a two-page PDF over HTTP, then recreates the AI container with the same model cache and repeats the test. Run it from GitHub Actions or reproduce its checks using [smoke.py](smoke.py) and ReportLab.

## Manual installation and model sizes

[Download finance-evidence-v2.zip from Google Drive](https://drive.google.com/file/d/1cLcAWVJfoF86sw5IyO0rpwtNS8gh6bHr/view?usp=sharing) · **2.01 MB** (2,011,842 bytes). Click **Download** in the Drive preview. No retraining or access to the author's account is required.

The ZIP contains the trained LoRA adapter, its configuration and a model card. It depends on the original Qwen model. The local server fetches the following weights on the first relevant search and caches them for later use.

| Component | Approximate weights | Purpose |
| --- | ---: | --- |
| [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/main) | 988 MB | Base language model |
| [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/main) | 90.9 MB | Semantic retrieval |
| Finance Assistant v2 | 2.01 MB ZIP | Evidence selection |

Budget about **1.08 GB** for weights plus additional space for tokenizers, dependencies and the Docker image. The CPU setup requires Docker, Git, unzip and an internet connection for the initial downloads.

### Manual adapter setup (macOS or Linux)

Save the ZIP in your Downloads folder, then run these commands from a terminal. If you already cloned the repository, start inside the project directory and skip the first two lines.

```bash
git clone https://github.com/naineshthummar/finance-assistant.git
cd finance-assistant
mkdir -p "$HOME/finance-assistant-models/v2"
unzip "$HOME/Downloads/finance-evidence-v2.zip" -d "$HOME/finance-assistant-models/v2"
docker build --build-arg WITH_AI=1 -t finance-ai .
docker run --rm -p 127.0.0.1:7860:7860 \
  -v "$HOME/finance-assistant-models/v2:/models/v2:ro" \
  -v finance-model-cache:/home/analyst \
  -e HF_HOME=/home/analyst/.cache/huggingface \
  -e SEMANTIC=1 -e ADAPTER=/models/v2 finance-ai
```

Open [the local app](http://127.0.0.1:7860). The first search may take a few minutes. To verify the model path, run this in another terminal.

```bash
curl -s http://127.0.0.1:7860/ask -H 'Content-Type: application/json' \
  -d '{"q":"What was revenue in 2025?","pages":["Revenue in 2025 was $79 million.","Net income in 2025 was $11 million."]}'
```

Look for **Qwen selection** in the response. The model selects a retrieved excerpt or abstains. Verify numbers in the source. If model loading fails, check that the mounted directory contains both `adapter_config.json` and `adapter_model.safetensors` directly and that Hugging Face is reachable. The public website uses independent browser-based search.

## Search and compare

Use **Find company** with a ticker such as TSLA or NVDA, or search a name. Add both before asking “Compare TSLA and NVDA revenue in 2025”. The comparison table uses the last available period for each issuer. Check the end dates before comparing. The bundled Apple and Microsoft examples cover FY 2023–2025. The searchable index loads on demand.

The [refresh workflow](.github/workflows/filings.yml) runs on demand or when its inputs change. [refresh.py](refresh.py) joins [CIK mappings](https://github.com/jadchaar/sec-cik-mapper) to a [public SEC statement snapshot](https://huggingface.co/datasets/erlenbusch/sec-edgar). It selects up to five annual periods from 2021–2026 where a 10-K or amendment contains both an unambiguous supported revenue tag and net income in USD. Period labels use the dataset's year-end dates, which can be normalized to month-end. Check original filings for exact dates and accounting definitions. Coverage varies and prices are not included.

For other companies, upload a text PDF and check the suggested amounts and page references. The parser looks for simple labeled amounts and can confuse years, units, columns or subtotals. Verify signs and convert both amounts to USD millions before selecting **Update dashboard**. Repeat with the same name for additional years. Entries are session-only. PDF search stays on the uploaded file until a company is selected again.

## Where the AI fits

| Layer | Implementation | Availability |
| --- | --- | --- |
| Company analytics | [Static dashboard](static/index.html) with deterministic calculations and filing links | Live |
| Document retrieval | PDF.js, overlapping chunks, BM25 and page citations | Live |
| Hybrid retrieval | [FastAPI](app.py), MiniLM embeddings, BM25 and reciprocal rank fusion | Optional server |
| Fine-tuning | [QLoRA notebook](train.ipynb) using Qwen2.5-0.5B-Instruct | Separate GPU experiment |
| Evidence selection | Qwen chooses a passage number or abstains | Requires a validated adapter and inference server |

The public site runs without an LLM. The experiment trains evidence selection only. Generating free-form answers with citation verification remains future work.

## SEC calculator and Qwen evaluation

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

If you have the original training archive, keep it outside the repository. On macOS with Docker running, use the following commands from the repository root.

    export FINANCE_V3_ZIP="$HOME/Downloads/finance-v3.zip"
    docker compose -f compose.yaml -f compose.v3.yaml up --build

The override mounts the ZIP read-only and verifies its SHA-256 before extracting the adapter. The first calculator request downloads the Qwen 1.5B base model if uncached. The standard Docker command works without this private ZIP. The static demo does not load either adapter.

### Evaluation scope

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

    python v3/dataset.py
    python score_financial.py test.jsonl
    python score_financial.py v3-final.json

The last command requires the Colab evaluation file. It reuses original model predictions on unrouted questions and reports strict and tolerance-based matches separately. Tolerance allows 0.01 percentage point per percentage with unchanged sign, wording, citations and monetary amounts. This replay does not test the new optional prompt.

## Experimental Qwen 1.5B training

[Open the v3 notebook in Colab](https://colab.research.google.com/github/naineshthummar/finance-assistant/blob/main/v3/experiment.ipynb) with a GPU runtime and run the cells in order. Download `finance-v3.zip` before closing the runtime. This experimental adapter is separate from the existing 0.5B setup and the public dashboard.

The [dataset builder](v3/dataset.py) generates 10,000 training examples and 500 each for validation and testing. Issuers are separate across splits. Tasks include lookups, ratios, short summaries, loss and revenue-decline flags, comparisons, tables, evidence selection and declining unsupported questions. These are template-generated exercises based on SEC figures. They do not measure performance on arbitrary PDF narratives.

QLoRA freezes the quantized base model and trains 1,089,536 adapter parameters (about 0.071%). This saves GPU memory. Evaluate the adapter against the base model before using it as a replacement.

## Cloud model and evaluation

The [reproducible Colab experiment](https://colab.research.google.com/github/naineshthummar/finance-assistant/blob/main/experiment.ipynb) trains a Qwen2.5-0.5B-Instruct evidence selector with 4-bit QLoRA. Run it in order on a GPU. It writes local outputs in the runtime and does not require the project owner's Drive. The [public dashboard](https://huggingface.co/spaces/Naineeshthummar/finance-assistant) runs separately and never sends its PDFs to this model.

| Test | Base | Adapter v1 | Adapter v2 |
| --- | ---: | ---: | ---: |
| Synthetic, 50 questions | 11 | 50 | — |
| Structured annual figures, 100 questions | 23 | 39 | 100 |
| Wrong selections on the 20 missing-answer cases in that set | 1 | 7 | 0 |
| Hybrid retrieval and selection on 100 further issuers | — | — | 100 |

Counts come from one Colab run. Version 1 trained on 320 synthetic examples. Version 2 continued on 480 additional issuers after the first evaluation. That evaluation is a development set. The final test uses 100 separate issuers and includes 20 cases requiring abstention. Each candidate is a templated record from the [pinned SEC snapshot](https://github.com/naineshthummar/finance-assistant/commit/1120818d814db01ff4d48604d16105f6556ecd25). Training and testing share wording and layout. The results do not measure accuracy on arbitrary PDFs, scans, narrative responses or investment questions. A separate controlled two-page PDF check correctly selected page two after loading the saved adapter from Drive.

## Public dashboard guide

Ask about a metric, then try “And 2024?” to carry forward the previous question. Select up to three public PDFs at once for per-document passages with page numbers. “Report highlights” and “Risk factors” return extracts, not generated analysis. Use Export CSV for all loaded years and Print / PDF for a printable view. Clear chat removes the conversation. Company data switches out of PDF mode.

## Try it

Open index.html for the offline dashboard. For PDF search, build the Dockerfile and expose port 7860, or run these commands on a Python 3.12 server.

    pip install -r requirements.txt
    uvicorn app:app --port 7860
    pip install reportlab httpx
    python -m unittest

Try “What was revenue in 2025?” and compare the first excerpt with the prior year. PDF page numbers count from the first page, including covers. Text extraction can lose column headings and table structure. Scans require external OCR. Limit uploads to 8 MB, 200 pages and 600,000 extracted characters. Only the optional FastAPI build sends pages to its own server. The public static version processes them in the browser. The app does not intentionally persist reports. Use trusted public documents only. Restrict access and isolate PDF parsing before accepting untrusted traffic.

## Evidence selection

FastAPI extracts text with pypdf. Search normalizes selected synonyms, ranks overlapping passages by term rarity, frequency and length, and returns up to four verbatim excerpts. A keyword match can be irrelevant. Always check the source. There is no investment recommendation or automatic validation of financial claims.

The optional Qwen experiment generates an excerpt index or abstains. The server returns only the selected source text. Import train.ipynb into a fresh Kaggle GPU notebook with internet enabled. It trains a 4-bit LoRA adapter on 320 synthetic examples and writes adapter/ and metrics.json. Compare exact selection counts and false selections on 50 held-out synthetic examples with a different year. These examples share templates and do not measure real filing performance. The original notebook is separate from the evaluated experiment above. No trained weights ship in this repository.

For optional cloud inference use the CPU image with the versions in [requirements-ai.txt](requirements-ai.txt) and set ADAPTER to a trusted adapter directory or model repository. The default CPU container uses search only. Test adapter accuracy and latency before enabling it publicly.

## Deployment

Use the Dockerfile on a host with enough memory for CPU inference. Check /docs, then test a two-page report and verify a page citation. The default mode needs no API token.

## Search modes and checks

The live static app supports direct comparisons. Try “Compare Apple and Microsoft net margins in 2025”. PDF mode uses 520-character passages with 100 characters of overlap, BM25 ranking, finance synonyms, and year filtering. A year must appear in the passage to match a dated query. Headings on other pages may be missed. Run node dashboard.test.cjs for dashboard checks.

For a separate CPU cloud server, build with docker build --build-arg WITH_AI=1 -t finance-ai . and set SEMANTIC=1 at runtime. MiniLM embeds the question and each candidate passage. Reciprocal rank fusion combines BM25 and cosine rankings. The 0.35 cosine cutoff is provisional. The model downloads on first use and document embeddings are recomputed per request. Set ADAPTER separately only after validating the trained weights. With both features enabled, the Qwen selector receives the four best hybrid passages and may abstain. A missing model yields HTTP 503. Keep the default server private until access and resource limits are configured.

The unit tests inject synthetic cosine scores to isolate ranking behavior. They do not measure model quality. The static site operates independently of this server.
