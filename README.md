---
title: Finance Assistant
sdk: docker
app_port: 7860
---

# Finance Assistant

[Open the live dashboard](https://huggingface.co/spaces/Naineeshthummar/finance-assistant)

The hosted version in static/index.html uses browser-based PDF.js extraction and term weighting. It downloads the parser from jsDelivr and keeps documents in the browser. The separate Python server described below adds optional model selection.

Compare illustrative companies, upload a public financial report and trace search results to the original PDF pages. The sample figures are fictional. Uploaded documents replace search context only. Switching companies resets that context.

## Try it

Open index.html for the offline sample. For PDF search, build the Dockerfile and expose port 7860, or run these commands on a Python 3.12 server.

    pip install -r requirements.txt
    uvicorn app:app --port 7860
    pip install reportlab httpx
    python -m unittest

Try “What was revenue in 2025?” and compare the first excerpt with the prior year. PDF page numbers count from the first page, including covers. Text extraction can lose column headings and table structure. Scans require external OCR. Limit uploads to 8 MB, 200 pages and 600,000 extracted characters. The browser sends the extracted pages on each search. The app does not intentionally persist reports. Use trusted public documents only. Restrict access and isolate PDF parsing before accepting untrusted traffic.

## Evidence selection

FastAPI extracts text with pypdf. Search normalizes selected synonyms, ranks overlapping passages by term rarity, frequency and length, and returns up to four verbatim excerpts. A keyword match can be irrelevant. Always check the source. There is no investment recommendation or automatic validation of financial claims.

The optional Qwen experiment generates an excerpt index or abstains. The server returns only the selected source text. Import train.ipynb into a fresh Kaggle GPU notebook with internet enabled. It trains a 4-bit LoRA adapter on 320 synthetic examples and writes adapter/ and metrics.json. Compare exact selection counts and false selections on 50 held-out synthetic examples with a different year. These examples share templates and do not measure real filing performance. No trained weights or performance claims ship here.

For optional cloud inference install torch, transformers==4.51.3, peft==0.15.2 and accelerate==1.6.0 in the server image and set ADAPTER to a trusted adapter directory or model repository. The default CPU container uses search only. Test adapter accuracy and latency before enabling it publicly.

## Deployment

Use a Docker Space with this repository at the build root. Check /docs, then test a two-page report and verify a page citation. The default mode needs no API token.
