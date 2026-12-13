# Finance Assistant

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
