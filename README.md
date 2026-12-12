---
title: Finance Assistant
sdk: docker
app_port: 7860
---

# Finance Assistant

[Open Finance Assistant](https://huggingface.co/spaces/Naineeshthummar/finance-assistant)

## Search and compare

Use **Find company** with a ticker such as TSLA or NVDA, or search a name. Add both before asking “Compare TSLA and NVDA revenue in 2025”. The comparison table uses the last available period for each issuer. Check the end dates before comparing. The bundled Apple and Microsoft examples cover FY 2023–2025. The searchable index loads on demand and covers 4,538 ticker records in the first successful build. Multiple securities can represent one company.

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

For optional cloud inference install torch, transformers==4.51.3, peft==0.15.2 and accelerate==1.6.0 in the server image and set ADAPTER to a trusted adapter directory or model repository. The default CPU container uses search only. Test adapter accuracy and latency before enabling it publicly.

## Deployment

Use a Docker Space with this repository at the build root. Check /docs, then test a two-page report and verify a page citation. The default mode needs no API token.

## Search modes and checks

The live static app supports direct comparisons. Try “Compare Apple and Microsoft net margins in 2025”. PDF mode uses 520-character passages with 100 characters of overlap, BM25 ranking, finance synonyms, and year filtering. A year must appear in the passage to match a dated query. Headings on other pages may be missed. Run node dashboard.test.cjs for dashboard checks.

For a separate CPU cloud server, build with docker build --build-arg WITH_AI=1 -t finance-ai . and set SEMANTIC=1 at runtime. MiniLM embeds the question and each candidate passage. Reciprocal rank fusion combines BM25 and cosine rankings. The 0.35 cosine cutoff is provisional. The model downloads on first use and document embeddings are recomputed per request. Set ADAPTER separately only after validating the trained weights. With both features enabled, the Qwen selector receives the four best hybrid passages and may abstain. A missing model yields HTTP 503. Keep the default server private until access and resource limits are configured.

The unit tests inject synthetic cosine scores to isolate ranking behavior. They do not measure model quality. The static site operates independently of this server.
