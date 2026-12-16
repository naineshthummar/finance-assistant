# Deployed Space audit

[Chromium run](https://github.com/naineshthummar/finance-assistant/actions/runs/49785945372) · [New-company outputs](newco.json) · [Holdout outputs](holdout.json)

The browser opened the public Space directly and selected the issuer for each unmodified prompt. It submitted all questions in default mode, enabled Qwen, verified the enabled state and repeated them in the same order. Both jobs received the same HTML SHA-256, recorded in each output file. The audit uses the app's displayed answer and its direct PDF links. It ignores suggested evidence below an abstention.

| Mode | Set | Checked correct | Correct with page | Refusals |
|---|---|---:|---:|---:|
| Default | New companies | 11/60 | 1/50 | 59/60 |
| Qwen enabled | New companies | 10/60 | 0/50 | 60/60 |
| Default | Holdout | 0/25 | 0/25 | 25/25 |
| Qwen enabled | Holdout | 0/25 | 0/25 | 25/25 |

All ten unsupported requests were correctly declined in each mode. The one default answer was Progressive's total liabilities of USD 80,154 million on PDF page 82. The holdout has no unsupported requests. A refusal earns no citation credit. These are end-to-end outcomes. The browser checks vocabulary before model selection, may reject a plan, and can use exact lookup after model abstention. Enabling Qwen does not mean every question reached it. No model-only effect can be inferred.

The live explorer handles a narrower vocabulary than the research pipeline. For example, “How much did Apple spend on research and development in fiscal 2024?” contains “spend”, which is outside the basic allowlist. The research pilot uses retrieval over filing text. The Python timing benchmark uses shorter prompts and a separate inference backend.

## Replay

Run `python -S -m live.audit_report`. Each saved row holds mode, zero-based position in the original split, displayed answer list, source-link labels and first status line. To collect new observations, install Playwright and Chromium and run `python -u -m live.audit_space newco` and `python -u -m live.audit_space holdout`. Each profile downloads about 1.1 GB. Check the SOURCE hash before comparing runs. The live page and upstream model can change.

[Updated browser audit and mixed PDF set](v2/README.md). The scores above describe the original deployment.
