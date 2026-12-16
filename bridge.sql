-- Monetary amounts stay in whole dollars until presentation.
CREATE TABLE facts (
    ticker TEXT NOT NULL,
    cik TEXT NOT NULL,
    fy INTEGER NOT NULL,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    filed TEXT NOT NULL,
    accession TEXT NOT NULL,
    metric TEXT NOT NULL CHECK (metric IN ('sales','earnings','cfo','capex','sbc')),
    concept TEXT NOT NULL,
    usd INTEGER NOT NULL CHECK (typeof(usd) = 'integer'),
    PRIMARY KEY (ticker, fy, metric)
);

CREATE VIEW annual AS
SELECT ticker, cik, fy, start, end, filed, accession,
       max(usd) FILTER (WHERE metric = 'sales') AS sales,
       max(usd) FILTER (WHERE metric = 'earnings') AS earnings,
       max(usd) FILTER (WHERE metric = 'cfo') AS cfo,
       max(usd) FILTER (WHERE metric = 'capex') AS capex,
       max(usd) FILTER (WHERE metric = 'sbc') AS sbc
FROM facts
GROUP BY ticker, cik, fy, start, end, filed, accession;

CREATE VIEW cash_flows AS
SELECT *,
       cfo - capex AS fcf,
       cfo - earnings - sbc AS other_adjustments,
       100.0 * (cfo - capex) / sales AS fcf_margin_pct,
       100.0 * capex / sales AS capex_pct,
       CASE WHEN earnings > 0 THEN 1.0 * cfo / earnings END AS cash_conversion
FROM annual;

-- Capex is reported as a positive outlay. More spending reduces free cash flow.
CREATE VIEW bridge AS
SELECT *,
       lag(fcf) OVER w AS prior_fcf,
       earnings - lag(earnings) OVER w AS earnings_effect,
       sbc - lag(sbc) OVER w AS sbc_effect,
       other_adjustments - lag(other_adjustments) OVER w AS other_effect,
       lag(capex) OVER w - capex AS capex_effect,
       fcf - lag(fcf) OVER w AS fcf_change,
       fcf_margin_pct - lag(fcf_margin_pct) OVER w AS margin_change_pp
FROM cash_flows
WINDOW w AS (PARTITION BY ticker ORDER BY fy);
