# What the V4 checker rejected

This is a post-hoc review of the **50 development questions** with retrieved evidence. It does not change the [checker](../rag/generate.py), reference pages or scores. Question numbers are one-based in [the frozen file](questions.psv). Page numbers below are physical PDF pages, including covers.

Of 26 final refusals, 10 were on unsupported questions (9 explicit refusals plus one blocked answer). The other 16 were on answerable questions (10 failed grounding and 6 failed format and were blocked). Refusal precision was 10/26, or 38.5%. The other three format failures still passed the application checker. The format metric is stricter than the app in some respects.

## Review of all 11 valid-format grounding failures

I compared the raw output, the specific cited excerpt in [the saved contexts](contexts.json.gz), and the labeled evidence. Money is in USD millions unless otherwise stated.

| # | Cited page and raw value | Finding |
|---|---|---|
| 12 | JPM 113 · 10,700 | Wrong amount and citation. The firmwide credit loss provision was 10,678. The excerpt does not state 10.7 billion for that metric. |
| 15 | JPM 321 · RATIO(10601,17394) | Wrong inputs. The operating lease excerpt supplies neither operand. Net income and total net revenue were 58,471 and 177,556. |
| 21 | TSLA 35 · 97,690 | **False rejection.** The excerpt reports total revenue of $97.69 billion. Multiplying by 1,000 exactly matches the requested value. The number matcher does not convert scale. The labeled page is 52. |
| 23 | TSLA 51 · 29,098 | Wrong amount on the right page. The excerpt lists short-term investments of 20,424. |
| 25 | TSLA 43 · RATIO(100086,97690) | Wrong numerator and citation. The excerpt discusses margins. Energy revenue was 10,086, not 100,086. |
| 30 | TSLA 41 · 4,053 | Correct rejection on an unsupported question. The $4.05 billion is a change in combined energy revenue, not Powerwall-only revenue. |
| 32 | XOM 64 · 21,923 | Wrong amount and citation. This cash-flow discussion does not support the answer. Equity affiliate income was 6,194. |
| 34 | XOM 75 · RATIO(349585,17008) | Wrong inputs. The cited excerpt covers internal controls. The relevant ratio is 33,680 divided by 349,585. |
| 41 | WMT 43 · 648,125 | **Right amount, missing from the cited excerpt.** The full page contains the row, but the model's excerpt omits it. Retrieved page 56 also contains the row. The app correctly required support inside the cited excerpt. |
| 43 | WMT 60 · 622. | Wrong amount and citation. The cash flow excerpt is not a balance sheet. Net property and equipment was 110,810. |
| 45 | WMT 57 · RATIO(16270,648125) | Wrong numerator. Consolidated net income includes noncontrolling interests. Attributable income was 15,511. Neither operand is in the cited excerpt. |

**Nine incorrect or unsupported outputs, one excerpt gap and one false rejection.** Matching 6.08 against $6.08 works in either direction. A change to accept equivalent units would recover one supported answer in this audit. That would not by itself raise the published **14/40** correct-with-matching-page score. Neither of the two correct numbers cited a page accepted by the frozen key. Crediting alternate pages requires a separately versioned review.

## Reproduce the review

Run `python -m pilot.audit_rejections` from the repository root. This prints raw responses and cited excerpts for the eleven cases, without running a model. The full Walmart table can be checked in the [FY2024 report](https://stock.walmart.com/_assets/_1a9b2ecde815f476eb7ba08b9c77bd49/walmart/sec/0000104169-24-000081/walmartannualreport2024.pdf#page=43). Future experiments should prioritize matching the correct row and period, keeping table rows with headers, and choosing a supporting passage before generating the citation.
