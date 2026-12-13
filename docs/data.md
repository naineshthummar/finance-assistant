[Finance Assistant](../README.md)

# Data sources and refresh

The shipped [index](../companies.json) is a snapshot. Its initial figures came from [SEC financial statements mirrored on Hugging Face](https://huggingface.co/datasets/erlenbusch/sec-edgar), joined to [ticker mappings](https://github.com/jadchaar/sec-cik-mapper) by the [historical importer](../scripts/legacy_snapshot.py). Period dates in that snapshot may be normalized to month-end. The workbook and training datasets stay pinned. No market prices are included.

## Refresh from the SEC

The [new importer](../scripts/companyfacts.py) uses the [SEC Company Facts API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). Supply your own application name and monitored contact email in SEC_USER_AGENT. Run from the repository root.

    export SEC_USER_AGENT="Finance Assistant your-contact@example.org"
    python scripts/companyfacts.py --tickers AAPL MSFT

For the existing issuer universe use the [SEC bulk archive](https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip) and run the following command.

    python scripts/companyfacts.py --bulk companyfacts.zip

Alternatively configure the SEC_USER_AGENT repository secret and manually run [the refresh workflow](../.github/workflows/filings.yml). It uploads a candidate for review. Review changes in coverage, filing dates and accession links before replacing companies.json. A selected refresh keeps unselected companies unchanged. The bulk job omits unmatched CIKs and stops if coverage falls below 95%. Neither route discovers new tickers.

The importer pairs USD revenue and NetIncomeLoss from the same annual filing, start and end dates. It accepts 10-K and 10-K/A periods lasting 350–378 elapsed days and filed within 365 days. It prefers RevenueFromContractWithCustomerExcludingAssessedTax, then Revenues, then SalesRevenueNet. It skips ambiguous values and nonpositive revenue, retaining the latest eligible filing per period and up to five periods. Exact SEC dates can differ from the historical snapshot. Verify the filing before interpreting a change.
