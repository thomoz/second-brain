# 14 Crash Signals — Daily Check

What this is: 14 historical market-crash warning markers, checked daily so an early warning doesn't slip by unnoticed.

Auto-generated daily -- overwritten every run. Advisor notes only; no trade action is ever suggested here (see SOUL.md). Per-marker source: investments/my-trader/14-signals-crash-warning-handoff.md.

## Run: 2026-12-28

## Hot Company Watchlist (shared input for markers 1-4, 8, 10-13)
Dynamically recomputed every run from currently-rising GICS sectors + S&P 500 mega-cap constituents -- never hardcoded to a fixed ticker list.

| Rank | Ticker | Sector | Market Cap |
|------|--------|--------|------------|
| 1 | GOOGL | Communication Services | $3601B |
| 2 | GOOG | Communication Services | $3555B |
| 3 | AMZN | Consumer Discretionary | $2965B |
| 4 | META | Communication Services | $1884B |
| 5 | TSLA | Consumer Discretionary | $1555B |
| 6 | BRK-B | Financials | $1249B |
| 7 | LLY | Health Care | $1202B |
| 8 | WMT | Consumer Staples | $988B |
| 9 | V | Financials | $834B |
| 10 | JPM | Financials | $827B |

## Markers

| # | Marker | Status | Detail |
|---|--------|--------|--------|
| 1 | Record debt issuance, hot sector (GOOGL) | ok | GOOGL: 10 debt-prospectus filing(s) in the trailing 180d (own 730d average: 11.6/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (GOOG) | ok | GOOG: 10 debt-prospectus filing(s) in the trailing 180d (own 730d average: 11.6/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (AMZN) | ok | AMZN: 6 debt-prospectus filing(s) in the trailing 180d (own 730d average: 4.4/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (META) | flag | META: 12 debt-prospectus filing(s) in the trailing 180d (own 730d average: 4.4/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (TSLA) | ok | TSLA: 0 debt-prospectus filing(s) in the trailing 180d (own 730d average: 0.0/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (BRK-B) | ok | BRK-B: 3 debt-prospectus filing(s) in the trailing 180d (own 730d average: 3.0/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (LLY) | ok | LLY: 0 debt-prospectus filing(s) in the trailing 180d (own 730d average: 2.2/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (WMT) | flag | WMT: 6 debt-prospectus filing(s) in the trailing 180d (own 730d average: 3.0/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (V) | ok | V: 0 debt-prospectus filing(s) in the trailing 180d (own 730d average: 1.5/period) -- counts filing events, not dollar principal |
| 1 | Record debt issuance, hot sector (JPM) | flag | JPM: 10000 debt-prospectus filing(s) in the trailing 180d (own 730d average: 2465.8/period) -- counts filing events, not dollar principal |
| 2 | Debt moves off balance sheet (AMZN) | ok | AMZN: $164.9B uncommenced lease commitments (+0.0% since last filing, 10-Q filed 2026-10-30) |
| 2 | Debt moves off balance sheet (META) | ok | META: $355.7B uncommenced lease commitments (+0.0% since last filing, 10-Q filed 2026-10-22) |
| 3 | Seller finances buyer | unknown | No automatable source exists for vendor/circular-financing deals -- periodically news-scan the current hot watchlist yourself: GOOGL, GOOG, AMZN, META, TSLA, BRK-B, LLY, WMT, V, JPM |
| 4 | Capex outruns cash flow (GOOGL) | ok | GOOGL: Free Cash Flow $+73.3B, Capital Expenditure $91.4B (period ending 2025-12-31) |
| 4 | Capex outruns cash flow (GOOG) | ok | GOOG: Free Cash Flow $+73.3B, Capital Expenditure $91.4B (period ending 2025-12-31) |
| 4 | Capex outruns cash flow (AMZN) | ok | AMZN: Free Cash Flow $+7.7B, Capital Expenditure $131.8B (period ending 2025-12-31) |
| 4 | Capex outruns cash flow (META) | ok | META: Free Cash Flow $+46.1B, Capital Expenditure $69.7B (period ending 2025-12-31) |
| 4 | Capex outruns cash flow (TSLA) | ok | TSLA: Free Cash Flow $+6.2B, Capital Expenditure $8.5B (period ending 2025-12-31) |
| 4 | Capex outruns cash flow (BRK-B) | ok | BRK-B: Free Cash Flow $+25.0B, Capital Expenditure $20.9B (period ending 2025-12-31) |
| 4 | Capex outruns cash flow (LLY) | ok | LLY: Free Cash Flow $+6.0B, Capital Expenditure $10.8B (period ending 2025-12-31) |
| 4 | Capex outruns cash flow (WMT) | ok | WMT: Free Cash Flow $+14.9B, Capital Expenditure $26.6B (period ending 2026-01-31) |
| 4 | Capex outruns cash flow (V) | ok | V: Free Cash Flow $+22.1B, Capital Expenditure $1.7B (period ending 2026-09-30) |
| 4 | Capex outruns cash flow (JPM) | ok | JPM: Free Cash Flow $-147.8B, Capital Expenditure $0.0B (period ending 2025-12-31) |
| 5 | Margin debt YoY growth | ok | Margin debt $1.36T as of 2026-11-01, +12.1% YoY vs 2025-11-01 |
| 6 | Record IPO/equity issuance | ok | S-1 (intent to register): 131 filing(s) in the trailing 30d vs 256 in the same window a year ago (0.51x); 424B4 (priced IPO): 22 filing(s) in the trailing 30d vs 48 in the same window a year ago (0.46x) |
| 7 | Retail piles into leverage | flag | Equity put/call ratio 0.44 (z=-2.04 vs trailing 89d mean 0.60) -- options positioning proxy, not the video's ETF/fund-flow mechanism |
| 8 | Insider selling (GOOGL) | flag | GOOGL: $80,276,904 sold vs $0 bought, trailing 365 days |
| 8 | Insider selling (AMZN) | flag | AMZN: $449,783,666 sold vs $0 bought, trailing 365 days |
| 8 | Insider selling (META) | flag | META: $272,083,151 sold vs $0 bought, trailing 365 days |
| 8 | Insider selling (TSLA) | flag | TSLA: $73,991,121 sold vs $0 bought, trailing 365 days |
| 8 | Insider selling (BRK-B) | ok | BRK-B: $0 sold vs $500,617 bought, trailing 365 days |
| 8 | Insider selling (LLY) | flag | LLY: $15,798,026 sold vs $0 bought, trailing 365 days |
| 8 | Insider selling (WMT) | flag | WMT: $2,403,628,915 sold vs $0 bought, trailing 365 days |
| 8 | Insider selling (V) | flag | V: $116,144,341 sold vs $0 bought, trailing 365 days |
| 8 | Insider selling (JPM) | flag | JPM: $126,048,942 sold vs $0 bought, trailing 365 days |
| 8 | Insider selling (BRK-A) | flag | BRK-A: $19,972,776 sold vs $0 bought, trailing 365 days |
| 9 | The Super Bowl signal | unknown | Next Super Bowl is 2027-02-14 (49 day(s) away) -- ad-share content is not automatable, nothing to check yet |
| 10 | Most-valuable-company milestone | flag | GOOGL is the largest company in the current hot-sector watchlist ($3.60T, most recently crossed the $3.5T rung) |
| 11 | Regulators sound the alarm | ok | No new matching regulator statements this run. |
| 12 | Credit turns in the hot sector while broad market stays calm (AMZN) | unknown | AMZN: bond CUSIP 023135EA0 found, but no live or manually-entered yield reading available -- run `record-bond-yield AMZN <yield_pct>` |
| 12 | Credit turns in the hot sector while broad market stays calm (BRK-B) | unknown | BRK-B: bond CUSIP 084670EB0 found, but no live or manually-entered yield reading available -- run `record-bond-yield BRK-B <yield_pct>` |
| 12 | Credit turns in the hot sector while broad market stays calm (JPM) | unknown | JPM: bond CUSIP 46661MCB8 found, but no live or manually-entered yield reading available -- run `record-bond-yield JPM <yield_pct>` |
| 13 | Funding markets start choking | ok | CP-Treasury spread (DCPN3M-DTB3) 0.00pp (z=-1.02 vs trailing 365d) |
| 14 | High-yield credit spread streak | ok | ICE BofA US HY OAS at 3.55pp (as of 2026-12-23); 14 consecutive day(s) at/above 3.5pp (needs 21 to flag) -- WATCH: within 0.3pp of the flag threshold (WATCH) |
