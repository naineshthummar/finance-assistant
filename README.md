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

## Pilot results

[Retrieval run](https://github.com/naineshthummar/finance-assistant/actions/runs/49108101442) · [Frozen cases](https://github.com/naineshthummar/finance-assistant/tree/ae457bc63d23178e9efc50b5ac47d033033ff59d/pilot)

| Method | Reference page in top five | MRR@5 |
| --- | ---: | ---: |
| BM25 | 15/40 (37.5%) | 0.270 |
| BM25 + dense search | 14/40 (35.0%) | 0.257 |
| Hybrid + cross-encoder | 21/40 (52.5%) | 0.373 |

The reranker found six more reference pages than BM25 overall. It still missed 19. These figures measure retrieval only. The 10 unsupported questions are excluded from page scoring. The pilot has only five issuers, and other pages may also contain valid evidence. Walmart relies on OCR.

The QLoRA run completed 313 steps on 2,500 examples. The [training log](train/kaggle-loss.csv) and [loss plot](train/loss.png) from the Kaggle output measure token loss on a narrow synthetic task.

### Answer evaluation

| Evidence | Generator | Correct / 50 | Correct with matching page / 40 | Abstained / 50 | Abstention precision | Abstention recall |
|---|---|---:|---:|---:|---:|---:|
| Supplied | Base zero-shot | 11 | 1 | 49 | 20.4% | 100.0% |
| Supplied | Base few-shot | 19 | 12 | 24 | 20.8% | 50.0% |
| Supplied | V4 | 32 | 15 | 22 | 45.5% | 100.0% |
| Retrieved | Base zero-shot | 11 | 1 | 49 | 20.4% | 100.0% |
| Retrieved | V4 | 23 | 5 | 31 | 32.3% | 100.0% |

With identical retrieved passages, V4 scored 23/50 (46%) versus 11/50 (22%) for zero-shot Qwen. Ten V4 successes were correct abstentions. Of 40 answerable questions, V4 answered 13 correctly and only five also matched the labeled page. V4 abstained on 21 answerable questions. With supplied evidence V4 scored 32/50 (64%). This easier condition includes a reference passage for answerable questions.

All five runs used greedy FP16 generation on the same Kaggle T4 session, the same citation checks and calculator, and [these frozen questions](https://github.com/naineshthummar/finance-assistant/blob/main/pilot/questions.psv). Invalid answers can be converted to abstentions. Correctness uses a numeric tolerance or required text phrases. A page match does not establish faithfulness. This small pilot has no retrieved few-shot baseline. [Raw predictions in question order](https://github.com/naineshthummar/finance-assistant/blob/main/pilot/predictions.json).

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

## Optional local tools

| Goal | Start here |
| --- | --- |
| Search PDF reports and inspect page citations | [Docker server and v2 evidence selector](docs/server.md) |
| Calculate ratios from annual records | [SEC calculator and v3 table experiment](docs/annual.md) |
| Refresh annual figures from SEC Company Facts | [Data sources and import](docs/data.md) |

[Download both adapters on Hugging Face](https://huggingface.co/Naineeshthummar/finance-assistant-adapters/tree/main). Use v2 for PDF passage selection and v3 for annual table questions. Each needs its own base model.

## What the tests show

Qwen 1.5B alone matched 282 of 500 generated table answers exactly (56.4%). We changed the calculator after inspecting test errors, so the [combined replay](docs/annual.md) is a development check.

On the separate PDF selector fixture, a simple metric check tied the 0.5B model. [See the retrieval baselines and limitations](docs/evaluation.md).
