"""Render a single, offline HTML file with no third-party scripts."""

import json
from analysis import REPORT, ROOT, analyze, export


def build():
    rows = analyze()
    export(rows)
    template = (ROOT / "dashboard.html").read_text()
    data = json.dumps(rows, separators=(",", ":")).replace("<", "\\u003c")
    (REPORT / "index.html").write_text(template.replace("/*DATA*/[]", data))


if __name__ == "__main__":
    build()
