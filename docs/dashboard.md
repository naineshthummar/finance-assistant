[Finance Assistant](../README.md)

# Dashboard guide

## Company directory

**3,857 distinct SEC issuers · 4,538 ticker records · Up to five annual periods per issuer**

[Download the searchable Excel directory](https://raw.githubusercontent.com/naineshthummar/finance-assistant/main/data/Finance-Assistant-Companies.xlsx) · [Browse the source data](https://github.com/naineshthummar/finance-assistant/blob/e9d731b474b8e6fe2d9d0f453e5d70b52aea2eb1/companies.json)

Filter by company name or ticker to find the SEC identifier (CIK), first and last period ends, and number of annual periods available. The directory groups tickers by CIK. For example, Alphabet’s GOOG and GOOGL share one issuer. The workbook reflects the linked snapshot and does not refresh automatically.

## Interactive KPIs

A stock ticker is a short code that identifies a security on an exchange. For example, enter `AAPL` for Apple or `MSFT` for Microsoft.

In the [live dashboard](https://huggingface.co/spaces/Naineeshthummar/finance-assistant), choose a KPI to chart revenue, net income, net margin or year-over-year revenue growth. Select a bar or use the year selector to inspect a fiscal year. Turn on **Match the selected year across companies** to flag missing records. Check the filing dates because fiscal years can end in different months.

Try Apple’s net margin. Select 2024 and then 2025. Net income divided by revenue rose from 24.0% to 26.9%, a gain of about 2.9 percentage points. Growth requires two consecutive years of revenue.

## Dashboard walkthrough

Find `TSLA`, compare Apple and Tesla’s 2025 net margins, then ask **“And 2024?”** to keep both companies and change the year. Follow the SEC links to check each company’s fiscal period.

[![Finance Assistant showing Tesla revenue history, the comparison table and cited Apple and Tesla net margins](../media/comparison.jpg)](https://raw.githubusercontent.com/naineshthummar/finance-assistant/main/media/finance-assistant.mp4)

<details>
<summary>View the starting dashboard and Tesla lookup</summary>

| Apple overview | Tesla lookup |
| --- | --- |
| [![Apple revenue and margin dashboard](../media/overview.jpg)](../media/overview.jpg) | [![Tesla revenue trend and filing link](../media/tesla.jpg)](../media/tesla.jpg) |

</details>

The walkthrough shows the public dashboard. The optional Qwen evidence selector runs separately in the local or Colab setup.

## Search and compare

Use **Find company** with a ticker such as TSLA or NVDA, or search a name. Add both before asking “Compare TSLA and NVDA revenue in 2025”. The comparison table uses the last available period for each issuer. Check the end dates before comparing. The bundled Apple and Microsoft examples cover FY 2023–2025. The searchable index loads on demand.


Ask about a metric, then try “And 2024?” to carry forward the previous question. Select up to three public PDFs at once for per-document passages with page numbers. “Report highlights” and “Risk factors” return extracts, not generated analysis. Use Export CSV for all loaded years and Print / PDF for a printable view. Clear chat removes the conversation. Company data switches out of PDF mode.

The [browser version](../static/index.html) loads the ticker index from GitHub on demand. PDF text stays in the browser. The PDF reader loads from jsDelivr. The hosted Space is a separate deployment. For the snapshot’s origin and coverage limits see [data sources](data.md).

The [dashboard source](../static/index.html) preserves PDF line breaks and carries recognized year headings into later passages within a table. An ellipsis separates header context from the passage. A new date line, blank line or page boundary ends that context. Verify the column visually when several years appear together. Scans and fragmented headers may still fail.
