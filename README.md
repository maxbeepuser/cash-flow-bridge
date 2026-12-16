# Free cash flow bridge

Amazon earned $18.42 billion more in FY2025, yet generated $25.18 billion less free cash flow on a gross capital spending basis. What absorbed the difference?

[Download the interactive report](https://github.com/maxbeepuser/cash-flow-bridge/raw/refs/heads/main/report/index.html) and open it in a browser. Choose a company and fiscal year, or select a company name in the peer table. The report works offline except for links to individual SEC filings.

![Amazon FY2025 cash flow bridge and comparison with seven other companies](report/preview.png)

## Reading the bridge

Amazon's operating cash flow grew by $23.64bn while cash purchases of productive assets grew by $48.82bn. That spending increase was more than double the additional cash from operations.

| Amazon, $ billions | FY2024 | FY2025 | Change |
| --- | ---: | ---: | ---: |
| Operating cash flow | 115.877 | 139.514 | +23.637 |
| Cash capital expenditure | 82.999 | 131.819 | +48.820 |
| Free cash flow | 32.878 | 7.695 | −25.183 |

Two other comparisons show why the size and direction of a change both matter.

* Alphabet's free cash flow grew by $502m, but its FCF margin fell 2.60 percentage points as revenue grew faster.
* Intel's free cash flow improved by $10.71bn and remained negative at −$4.95bn. A $9.30bn decline in capex explains most of that improvement.

## Data and definitions

[annual_facts.csv](data/annual_facts.csv) contains 280 USD facts from 56 Form 10-K filings. Each row preserves the XBRL concept, CIK, accession number and period. The panel covers Apple, Adobe, Amazon, Cisco, Alphabet, Intel, Meta and Microsoft for FY2019–25. Fiscal years end in different months.

[filings.py](filings.py) reads the SEC's [Company Facts API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). It selects annual periods of 360–375 days to include 53-week years and exclude quarterly facts. For these eight companies, the period end year must equal the filing's fiscal year. This removes prior-year comparatives and preserves the original 10-K presentation. Later restatements and 10-K/A filings are excluded.

[bridge.sql](bridge.sql) pivots the facts and uses SQLite window functions to compare consecutive years within each company. [bridge.csv](report/bridge.csv) contains the results in dollars. FY2019 supplies the baseline for 48 annual comparisons.

* **Free cash flow** equals operating cash flow less gross cash spending on property and equipment. Amazon reports the spending under `PaymentsToAcquireProductiveAssets`. Asset sale proceeds, financing leases and company-specific adjustments can make this measure differ from an issuer's published FCF.
* **FCF margin** divides free cash flow by revenue. **Cash conversion** divides operating cash flow by net income and is left blank for loss years.
* The bridge adds changes in net income, stock-based compensation and other adjustments, then subtracts the change in capex. Other adjustments are the residual between operating cash flow and net income plus stock compensation. The residual includes working capital, depreciation, deferred taxes and other items. The bridge reconciles accounting amounts without assigning a business cause to that residual.

## How the offline report works

SQLite calculates the year-over-year changes. [dashboard.py](dashboard.py) turns the results into 48 views, one for each company and comparison year. For each waterfall chart, Python starts with the previous year's free cash flow, adds the four changes in order and draws the bars at the corresponding balances.

The output is a single HTML file with inline SVG charts. Ordinary links and CSS switch between the precomputed views. For example, opening the report with `#INTC-2025` selects Intel's 2025 figures. Browser back and forward work offline. The report needs no server, browser scripting or external libraries.

## Run locally

Python 3.12 with its standard SQLite module is sufficient. No API key or package installation is required.

```sh
python -m unittest -v
python dashboard.py
```

Open `report/index.html`. The build also writes the CSV and checks all 48 bridges in integer dollars. It rejects duplicate metrics, missing years, incomplete statements and inconsistent capex signs.

To refresh the source snapshot, set `SEC_USER_AGENT` to your organization and contact email following the [SEC access guidance](https://www.sec.gov/about/developer-resources), then run `python filings.py` followed by `python dashboard.py`. Review any changes to the source CSV before updating the report.
