from html.parser import HTMLParser
import unittest

from analysis import analyze
from dashboard import billions, render


class ReportParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sections = []
        self.links = set()
        self.filings = []
        self.charts = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" or any(k.startswith("on") for k in attrs):
            raise ValueError("Report must work without browser scripts")
        if tag == "article":
            self.sections.append(attrs["id"])
        if tag == "svg":
            self.charts += 1
        if tag == "a":
            href = attrs["href"]
            if href.startswith("#"):
                self.links.add(href[1:])
            else:
                self.filings.append(href)


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = ReportParser()
        cls.report.feed(render(analyze()))
        cls.report.close()

    def test_all_views_reachable(self):
        self.assertEqual(self.report.sections[-1], "AMZN-2025")
        self.assertEqual(len(self.report.sections), 48)
        self.assertEqual(len(self.report.links), 48)
        self.assertEqual(self.report.links, set(self.report.sections))

    def test_one_chart_and_filing_per_view(self):
        self.assertEqual(self.report.charts, 48)
        self.assertEqual(len(set(self.report.filings)), 48)
        for url in self.report.filings:
            self.assertTrue(url.startswith("https://www.sec.gov/Archives/edgar/data/"))

    def test_display_rounds_half_up(self):
        self.assertEqual(billions(7_695_000_000), "7.70")
        self.assertEqual(billions(-4_949_000_000), "-4.95")
