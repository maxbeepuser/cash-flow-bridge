import sqlite3
from pathlib import Path
import tempfile
import unittest
from analysis import EFFECTS, analyze
from filings import FACTS, annual


class FilingTests(unittest.TestCase):
    def test_53_week_year(self):
        row = dict(form="10-K", fp="FY", fy=2023, start="2022-09-25", end="2023-09-30")
        self.assertTrue(annual(row, 2023))
        self.assertFalse(annual(dict(row, start="2023-07-01"), 2023))
        self.assertFalse(annual(dict(row, form="10-Q"), 2023))

    def test_filing_year_can_include_comparatives(self):
        row = dict(form="10-K", fp="FY", fy=2025, start="2023-01-01", end="2023-12-31")
        self.assertFalse(annual(row, 2025))

    def test_bad_snapshots(self):
        lines = FACTS.read_text().splitlines()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            for case, error in [(lines[:-1], ValueError), (lines[:-5], ValueError),
                                (lines + [lines[-1]], sqlite3.IntegrityError)]:
                path.write_text("\n".join(case))
                with self.assertRaises(error):
                    analyze(path)


class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = {(r["ticker"], r["fy"]): r for r in analyze()}

    def test_reconciliation(self):
        self.assertEqual(len(self.panel), 56)
        for (ticker, year), row in self.panel.items():
            if year == 2019:
                self.assertIsNone(row["prior_fcf"])
                continue
            prior = self.panel[ticker, year-1]["fcf"]
            self.assertEqual(row["prior_fcf"], prior)
            self.assertEqual(prior + sum(row[k] for k in EFFECTS), row["fcf"])

    def test_amazon_capex_sign(self):
        row = self.panel["AMZN", 2025]
        self.assertEqual(row["capex_effect"], -48_820_000_000)
        self.assertEqual(row["fcf"], 7_695_000_000)
        self.assertAlmostEqual(row["fcf_margin_pct"], 1.07335, places=3)

    def test_loss_year_keeps_negative_cash_flow(self):
        row = self.panel["INTC", 2025]
        self.assertIsNone(row["cash_conversion"])
        self.assertLess(row["fcf_margin_pct"], 0)
