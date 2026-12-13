[Finance Assistant](../README.md)

# Local PDF search

For keyword search without downloading any models, run these commands from the repository root.

    docker build -t finance-search .
    docker run --rm -p 127.0.0.1:7860:7860 finance-search

Open http://127.0.0.1:7860 and choose a public, text-based PDF. The local server receives the PDF. Limit each file to 8 MB, 200 pages and 600,000 extracted characters. Check the original page, especially when text extraction loses table alignment. Scans require external OCR. Keep the service private.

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

[Verified Linux CPU run](https://github.com/naineshthummar/finance-assistant/actions/runs/49102471168) · Qwen selected page 2 and the correct USD 79 million revenue figure before and after container recreation. This controlled fixture checks integration, not general model accuracy.

The [Docker verification workflow](../.github/workflows/docker.yml) builds the search-only and AI images on a fresh Linux runner. It checks a two-page PDF over HTTP, then recreates the AI container with the same model cache and repeats the test. Run it from GitHub Actions or reproduce its checks using [smoke.py](../tests/smoke.py) and ReportLab.

## Manual installation and model sizes

[Download finance-evidence-v2.zip from Hugging Face](https://huggingface.co/Naineeshthummar/finance-assistant-adapters/resolve/455b021c7b2fbfe541df8d71c60f182ab7a7d782/finance-evidence-v2.zip) · **2.01 MB** (2,011,842 bytes). No retraining or access to the author's account is required.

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

## How retrieval works

The server normalizes terms, ranks 520-character passages with 100 characters of overlap and returns up to four candidates. Recognized table year headers can be joined to later excerpts on the same page with an ellipsis. The year filter applies to that combined context. This is a retrieval hint, not a way to assign numbers to columns.

With SEMANTIC=1 the server combines BM25 and MiniLM ranks using reciprocal rank fusion. The similarity cutoff of 0.35 is provisional. The optional v2 selector picks one passage or abstains. See [the baseline comparison](evaluation.md) before enabling it. An unavailable configured model can return HTTP 503.

## Local checks

    python -m pip install -r requirements.txt reportlab httpx
    python -m unittest
    node tests/dashboard.test.cjs
    uvicorn app:app --port 7860

## Architecture

The diagram shows the original DuckDB snapshot build and v2 evidence selector. The [Company Facts importer](data.md) offers a separate refresh path. The [v3 calculator](annual.md) reads structured rows directly.

![Original snapshot build, BM25 and MiniLM retrieval, and Qwen evidence selection](../media/finance-assistant-architecture.webp)
