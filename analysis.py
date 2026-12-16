"""Build the SQL views in memory, validate the panel and export the bridge."""

import csv
import sqlite3
from filings import COLUMNS, FACTS, ISSUERS, ROOT, YEARS

REPORT = ROOT / "report"
EFFECTS = ("earnings_effect", "sbc_effect", "other_effect", "capex_effect")


def analyze(data=FACTS):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    try:
        db.executescript((ROOT / "bridge.sql").read_text())
        with data.open(newline="") as source:
            reader = csv.reader(source)
            if next(reader) != COLUMNS:
                raise ValueError("Unexpected facts header")
            db.executemany("INSERT INTO facts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", reader)
        rows = [dict(r) for r in db.execute("SELECT * FROM bridge ORDER BY ticker, fy")]
    finally:
        db.close()

    expected = [(t, y) for t in sorted(ISSUERS) for y in YEARS]
    if [(r["ticker"], r["fy"]) for r in rows] != expected:
        raise ValueError("Expected one filing per issuer and year")
    for row in rows:
        if any(row[k] is None for k in ("sales", "earnings", "sbc", "capex", "cfo")):
            raise ValueError("Incomplete financial statements")
        if row["sales"] <= 0 or row["capex"] < 0:
            raise ValueError("Check revenue and capex sign conventions")
        if row["fy"] > YEARS.start:
            residual = row["fcf_change"] - sum(row[k] for k in EFFECTS)
            if residual:
                raise ValueError(f"Unexplained change of {residual} USD")
    return rows


def export(rows):
    REPORT.mkdir(exist_ok=True)
    with (REPORT / "bridge.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 5) if isinstance(v, float) else v for k, v in row.items()})


if __name__ == "__main__":
    export(analyze())
