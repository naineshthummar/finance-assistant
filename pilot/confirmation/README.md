# Numeric follow-up protocol

Freeze 25 new prompts and their keys before inference. Use the same five FY2024 issuers. Choose 15 lookups, seven differences and three ratios from extractable rows. Check every source amount against the PDF text and recompute each answer. This deliberately favors available statement cells. It does not test parser misses, narrative questions, refusals or new issuers.

Compare V4 on fresh retrieved contexts against the 7B selector with Decimal execution and the identical V4 fallback. Use the original score function, 0.01 tolerance and one-based page labels. Primary outcome is correct with matching page out of 25. Report two-sided exact McNemar p and discordant counts. No changes to the selector, keys or prompts after scoring. Hardware failures may be retried. Report backend differences.

## Results

The [freeze commit](https://github.com/naineshthummar/finance-assistant/commit/a9705cdcea8a7a4d22749614b4c3b8604fcd677b) preceded prediction generation. The [V4 job](https://github.com/naineshthummar/finance-assistant/actions/runs/49786221766/job/153381885113) retrieved passages for each new question. The first selector attempt requested an accelerator on a CPU runner and failed before generation. The [7B retry](https://github.com/naineshthummar/finance-assistant/actions/runs/49786715536/job/153383548269) used CPU placement with 4-bit NF4 weights, keeping the prompts and labels fixed. The original selector used GPU inference. Hardware and library differences can change predictions.

| Outcome | V4 | 7B tables with V4 fallback | Gains | Losses | Exact paired p |
|---|---:|---:|---:|---:|---:|
| Correct with matching page | 3/25 | 22/25 | 19 | 0 | 0.00000381 |
| Checked correct | 8/25 | 22/25 | 14 | 0 | 0.000122 |

The improvement persisted on new numeric prompts. The selection of extractable cells makes these questions favorable to the table pipeline. The comparison changes the controller, evidence representation and model size together. It cannot attribute the gain to the 7B model alone. Questions share five filings, so within-issuer correlation may make the question-level p-values optimistic. There is no independent second labeler yet. These scores do not measure the deployed 1.5B Space.

## Reproduce

Run `python -S -m pilot.confirmation.report` from the repository root. The script aligns [checked V4 outputs](v4.json) and [7B plans](large.json) by the order of the [frozen prompts](questions.psv), executes the plans, applies V4 fallback and reports both two-sided exact McNemar tests. [CI replay](https://github.com/naineshthummar/finance-assistant/actions/runs/49795208333/job/153412745668) also verifies the [separate browser scores](../../live/audit/README.md).

## Sensitivity to shared companies

The primary comparison treats each question as a pair. A second analysis pairs results within each issuer and resamples whole issuers. With five equal-sized groups there are 3,125 ordered bootstrap draws of size five. The intervals below use the 2.5th and 97.5th percentiles of all draws. The sign-flip p-value enumerates all 32 ways to swap the two systems within whole issuers, using the absolute difference.

| Correct with page | Gain | Company bootstrap 95% interval | Two-sided company sign-flip p |
|---|---:|---:|---:|
| Original 50 | +36 points | +26 to +44 | 0.0625 |
| Numeric 25 | +76 points | +64 to +88 | 0.0625 |

Every issuer favored the table pipeline. Consequently the centered bootstrap produced no draws as extreme as the observed gain under the null. With just five groups that tail estimate is unreliable. The sign-flip test gives the smallest possible two-sided p-value here, 2/32. Neither comparison clears 0.05 at the issuer level. Both sets share the same five issuers. The intervals describe variation among these issuers and cannot establish generalization to new companies.
