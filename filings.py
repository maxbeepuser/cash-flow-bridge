"""Extract original annual 10-K numbers, keeping accession and concept for each value."""

import csv
import json
import os
from datetime import date
from pathlib import Path
from time import sleep
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
FACTS = ROOT / "data" / "annual_facts.csv"
ISSUERS = {
    "AAPL": "0000320193", "ADBE": "0000796343", "AMZN": "0001018724",
    "CSCO": "0000858877", "GOOGL": "0001652044", "INTC": "0000050863",
    "META": "0001326801", "MSFT": "0000789019",
}
YEARS = range(2019, 2026)
CONCEPTS = {
    "sales": ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"),
    "earnings": ("NetIncomeLoss",),
    "cfo": ("NetCashProvidedByUsedInOperatingActivities",),
    "capex": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"),
    "sbc": ("ShareBasedCompensation",),
}
COLUMNS = ["ticker", "cik", "fy", "start", "end", "filed", "accession",
           "metric", "concept", "usd"]


def annual(row, year):
    if (row["form"], row.get("fp"), row.get("fy")) != ("10-K", "FY", year):
        return False
    end = date.fromisoformat(row["end"])
    span = (end - date.fromisoformat(row["start"])).days + 1
    # In this issuer set FY matches the calendar year in which the period ends.
    # Earlier comparative columns carry the same fy as the filing.
    return end.year == year and 360 <= span <= 375


def extract(ticker, company, years=YEARS):
    cik = ISSUERS[ticker]
    if int(cik) != int(company["cik"]):
        raise ValueError(f"Unexpected CIK for {ticker}")
    facts = company["facts"]["us-gaap"]
    for year in years:
        period = None
        for metric, concepts in CONCEPTS.items():
            candidates = []
            for concept in concepts:
                records = facts.get(concept, {}).get("units", {}).get("USD", [])
                candidates.extend((concept, r) for r in records if annual(r, year))
            if not candidates or len({r["val"] for _, r in candidates}) > 1:
                raise ValueError(f"Missing or conflicting {ticker} {year} {metric}")
            concept, row = candidates[0]
            key = tuple(row[k] for k in ("start", "end", "filed", "accn"))
            if period and period != key:
                raise ValueError(f"Inconsistent filing for {ticker} {year}")
            period = key
            yield (ticker, cik, year, *period, metric, concept, row["val"])


def write_snapshot(fetch):
    rows = [row for ticker, cik in ISSUERS.items() for row in extract(ticker, fetch(cik))]
    with FACTS.open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)


def download(cik):
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    sleep(.3)
    request = Request(url, headers={"User-Agent": os.environ["SEC_USER_AGENT"]})
    with urlopen(request, timeout=40) as response:
        return json.load(response)


if __name__ == "__main__":
    if not os.getenv("SEC_USER_AGENT"):
        raise SystemExit("Set SEC_USER_AGENT to your organization and contact email.")
    write_snapshot(download)
