# Browser audit after the lookup update

[Original 85 prompts](https://github.com/naineshthummar/finance-assistant/actions/runs/49916730206) · [Mixed set](https://github.com/naineshthummar/finance-assistant/actions/runs/49916917320) · [Earlier scores](../README.md)

Chromium opened the deployed Space, required the 25-example replay to be present, then used only the live question controls. Each runner submitted the original wording in order, first with default lookup and then with optional Qwen enabled. Exact and normalized row matches run before the optional model. Live results never consult the replay. The model can time out. Timeouts count as failures, including on unsupported questions. Only a displayed refusal gets refusal credit. Only answer links count toward citation accuracy.

The old 85 questions informed the wording changes. These reruns are development measurements. The published 7B experiments use a different inference pipeline.

| Split | Mode | Checked correct | Correct with page | Refusals | Timeouts |
|---|---|---:|---:|---:|---:|
| Additional issuers | Default | 36/60 | 26/50 | 34 | 0 |
| Additional issuers | Qwen enabled | 36/60 | 26/50 | 30 | 4 |
| Original holdout | Default | 7/25 | 7/25 | 18 | 0 |
| Original holdout | Qwen enabled | 7/25 | 7/25 | 18 | 0 |
| Mixed | Default | 10/20 | 5/15 | 15 | 0 |
| Mixed | Qwen enabled | 10/20 | 5/15 | 15 | 0 |

Across the reused 85 prompts, default checked accuracy rose from 11/85 to 43/85. Correct cited answers rose from 1/75 to 33/75 among answerable cases. The other ten successes were correct refusals. The Qwen-enabled path went from 10/85 to 43/85. The four timeouts replaced default refusals on answerable prompts at zero-based indices 4, 16, 40 and 53. Qwen supplied no additional correct answers. These results support keeping the default lookup first.

The changes normalize sales and revenue, handle possessives and common spending language, and recognize signed changes and some percentages. They do not retrieve prose or invent missing breakdowns. All three runs used the same deployed HTML hash.

## PDF-first mixed set

The [20 additional questions](../../../pilot/mixed.psv) were [frozen](https://github.com/naineshthummar/finance-assistant/commit/8d523298f949c8bd2d4ba4a3792cb6d9354a4af5) after deployment and before scoring. Each filing contributed a balance-sheet lookup, a numeric question from the narrative, a cover-page text question and an unsupported request. Source values were checked against PDF text before testing whether they had corresponding extracted rows. This is a small diagnostic set on known companies, with no second human review.

Both modes found all five balance-sheet values with the right pages and rejected the five unsupported requests. Neither returned the five narrative numbers or five text answers. None of those five narrative numbers appeared as a value in the corresponding issuer's parsed rows. The live feature searches statement rows, so a missing row can prevent a correct answer even when a PDF contains it.

## Reproduce

Run `python -S -m live.audit_report` for the archived and current results. Output columns are checked correct, correct with page and explicit refusals. The checked denominator includes unsupported questions. The citation denominator excludes them. For fresh observations run `python -m live.audit_space` with one split name after installing Playwright and Chromium. Each profile downloads the optional model. Compare the HTML SHA-256 printed at startup with the archived one. Results can vary with device speed.

[New-company outputs](newco.json) · [Holdout outputs](holdout.json) · [Mixed outputs](mixed.json)
