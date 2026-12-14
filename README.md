# Finance Assistant

Explore 50 precomputed filing questions and inspect the ranked PDF pages. For custom questions, run the local service. **This is not investment advice.**

[Architecture](pilot/architecture.md) · [Evaluation protocol](pilot/protocol.md) · [Run locally](pilot/README.md) · [Training](train/README.md)

[Download the V4 adapter](https://huggingface.co/Naineeshthummar/finance-assistant-v4) · [Open Filing Lab](https://huggingface.co/spaces/Naineeshthummar/finance-assistant) · [Watch the pilot demo](media/pilot.mp4)

![Filing Lab with ranked evidence](media/pilot.png)

## FY2024 filings

The pilot uses five FY2024 filings. Fiscal years follow each company’s Form 10-K. The reports have different period ends.

| Company | Ticker | Fiscal year | Year ended |
| --- | --- | --- | --- |
| [Apple](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) | AAPL | FY2024 | September 28, 2024 |
| [JPMorgan Chase](https://www.sec.gov/Archives/edgar/data/19617/000001961725000270/jpm-20241231.htm) | JPM | FY2024 | December 31, 2024 |
| [Walmart](https://www.sec.gov/Archives/edgar/data/104169/000010416924000056/wmt-20240131.htm) | WMT | FY2024 | January 31, 2024 |
| [Tesla](https://www.sec.gov/Archives/edgar/data/1318605/000162828025003063/tsla-20241231.htm) | TSLA | FY2024 | December 31, 2024 |
| [ExxonMobil](https://www.sec.gov/Archives/edgar/data/34088/000003408825000010/xom-20241231.htm) | XOM | FY2024 | December 31, 2024 |

## Deliverables

- Filing search with page citations and a retrieval inspector
- Base and fine-tuned model comparison on 50 frozen questions
- Benchmark results table with baselines and limitations.
- Reproducible training scripts, loss curves and published PEFT adapter
- Docker setup, tests, architecture diagram and demo video

## Revised FY2024 development pilot

With the same retrieved evidence, V4 improved **protocol compliance from 18% to 60%** and **content-only accuracy from 46% to 58%** relative to zero-shot Qwen. The two models each explicitly declined nine of ten unsupported questions. On the 40 answerable questions alone, content scores were 14/40 for zero-shot, 16/40 for few-shot and 20/40 for V4. Only 14 V4 responses were correct with a matching page.

All six runs used the original V4 adapter or its unmodified base model in one T4 session with greedy FP16 decoding. No retraining was performed.

| Evidence | Generator | Content only | Invalid format | Protocol compliance | App accuracy | Correct + page / 40 |
|---|---|---:|---:|---:|---:|---:|
| Supplied | Base zero-shot | 46% | 74% | 26% | 24% | 1 |
| Supplied | Base few-shot | 48% | 30% | 56% | 42% | 16 |
| Supplied | V4 | 74% | 12% | 76% | 64% | 17 |
| Retrieved | Base zero-shot | 46% | 82% | 18% | 20% | 0 |
| Retrieved | Base few-shot | 32% | 44% | 34% | 34% | 4 |
| Retrieved | V4 | 58% | 18% | 60% | 56% | 14 |

Each run covers 50 questions, including ten requests for undisclosed FY2024 breakdowns. Content scoring ignores citations and evaluates parseable calculator calls. The format check tests citations and task-specific tool syntax. Compliance also checks numeric grounding and accepts explicit refusals. The app can turn invalid answers into refusals. The last column requires the correct answer and a labeled page on the 40 answerable cases.

Supplied evidence includes a reference passage for answerable questions. Retrieved evidence uses the actual search results. The prompts are a development benchmark because prior errors informed retrieval changes. Page matching can miss valid alternatives and does not establish that an answer is supported.

| Search | Page hit@5 | MRR@5 | Passage with all annotated strings |
|---|---:|---:|---:|
| BM25 | 37/40 (92.5%) | 0.677 | 33/40 |
| Hybrid | 37/40 (92.5%) | 0.681 | 33/40 |
| Hybrid + statement hints + reranker | 38/40 (95%) | 0.892 | 35/40 |

Retrieval uses section hints and repeated table headers. The final stage reranks 40 candidates and returns five distinct pages. It reserves a position for a likely primary statement when available. The pipeline passed the 30/40 page target with 38/40 hits. The more demanding string check found every annotated anchor in one returned passage on a labeled page for 35/40 questions. This extra diagnostic cannot prove that the correct table column was extracted. The [original pilot](https://github.com/naineshthummar/finance-assistant/tree/bf2d65c4ba209db07be745fb309b7689b3560267) used easier negatives and a different search pipeline.

[Raw outputs](pilot/predictions.json) · [Scoring rules](pilot/protocol.md) · [Training loss](train/loss.png) · [Adapter license](https://huggingface.co/Naineeshthummar/finance-assistant-v4/blob/main/LICENSE)

## Ask your own question

With Docker running, start the local service from the repository root.

```bash
V4_ADAPTER=Naineeshthummar/finance-assistant-v4 docker compose -f compose.pilot.yaml up --build
```

Open [localhost:7861](http://127.0.0.1:7861) after indexing. The first request downloads the base model separately. The public Space replays saved examples. [Reproduce the benchmark](pilot/README.md).

## Current dashboard

Explore annual revenue, net income and margins across US SEC filings. Compare companies by fiscal year and follow the filing links to verify the numbers.

**[Open the dashboard](https://huggingface.co/spaces/Naineeshthummar/finance-assistant)** · [Watch the demo](https://raw.githubusercontent.com/naineshthummar/finance-assistant/main/media/finance-assistant.mp4) · [Dashboard guide](docs/dashboard.md)

Search for TSLA, select **Net margin** and compare it with Apple. Check each period end before interpreting the difference. The dashboard uses a [snapshot](docs/data.md) of 3,857 issuers and 4,538 ticker records. It runs in the browser without Qwen.

[![Dashboard showing Tesla revenue and company comparisons](media/comparison.jpg)](docs/dashboard.md)
