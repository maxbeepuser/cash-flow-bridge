"""Build a self-contained report. Each company/year is an ordinary linked section."""

from decimal import Decimal, ROUND_HALF_UP
from html import escape
from itertools import accumulate

from analysis import EFFECTS, REPORT, ROOT, analyze, export
from filings import YEARS

COMPANIES = {
    "AAPL": "Apple", "ADBE": "Adobe", "AMZN": "Amazon", "CSCO": "Cisco",
    "GOOGL": "Alphabet", "INTC": "Intel", "META": "Meta", "MSFT": "Microsoft",
}


def billions(value):
    amount = Decimal(value) / 1_000_000_000
    return str(amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def money(value):
    return ("−" if value < 0 else "") + "$" + billions(abs(value)) + "B"


def change(value):
    if value == 0:
        return "was unchanged"
    return ("rose by " if value > 0 else "fell by ") + money(abs(value))


def link(ticker, year, label, selected=False):
    active = ' aria-current="true"' if selected else ""
    return f'<a href="#{ticker}-{year}"{active}>{label}</a>'


def waterfall(row):
    """Use cumulative balances to position each change, including negative FCF."""
    year = row["fy"]
    levels = list(accumulate((row[key] for key in EFFECTS), initial=row["prior_fcf"]))
    labels = [f"FY {year-1}", "Earnings", "SBC", "Other", "Capex", f"FY {year}"]
    low, high = min(0, *levels), max(0, *levels)

    def y(amount):
        return 221 - 178 * (amount - low) / (high - low or 1)

    parts = [f'<path d="M5 {y(0):.2f}h690" stroke="#aebcbe"/>']
    description = []
    for i, (label, start, end) in enumerate(zip(labels, [0, *levels[:-1], 0], [*levels, levels[-1]])):
        total = i in (0, 5)
        x = 19 + 114 * i
        top, bottom = sorted([y(start), y(end)])
        colour = "#193f59" if total else ("#007665" if end >= start else "#c05b31")
        number = ("+" if not total and end > start else "") + billions(end - start)
        description.append(f"{label} {number}")
        if i < 5:
            parts.append(f'<path d="M{x+76} {y(end):.2f}h38" stroke="#94a6ac" stroke-dasharray="4 3"/>')
        label_y = bottom + 20 if end < start else top - 10
        parts.append(f'<rect x="{x}" y="{top:.2f}" width="76" height="{max(1, bottom-top):.2f}" fill="{colour}"/>')
        parts.append(f'<text x="{x+38}" y="{label_y:.2f}" text-anchor="middle" class="value">{number}</text>')
        parts.append(f'<text x="{x+38}" y="271" text-anchor="middle">{label}</text>')
    title = ", ".join(description) + " in billions of dollars"
    return f'<svg viewBox="0 0 700 282" role="img" aria-label="{title}">' + "".join(parts) + "</svg>"


def metrics(row):
    ratio = row["cash_conversion"]
    stats = [
        ("Free cash flow", money(row["fcf"]), money(row["fcf_change"]) + " YoY"),
        ("FCF margin", f'{row["fcf_margin_pct"]:.2f}%', f'{row["margin_change_pp"]:+.2f} pp YoY'),
        ("Capital spending", money(row["capex"]), f'{row["capex_pct"]:.2f}% of revenue'),
        ("Cash conversion", "N/A" if ratio is None else f"{ratio:.2f}×",
         "Non-positive net income" if ratio is None else "Operating cash / net income"),
    ]
    return "".join(f'<div class="stat"><small>{k}</small><strong>{v}</strong><span>{note}</span></div>'
                   for k, v, note in stats)


def peer_row(row, selected):
    ticker = row["ticker"]
    diff = row["margin_change_pp"]
    name = link(ticker, row["fy"], COMPANIES[ticker], selected)
    amounts = "".join(f"<td>{billions(row[k])}</td>" for k in ("sales", "cfo", "capex", "fcf"))
    return f"""<tr class="{'active' if selected else ''}">
<td>{name}</td><td>{escape(row['end'])}</td>{amounts}
<td>{row['fcf_margin_pct']:.2f}%</td><td class="{'down' if diff < 0 else 'up'}">{diff:+.2f} pp</td></tr>"""


def view(row, peers):
    ticker, year = row["ticker"], row["fy"]
    years = "".join(link(ticker, y, y, year == y) for y in reversed(YEARS[1:]))
    names = "".join(link(t, year, name, t == ticker) for t, name in COMPANIES.items())
    table = "\n".join(peer_row(p, p["ticker"] == ticker) for p in peers)
    accession = escape(row["accession"])
    url = f'https://www.sec.gov/Archives/edgar/data/{int(row["cik"])}/{accession.replace("-", "")}/{accession}-index.html'
    cfo_change = row["fcf_change"] - row["capex_effect"]
    return f"""<article id="{ticker}-{year}" tabindex="-1">
<header>
<div><div class="tag">Annual filings &nbsp; / &nbsp; 2019–2025</div><h1>Free cash flow bridge</h1></div>
<nav aria-label="Fiscal year"><small>Fiscal year</small>{years}</nav>
</header>
<nav class="companies" aria-label="Company"><small>Company</small>{names}</nav>
<div class="stats">{metrics(row)}</div>
<div class="grid">
<section>
<div class="head"><h2>{COMPANIES[ticker]} · Change in free cash flow</h2><small>USD billions</small></div>
<div class="scroller">{waterfall(row)}</div>
<p class="note">Other includes working capital and all remaining adjustments to net income.
SBC is stock-based compensation.</p>
</section>
<aside><small>{ticker} &nbsp; / &nbsp; FY {year}</small>
<h2>Free cash flow {change(row['fcf_change'])}</h2>
<p>Operating cash flow {change(cfo_change)}. Cash spending on long-term assets {change(-row['capex_effect'])}.</p>
<div class="row">Operating cash flow <b>{money(row['cfo'])}</b></div>
<div class="row">Less capital spending <b>{money(row['capex'])}</b></div>
<div class="row">Free cash flow <b>{money(row['fcf'])}</b></div>
<p><a href="{url}" target="_blank" rel="noopener">10-K filed {escape(row['filed'])}</a></p></aside>
</div>
<section>
<div class="head"><h2>FY {year} · Peers by FCF margin</h2>
<span class="note">Select a company to inspect its bridge. Amounts in $bn.</span></div>
<div class="scroller"><table>
<thead><tr><th>Company</th><th>Period end</th><th>Revenue</th><th>Cash from ops</th>
<th>Capex</th><th>Free cash flow</th><th>FCF margin</th><th>YoY change¹</th></tr></thead>
<tbody>{table}</tbody></table></div>
</section>
</article>"""


def render(rows):
    views = {}
    for year in YEARS[1:]:
        peers = sorted((r for r in rows if r["fy"] == year),
                       key=lambda r: r["fcf_margin_pct"], reverse=True)
        for row in peers:
            views[row["ticker"], year] = view(row, peers)
    # The CSS shows the last article when no company/year has been selected.
    default = views.pop(("AMZN", YEARS[-1]))
    template = (ROOT / "dashboard.html").read_text(encoding="utf-8")
    return template.replace("<!-- VIEWS -->", "\n".join([*views.values(), default]))


def build():
    rows = analyze()
    export(rows)
    (REPORT / "index.html").write_text(render(rows), encoding="utf-8")


if __name__ == "__main__":
    build()
