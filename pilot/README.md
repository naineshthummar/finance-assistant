# Reproduce the FY2024 pilot

Use Python 3.12 from the repository root. Install Tesseract with English language data for the Walmart report. The evaluation requires internet access for model weights and PDF downloads. Install PyTorch appropriate for your machine first.

    pip install -r rag/requirements.txt peft==0.18.0 accelerate==1.10.1
    OMP_THREAD_LIMIT=1 python -m rag.ingest
    python -m pilot.verify
    python -m pilot.search

The index contains only the five evaluation filings. AAPL, TSLA and XOM use 10-K PDFs. The JPM and WMT annual report PDFs also include material outside the filing. Physical page numbers include front matter. The Walmart PDF requires OCR because its text layer is scrambled. Extraction is lossy, so check the linked table before using any value. The PDF hashes in sources.sha256.json guard against a change of edition.

## Answer generation

Use the [published V4 adapter](https://huggingface.co/Naineeshthummar/finance-assistant-v4) for a replay. Prepare the few-shot examples separately from the evaluation corpus. Run both generators on the same hardware.

    python -m rag.ingest --train
    python -m train.data

    python -m pilot.evaluate
    python -m pilot.evaluate --adapter Naineeshthummar/finance-assistant-v4
    python -m pilot.demo

Alternatively run `python -m pilot.paired` for both passes on one GPU. For a separate GPU host, run `python -m pilot.prepare` on the retrieval host and transfer results/contexts.json to the same location on the GPU host along with train.json and the adapter. This package includes labels for scoring. Generation receives only the question and evidence. Regenerate the browser data on the retrieval host with results/retrieved.json and the six answer reports present.

## Local live questions

    V4_ADAPTER=Naineeshthummar/finance-assistant-v4 docker compose -f compose.pilot.yaml up --build

Open http://127.0.0.1:7861 after indexing. The first request loads the generator. Supply a compatible public PEFT ID with V4_ADAPTER to enable the optional fine-tuned model. Keep the CPU server local. The public Space is a precomputed replay and its dashboard works separately. The first revised start rebuilds older Docker indexes. Rebuild the pilot-index volume after any later corpus or embedding changes.

## Limits

Reference contexts select the answer-bearing span by construction. They measure answering when the evidence is available. End-to-end runs use only ranked evidence. An abstention may reflect missing evidence, an invalid tool call or a missing citation. Page checks do not guarantee faithful reasoning. The deterministic tool checks operand presence but cannot prove that the correct accounting rows were chosen. This is not investment advice.

## Score saved outputs without running the generator

After producing results/retrieved.json from the same PDF editions and retrieval code, run the following commands. The first builds the supplied evidence locally. The second applies the metrics to the six raw prediction lists in frozen question order. Rebuilding the index on different hardware can change tied results, so check the retrieved context digest with `python -m pilot.digest` against `pilot/evidence.sha256` before comparing scores.

    python -m pilot.prepare
    python -m pilot.rescore
    python -m pilot.demo
