"""Path constants and thresholds for the my-trader assessment engine."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from scripts.config import DB_PATH  # noqa: F401  (re-exported for mytrader callers)

MY_TRADER_DIR = Path(__file__).resolve().parent.parent  # mytrader -> my-trader
HOLDINGS_MD_PATH = MY_TRADER_DIR / "holdings.md"
WATCHLIST_MD_PATH = MY_TRADER_DIR / "watchlist.md"
MONITOR_REPORT_PATH = MY_TRADER_DIR / "my-trader-report.md"
PENDING_CANDIDATES_MD_PATH = MY_TRADER_DIR / "synced-candidates-pending-review.md"

AI_POSTCRASH_BUCKET = "ai_postcrash"  # watchlist bucket for major AI-boom names
                                       # (chip/foundry monopoly, hyperscaler platform
                                       # dominance) deliberately not bought at current
                                       # AI-bubble valuations — revisit if/when the
                                       # sector corrects. Rendered as its own section
                                       # in watchlist.md by snapshot.py.

CRASH_DISCOUNT_BUCKET = "4"  # Bucket 4, added 2026-07-25: great, durable companies
                              # (KO, BRK-B, TSLA, UBER) Shaun wants to buy at a
                              # crash-discount price rather than today's price — not
                              # timed around a specific bubble like ai_postcrash, and
                              # not a sell-after-recovery trade like Bucket 2. Once
                              # actually bought, migrates to Bucket 1. Rendered as its
                              # own section in watchlist.md by snapshot.py.

TAX_COMPLEX_BUCKET = "tax_complex"  # watchlist bucket for tickers Shaun has decided
                                     # to avoid outright because they issue a K-1 or
                                     # other complex tax form (commodity-pool ETFs,
                                     # MLPs) rather than a normal 1099 — a standing
                                     # do-not-buy reminder, not a candidate under
                                     # reconsideration like ai_postcrash. Rendered as
                                     # its own section in watchlist.md by snapshot.py.

SUPER_HOT_WATCH_GROUP = "Super Hot!"  # a `watchlist-watch --group` name (Shaun
    # 2026-09-26), not a bucket — same "still appears in its normal bucket table
    # too" mechanism as any other named watch group (e.g. "Alternative Energy
    # Transport"), just rendered by snapshot.py above the plain "Keep an eye on"
    # block instead of alphabetically among the other groups, since these are the
    # names Shaun wants to see first.

BUCKET4_ATEAM_WATCH_GROUP = "Bucket 4 A-Team"  # a `watchlist-watch --group` name
    # (Shaun 2026-10-10), same duplicate-into-a-themed-sub-block mechanism as
    # Super Hot!/Alternative Energy Transport, but rendered directly above the
    # Bucket 4 — Crash Discount Buys table (not with the other top-of-file groups)
    # since it's Shaun's curated subset of Bucket 4 names expected to bounce back
    # hardest off a bear-market bottom, not a general cross-bucket watch list.

# Bucket code -> plain-English framing, added 2026-08-13 for monitor.py's Holdings
# report (Shaun rated the report 35/100 for trader decision-usefulness -- a raw
# bucket code like "1" doesn't tell you a -20% dip is expected/acceptable there,
# vs the same move on a Bucket 2 tactical position). Buckets 3a/3b are gold's own
# core/tactical split (tool-preplan.md's "Bucket 3" section); "unassigned" is a
# plain watchlist-style holding with no strategic category yet (see
# feedback_watchlist_bucket_terminology memory: say "on the Watchlist", not
# "bucket unassigned", when talking to Shaun -- this label is for report text,
# not conversational framing).
BUCKET_LABELS = {
    "1": "Long-term hold — never timed, dips are expected and not a reason to act alone",
    "2": "Crash-trade tactical — bought for a crash trade, sold after recovery",
    "3a": "Gold core — permanent ballast position, never timed",
    "3b": "Gold tactical — timed sleeve, evaluate against your entry thesis",
    CRASH_DISCOUNT_BUCKET: "Crash-discount buy — watching to add more at a crash-driven discount",
    AI_POSTCRASH_BUCKET: "Post-Crash AI Watch — deliberately not buying at today's valuation",
    TAX_COMPLEX_BUCKET: "Avoid — complex tax form (K-1 etc.), not a normal 1099",
    "unassigned": "No strategic bucket assigned yet",
}

BERKSHIRE_HOLDINGS: frozenset[str] = frozenset({
    # Manually maintained — update periodically from Berkshire's 13F filings
    # (quiverquant.com/insiders/berkshire-hathaway or cnbc.com/berkshire-hathaway-portfolio).
    # Last updated: 2026-07-19 (empty — populate before first real Find run).
})

SECTOR_FLASHPOINTS: dict[str, str] = {
    "Energy": "Strait of Hormuz / Middle East conflict — ~20M bbl/day transit risk",
    "Semiconductors": "Taiwan/China export-control risk (TSMC, ASML supply chain)",
}

DIVIDEND_CUT_THRESHOLD_PCT = -5.0  # TTM vs prior-12mo decline beyond this = "cut"
PE_RICH_THRESHOLD = 35.0
PE_CHEAP_THRESHOLD = 12.0
DEBT_TO_EQUITY_FLAG = 150.0
CURRENT_RATIO_FLAG = 1.0

# checks/scale.py display anchors, added 2026-08-03 -- the "good" end of the 0-10
# scale hint shown next to debt/equity and current ratio. Not new signals/verdicts
# (DEBT_TO_EQUITY_FLAG/CURRENT_RATIO_FLAG above are unchanged and still the only
# flag-trigger logic) -- just the other end of the display range.
DEBT_TO_EQUITY_IDEAL = 0.0  # debt-free is the top of the scale
CURRENT_RATIO_HEALTHY = 2.0  # conventional "2:1 is healthy" liquidity rule of thumb
                               # (same class of citation as HOUSING_P2I_FLAG_RATIO's
                               # "~2.5-3x considered affordable by convention" below)
SECTOR_CONCENTRATION_FLAG_PCT = 25.0  # candidate's sector as % of holdings mkt value
ROE_FLAG_THRESHOLD_PCT = 5.0  # balance_sheet.py's fallback proxy when debt/equity and
                                # current ratio are both unavailable (common for banks/
                                # financials) — flag if return on equity is weak.

# checks/going_concern.py -- 12 months is not invented, it's the standard auditor
# "going concern" look-forward horizon (ASC 205-40 / ISA 570: substantial-doubt
# assessment covers the next twelve months). COMFORTABLE_MONTHS is only the scale.py
# display anchor (same pattern as DEBT_TO_EQUITY_IDEAL/CURRENT_RATIO_HEALTHY above).
GOING_CONCERN_RUNWAY_FLAG_MONTHS = 12.0
GOING_CONCERN_RUNWAY_COMFORTABLE_MONTHS = 24.0  # two years -- comfortably clear of the one-year audit horizon

# checks/opportunity.py — confirmed 2026-07-19: Monitor was only ever surfacing risk
# warnings, never "this looks worth a look" positive signals. Rebuilt 2026-07-19, same
# day, after Shaun called out the first version's arbitrary thresholds ("research a
# bunch of tests and mental models that expert and successful traders use") — every
# threshold below is the ACTUAL stated criterion from the matching
# investments/briefs-finance/principles/*.md file, not invented. PE_CHEAP_THRESHOLD
# (above) is reused as Graham's fallback leg when P/B is unavailable.
OPPORTUNITY_GRAHAM_NUMBER_MAX = 22.5  # graham.md: "combined P/E x P/B < 22.5" — the
                                        # actual Graham Number formula from The
                                        # Intelligent Investor, not an arbitrary cutoff.
OPPORTUNITY_MIN_PLAUSIBLE_PB = 0.1  # yfinance's priceToBook is unreliable for
                                      # dual-share-class companies (verified against
                                      # BRK-B: book value from the wrong share class
                                      # produced P/B=0.00097) — treat anything below
                                      # this floor as bad data, not a real signal.
OPPORTUNITY_PEG_MAX = 1.0  # lynch.md: "PEG ratio... PEG < 1 is attractive."
OPPORTUNITY_ROE_MIN_PCT = 15.0  # buffett.md: "High return on equity (15%+
                                  # consistently)"; smith.md: "ROCE consistently above
                                  # 15%" — same number, independently stated twice.
OPPORTUNITY_DIP_FLAG_PCT = 10.0  # marks.md/neilson.md: contrarian "unloved... out of
                                   # favour" / "discount... for non-structural
                                   # reasons" — magnitude is still a best-guess
                                   # starting point (the principle files don't state a
                                   # specific %), but the direction and "no other
                                   # active flags" gate are the sourced part.
OPPORTUNITY_SCORE_FLAG = 70  # Briefs Finance likelihood score at/above this = high
                               # conviction, best-guess starting point (0-100 scale).

# Phase C — macro monitoring indicators (tool-preplan.md "Monitoring Indicators",
# confirmed 2026-07-19). Thresholds below are best-guess defaults set during planning
# without live data access — sanity-check against real fetched values at Task 5.4's
# manual validation step and tune if obviously wrong, same as PE_RICH_THRESHOLD etc.
# above were always understood to be starting points, not final.
MOVE_INDEX_TICKER = "^MOVE"  # ICE BofA MOVE Index — confirm this resolves via
                              # yfinance at Task 2.1's validation step; if it doesn't,
                              # check_move_index() must still degrade to "unknown"
                              # gracefully rather than blocking the rest of Phase C.
MOVE_INDEX_FLAG_LEVEL = 140.0  # tool-preplan.md notes MOVE was "confirmed low as of
                                 # early 2026 (lowest since 2021)" — no crisis-level
                                 # reading to calibrate against during planning.

FRED_MEDIAN_HOME_PRICE_SERIES = "MSPUS"
FRED_MEDIAN_HOUSEHOLD_INCOME_SERIES = "MEHOINUSA672N"
HOUSING_P2I_FLAG_RATIO = 5.0  # tool-preplan.md: ratio "~5x" currently vs "~2.5-3x
                                # considered affordable by convention" (fact-checked
                                # 2026-07-18) — flag at the current stretched level.

FRED_CONSUMER_SENTIMENT_SERIES = "UMCSENT"
CONSUMER_SENTIMENT_FLAG_LEVEL = 50.0  # tool-preplan.md: record low 44.8 (May 2026),
                                        # recovered to 49.5 (Jun 2026) — set just above
                                        # the recovered reading so a re-decline back
                                        # toward the record low would flag.

FRED_YIELD_CURVE_SERIES = "T10Y2Y"       # matches briefs-finance's own
FRED_RECESSION_PROB_SERIES = "RECPROUSM156N"  # FRED_SERIES values — see module
                                                # docstring in macro_indicators.py for
                                                # why these are duplicated, not imported.
FRED_2Y_TREASURY_SERIES = "DGS2"
FRED_10Y_TREASURY_SERIES = "DGS10"
RECESSION_PROB_FLAG_PCT = 20.0  # tool-preplan.md: NY Fed model "~25-30% 12-month
                                  # recession probability as of mid-2026" — flag below
                                  # that observed level so Monitor already flags today.
STEEPENER_LOOKBACK_DAYS = 90  # window for comparing short/long-end direction to
                                # classify bull vs. bear steepening.

# Added 2026-07-30 -- not part of tool-preplan.md's original 5-indicator Phase C list,
# added on request as a market-implied (forward-looking) complement to the
# already-tracked recession_prob/yield_curve signals, which are backward/coincident.
FRED_BREAKEVEN_10Y_SERIES = "T10YIE"
FRED_BREAKEVEN_5Y5Y_FORWARD_SERIES = "T5YIFR"  # Fed's own preferred longer-run
                                                 # inflation-expectations gauge --
                                                 # strips out near-term noise the 10Y
                                                 # breakeven still carries.
INFLATION_EXPECTATION_FLAG_PCT = 3.0  # live 2026-07-29 reading: 5Y5Y forward 2.28%,
                                        # 10Y breakeven 2.26% -- both still anchored
                                        # close to the Fed's 2% target despite CPI
                                        # running at 4.2% (investment-strategy.md),
                                        # meaning the bond market currently reads the
                                        # inflation shock as transitory, not structural.
                                        # Flag set with headroom above today's level so
                                        # a genuine de-anchoring move would trigger it.

# Added 2026-07-30 -- investment-strategy.md's "credit stress" job (alongside
# valuation and recession-onset), previously flagged as a legitimate but
# unimplemented indicator ("High-yield credit spread (OAS)... a counter-check
# against the valuation metrics").
FRED_HY_OAS_SERIES = "BAMLH0A0HYM2"  # ICE BofA US High Yield Index OAS
CREDIT_SPREAD_FLAG_PCT = 5.0  # live 2026-07-28 reading: 2.84pp -- historically tight,
                                # no stress priced in. >=5pp is a widely-cited "credit
                                # markets pricing real stress" level (2008 peaked
                                # ~20pp, COVID ~11pp), so this flags well before
                                # crisis-level, not at it.

FRED_YIELD_CURVE_3M10Y_SERIES = "T10Y3M"  # the Fed's own preferred yield-curve
                                             # inversion metric (vs. the 2s10s already
                                             # tracked above) -- folded into
                                             # check_recession_signal() as an
                                             # additional data point/flag trigger
                                             # rather than a separate check, matching
                                             # how the bull/bear steepener refinement
                                             # was folded into that same check.

# Added 2026-07-30 -- FRED's own AU CPI series (AUSCPIALLQINMEI, via OECD relay) was
# found 18+ months stale, so this reads directly from the ABS's own published
# spreadsheet instead (see mytrader/abs_cpi.py). RBA_TARGET_BAND_* is the Reserve
# Bank of Australia's official inflation target -- live 2026-07-30 reading (June
# 2026 data): 3.8% YoY, already outside/above the band.
RBA_TARGET_BAND_LOW_PCT = 2.0
RBA_TARGET_BAND_HIGH_PCT = 3.0

# Added 2026-07-30 -- US CPI YoY via FRED's own units="pc1" (percent change from
# year ago) transform on the raw CPIAUCSL index, avoiding a second manual lookback
# query. The Fed's target is a single 2% point (not an official band like the RBA's),
# so this uses a commonly-cited +/-1pp tolerance range as a reasonable "comfortable"
# band -- live 2026-07-30 reading (June 2026 data): 3.46% YoY, already above it.
FRED_US_CPI_SERIES = "CPIAUCSL"
US_CPI_TARGET_BAND_LOW_PCT = 1.0
US_CPI_TARGET_BAND_HIGH_PCT = 3.0

# Added 2026-07-30 -- UK CPI YoY read directly from the ONS (mytrader/ons_cpi.py),
# same realized/backward-looking job as us_cpi/australia_cpi. BoE's target is a
# single 2% point (like the Fed's, not an official band like the RBA's) -- same
# +/-1pp tolerance approximation. Live 2026-07-30 reading (June 2026 data): 2.6%
# YoY, within this band (unlike AU/US currently).
UK_CPI_TARGET_BAND_LOW_PCT = 1.0
UK_CPI_TARGET_BAND_HIGH_PCT = 3.0

# Added 2026-08-03 -- SEC EDGAR filing reads for principles_fit's thesis (see
# .agent/plans/sec-filings-principles-fit.md). SEC_USER_AGENT is a legally-required
# descriptive header per SEC's fair-access policy -- confirmed with Shaun, do not
# change without asking (a generic/missing User-Agent can get the IP rate-limited).
SEC_USER_AGENT = "Shaun Thomson thomoz@outlook.com"
SEC_CIK_MAP_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_SUBMISSIONS_URL_TEMPLATE = "https://data.sec.gov/submissions/CIK{cik_padded}.json"
SEC_ARCHIVES_URL_TEMPLATE = (
    "https://www.sec.gov/Archives/edgar/data/{cik}/{accession_no_dashes}/{document}"
)
SEC_ARCHIVES_DIR_URL_TEMPLATE = (
    "https://www.sec.gov/Archives/edgar/data/{cik}/{accession_no_dashes}/index.json"
)  # filing-directory listing -- lets a parser find the raw .xml when primaryDocument
   # points at a rendered xslF345X03/*.htm wrapper (added 2026-09-07 for the
   # superinvestor-filings scanner's Form 3/4/5 + 13D/G parse).
SEC_CIK_MAP_REFRESH_DAYS = 30  # bulk ticker->CIK file changes rarely; a brand-new
                                 # IPO not yet in a <30-day-old cache is a known,
                                 # accepted gap -- not solved in v1, see SKILL.md.
SEC_FILING_TYPES = ("10-K", "10-Q", "DEF 14A")
SEC_REQUEST_DELAY_SECONDS = 0.2  # small courtesy delay between the handful of
                                    # sequential SEC requests one Find call can make
                                    # (index + up to 3 documents) -- well under SEC's
                                    # stated ~10 req/sec limit, defensive only.
SEC_FILING_SUMMARY_MODEL = "sonnet"  # LOCKED IN 2026-08-03 after a real side-by-side
                                        # comparison against "haiku" on KO's real 10-K
                                        # (resolved at test time, via the active Codex
                                        # backend, to gpt-5.4 vs gpt-5.4-mini -- see
                                        # sdk_compat's model-agnostic architecture rule).
                                        # Both tiers produced accurate, well-organized
                                        # summaries; sonnet's additionally closed with an
                                        # explicit synthesized investment-thesis paragraph
                                        # haiku's did not, which matters since this
                                        # summary feeds 9 downstream principle-grading
                                        # calls -- kept as the default on that margin.
SEC_MAX_SECTION_CHARS = 6000  # per-section cap fed into the summarization prompt --
                                 # mirrors scripts/score.py's own
                                 # file_content[:3000] truncation pattern for the same
                                 # "don't blow the prompt budget" reason.
SEC_MAX_RAW_DOCUMENT_BYTES = 10_000_000  # guard against a mislinked huge document;
                                            # a 10-K/10-Q/DEF14A primary document is
                                            # never legitimately this large.

# Added 2026-08-03 -- ASX Market Announcements reads for principles_fit's thesis (see
# .agent/plans/asx-announcements-principles-fit.md), the ASX-listed sibling of the
# SEC_* block above. ASX_USER_AGENT deliberately differs in kind from SEC_USER_AGENT:
# SEC's is a descriptive contact-email UA required by SEC's fair-access policy; ASX's
# access path runs through an Incapsula/Imperva WAF on the interstitial page (see
# .agent/plans/completed/asx-market-announcements-handoff.md), so a real browser UA is
# used there instead to avoid tripping bot detection -- not a fair-access header, a
# WAF-compatibility one.
ASX_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
ASX_ANNOUNCEMENTS_LIST_URL_TEMPLATE = (
    "https://www.asx.com.au/asx/v2/statistics/announcements.do"
    "?by=asxCode&asxCode={code}&timeframe=Y&year={year}"
)  # confirmed live 2026-08-03 against real BXB/WES data, see the handoff above.
ASX_ANNOUNCEMENT_INTERSTITIAL_URL_TEMPLATE = (
    "https://www.asx.com.au/asx/v2/statistics/displayAnnouncement.do?display=pdf&idsId={ids_id}"
)  # confirmed live 2026-08-03 -- the click-through legal interstitial whose HTML
   # embeds the real PDF URL in a hidden `pdfURL` form field, see the handoff above.
ASX_ANNOUNCEMENT_TYPES: dict[str, tuple[str, ...]] = {
    "Annual Report": ("annual report", "full year statutory accounts", "full-year statutory accounts"),
    "Half-Year Report": (
        "half year accounts", "half-year accounts", "half yearly report",
        "half year report", "half-year report", "appendix 4d",
    ),
}  # VALIDATED live 2026-08-03 against real BXB/WES announcement titles (Task 4.3) --
   # the originally-guessed "annual report"/"half year report" substrings alone missed
   # real filer wording: BXB's half-year financial statements are titled literally
   # "Half Year Accounts" (no "report"/"half-year" wording at all), and BXB's annual
   # equivalent is titled "Full Year Statutory Accounts" (no literal "annual report"
   # anywhere). WES uses more SEC-DEF14A-like conventional wording ("2025 Annual
   # Report (including Appendix 4E)", "2026 Half-year Report incorporating Appendix
   # 4D") so its original guesses matched fine. Deliberately does NOT match "annual
   # general meeting" / "full-year result presentation" / "full-year media release"
   # titles (also real, confirmed present) -- those are meeting notices and investor
   # decks, not the primary disclosure document this feature wants.
ASX_REQUEST_DELAY_SECONDS = 0.2  # mirrors SEC_REQUEST_DELAY_SECONDS; the WAF caution
                                    # above makes this more important here, not less.
ASX_ANNOUNCEMENT_SUMMARY_MODEL = "sonnet"  # reuses SEC_FILING_SUMMARY_MODEL's
                                              # already-locked-in tier as a starting
                                              # default, not a fresh evaluation -- PDF
                                              # text is noisier than SEC's clean HTML,
                                              # revisit after seeing real ASX-PDF-
                                              # derived summary quality.
ASX_MAX_SECTION_CHARS = 6000  # mirrors SEC_MAX_SECTION_CHARS.
ASX_MAX_RAW_PDF_BYTES = 20_000_000  # NOTE: intentionally 2x SEC_MAX_RAW_DOCUMENT_BYTES
                                       # -- confirmed live 2026-08-03: WES's real 2025
                                       # Annual Report PDF is 13.9MB and BXB's real
                                       # Full Year Statutory Accounts PDF is 10.3MB,
                                       # both of which SEC's 10MB-equivalent guard
                                       # would have rejected as "mislinked huge
                                       # document" -- ASX annual reports routinely run
                                       # much larger than SEC's clean HTML filings.
# Added 2026-08-04 -- ETF-specific criteria (checks/etf_mechanics.py), built after the
# XMET (Betashares Energy Transition Metals ETF) bug showed the tool was grading funds
# against principles_fit's 9 stock-picking frameworks (Buffett/Graham/etc.), which
# grade individual operating businesses and don't apply to a diversified fund -- IVV
# and SPY had already independently landed ~35/100 there despite being exactly what
# they're supposed to be. These two thresholds are NOT sourced from
# investments/briefs-finance's principle files (those don't cover funds at all) --
# they're industry rules-of-thumb, same class of best-guess default as
# OPPORTUNITY_DIP_FLAG_PCT, confirmed with Shaun 2026-08-04.
ETF_AUM_FLAG_USD = 50_000_000.0  # widely-cited rule of thumb (ETF.com/Morningstar-
                                    # style coverage): funds below this level are
                                    # economically marginal for the issuer to keep
                                    # running -- real closure/delisting risk. Verified
                                    # this field (yfinance's totalAssets) populates for
                                    # both US- and AU-domiciled ETFs (XMET $129M,
                                    # PMGOLD $2.4B, IVV $888B all read live 2026-08-04).
ETF_AUM_HEALTHY_USD = 500_000_000.0  # 0-10 scale's "excellent" anchor -- 10x the flag
                                        # threshold, comfortably inside established-
                                        # liquid-fund territory. An anchor point for
                                        # format_scale's display range, not itself a
                                        # flag trigger -- same class as
                                        # DEBT_TO_EQUITY_IDEAL/CURRENT_RATIO_HEALTHY.
ETF_EXPENSE_RATIO_FLAG_PCT = 1.0  # Core index funds (IVV/VOO/SPY) run 0.03-0.09%;
                                     # actively-managed/thematic ETFs routinely run
                                     # 0.5-1.5%+, so 1.00%+ is a widely-cited "getting
                                     # expensive" line for a fund. yfinance's
                                     # netExpenseRatio is consistently unpopulated for
                                     # AU-domiciled ETFs (confirmed live against XMET/
                                     # PMGOLD/IXI.AX, all None) -- degrades to unknown
                                     # for those, same graceful-degradation pattern as
                                     # the FRED-backed macro checks.
ETF_EXPENSE_RATIO_CHEAP_PCT = 0.20  # matches real core index-fund pricing (IVV 0.03%
                                       # confirmed live).

# Added 2026-08-05 -- news/event search (checks/news_events.py), covering live
# catalysts fundamentals-only checks structurally can't see (M&A offers, lawsuits,
# credit downgrades, leadership turnover, short-seller reports). Confirmed live
# against ZIM: yfinance's own news feed (already fetched into TickerData.news,
# previously unused by any check) carried none of ZIM's live Hapag-Lloyd takeover
# story -- its 10 most recent items were generic Zacks-style market recaps -- but a
# single web search surfaced it immediately, including a live rival counter-bid
# neither yfinance nor a stale third-party video had. Runs via sdk_compat with
# allowed_tools=["WebSearch"] -- under the active Codex backend (confirmed live:
# sdk_compat.BACKEND == "codex") this uses Codex CLI's own tools.web_search flag,
# flat-rate on the ChatGPT subscription, not a separate paid search API.
NEWS_EVENTS_SUMMARY_MODEL = "sonnet"  # same Claude-shaped tier alias as
                                          # SEC_FILING_SUMMARY_MODEL/
                                          # ASX_ANNOUNCEMENT_SUMMARY_MODEL.
NEWS_EVENTS_CACHE_HOURS = 20.0  # short, time-based TTL -- unlike sec_filing_cache/
                                   # asx_announcement_cache (invalidated on a new
                                   # accession/announcement id), news has no version
                                   # identifier to key off, so this is roughly "once
                                   # per day" rather than "until something changes".

ASX_HEADING_CANDIDATES = (
    "operating and financial review",
    "review of operations",
    "risk management",
    "directors report",  # apostrophe deliberately omitted -- see
                           # _normalize_for_heading_search in asx_announcements.py.
)  # VALIDATED live 2026-08-03 against real fetched BXB Half-Year Accounts and WES
   # Annual Report PDFs (Task 4.3), replacing the originally-guessed
   # "principal risks"/"directors' report" list, which had two real, confirmed
   # problems: (1) "principal risks"/"key risks" appear ZERO times in either real
   # document -- not a real ASX heading convention, at least not for these filers;
   # (2) "directors' report" with a literal straight/curly apostrophe fails to match
   # real extracted text because pdfplumber renders the filer's typographic
   # apostrophe as a mangled replacement character in practice (confirmed: BXB's
   # real "Directors' Report" running header extracts as "Directors� Report"-
   # shaped text) -- apostrophe-bearing candidates must have the apostrophe stripped
   # before matching, both from the candidate and the extracted text.

# Added 2026-08-07 -- Phase 1 gold-tracking macro indicators (see
# .agent/plans/gold-tracker-handoff.md and gold-tracker-phase1-indicators.md). Shaun
# holds gold via PMGOLD (ASX, bucket 3a, holdings.md) and recently added to the
# position. Thresholds below are best-guess defaults, not sourced from a specific
# stated criterion the way OPPORTUNITY_* thresholds are -- ship, then tune against
# real monitor-report.md readings (resolved 2026-08-07, same discipline as
# ETF_AUM_FLAG_USD above).
FRED_REAL_YIELD_10Y_SERIES = "DFII10"  # 10Y TIPS yield -- opportunity cost of
                                          # holding non-yielding gold; single most
                                          # important gold driver per handoff research.
REAL_YIELD_FLAG_NEGATIVE_PCT = 0.0  # flag when real yields go negative (bullish
                                       # catalyst for gold).
REAL_YIELD_FLAG_HIGH_PCT = 2.0  # flag when real yields climb above this (historically
                                   # pressures gold hard) -- two-sided band.

FRED_USD_INDEX_SERIES = "DTWEXBGS"  # Nominal Broad U.S. Dollar Index -- FRED over
                                       # yfinance DX-Y.NYB, resolved 2026-08-07 (keeps
                                       # this module's FRED-first pattern).
DXY_LOOKBACK_DAYS = 30  # compare today's DXY to ~30 days prior -- same
                          # today/prior lookback shape as STEEPENER_LOOKBACK_DAYS.
DXY_FLAG_MOVE_PCT = 3.0  # flag on a >3% move over the lookback window, not an
                           # absolute level (DXY doesn't have a natural "high/low"
                           # the way a bounded ratio does).

GOLD_FUTURES_TICKER = "GC=F"  # confirmed live 2026-08-07 via yfinance.
GOLD_MA_SHORT_DAYS = 50
GOLD_MA_LONG_DAYS = 200
GOLD_MA_HISTORY_LOOKBACK_DAYS = 500  # calendar days of history to fetch -- must
                                        # comfortably exceed GOLD_MA_LONG_DAYS
                                        # trading days plus enough trailing window
                                        # to find the most recent price/200DMA cross
                                        # (confirmed live 2026-08-07: last cross was
                                        # ~2 months before that date).
PMGOLD_YFINANCE_TICKER = "PMGOLD.AX"  # Shaun's actual holding (bucket 3a,
                                         # holdings.md) -- AUD-denominated, shown
                                         # alongside the USD futures series per the
                                         # 2026-08-07 "track both" decision.

SILVER_FUTURES_TICKER = "SI=F"
GOLD_SILVER_RATIO_FLAG_HIGH = 80.0  # commonly-cited historical-extreme high.
GOLD_SILVER_RATIO_FLAG_LOW = 50.0  # commonly-cited historical-extreme low.

VIX_TICKER = "^VIX"
VIX_FLAG_LEVEL = 30.0  # widely-cited crisis-adjacent level.

# Added 2026-08-07 -- Gold Outlook (technicals + historical backtest), see
# .agent/plans/gold-tracker-phase2-outlook.md. GOLD_TA_* are standard,
# widely-cited technical-analysis conventions (RSI 14/70/30, MACD 12/26/9, etc.
# -- textbook defaults). GOLD_BACKTEST_* are this plan's own methodology
# choices -- best-guess defaults, ship and revisit.

GOLD_TA_MA_FAST_DAYS = 20  # short-term trend leg; GOLD_MA_SHORT_DAYS (50) /
                             # GOLD_MA_LONG_DAYS (200) above are reused as-is.
GOLD_TA_RSI_PERIOD_DAYS = 14  # textbook default (Wilder's original).
GOLD_TA_RSI_OVERBOUGHT = 70.0
GOLD_TA_RSI_OVERSOLD = 30.0
GOLD_TA_RSI_BULLISH_ABOVE = 55.0  # "elevated" state boundary for the
                                     # state-conditioned backtest -- a healthy-
                                     # momentum zone short of overbought, not the
                                     # same threshold as GOLD_TA_RSI_OVERBOUGHT
                                     # (70), which flags exhaustion instead.
GOLD_TA_RSI_BEARISH_BELOW = 45.0  # "depressed" state boundary, same idea
                                     # mirrored below the midline. The 45-55 band
                                     # itself is the excluded "neutral" state --
                                     # not backtested, same treatment as
                                     # gold_silver_ratio's un-flagged middle range.
GOLD_TA_MACD_FAST_DAYS = 12  # textbook default.
GOLD_TA_MACD_SLOW_DAYS = 26
GOLD_TA_MACD_SIGNAL_DAYS = 9
GOLD_TA_STOCH_PERIOD_DAYS = 14  # textbook default.
GOLD_TA_STOCH_SMOOTHING_DAYS = 3
GOLD_TA_STOCH_OVERBOUGHT = 80.0
GOLD_TA_STOCH_OVERSOLD = 20.0
GOLD_TA_ATR_PERIOD_DAYS = 14  # textbook default (Wilder's original).
GOLD_TA_BOLLINGER_PERIOD_DAYS = 20  # textbook default.
GOLD_TA_BOLLINGER_STD_MULTIPLIER = 2.0
GOLD_TA_LEVEL_LOOKBACK_DAYS = 20  # trading days (~1 month) for the recent
                                     # swing high/low support/resistance proxy.
GOLD_TA_VOLUME_AVG_DAYS = 20

# Chart Setup Score (0-100) -- added 2026-09-26 for goat.insider_scan, then
# shared with superinvestor_filings the same day (Shaun: "can we connect this
# score part of the tool to the super-investor-filings-report"). Lives in
# mytrader, not goat, because superinvestor_filings already depends on
# my-trader but not on goat -- see mytrader/chart_setup_score.py for the
# scoring logic itself and its docstring for the full "why a score, and why
# these specific boundaries" rationale (explicitly overrides the
# OPPORTUNITY_*-style "no invented thresholds" precedent, at Shaun's own
# request, on condition every boundary stays traceable and shown, not a black
# box). RSI scoring reuses GOLD_TA_RSI_* above verbatim rather than new
# thresholds.
CHART_SETUP_TREND_MA_WINDOWS: tuple[int, ...] = (50, 150, 200)  # same trio as
    # checks/technical_levels.py's own _WINDOWS.
CHART_SETUP_LOOKBACK_DAYS = 500  # calendar days -- comfortably covers a
    # 200-trading-day MA plus a slope-comparison buffer, including holiday/
    # weekend gaps (same margin goat.config's GOAT_DMA_BREAKOUT_HISTORY_
    # LOOKBACK_DAYS budgets for the same reason).
CHART_SETUP_SLOPE_LOOKBACK_DAYS = 5  # today vs. N trading days ago, for
    # judging whether a moving average is rising -- same idiom goat's
    # sector_rotation.py/dma_breakout_scan.py already use for their own MA
    # slope checks (GOAT_SECTOR_SLOPE_LOOKBACK_DAYS).
CHART_SETUP_RANGE_LOOKBACK_DAYS = 90  # trailing window used to judge where a
    # trade-day close sat in its own range (bought a dip vs. chased a high).
CHART_SETUP_SCORE_TREND_MAX = 40  # trend confirmation vs the 150/200-day MAs
    # (Weinstein Stage Analysis' Stage 2, already referenced elsewhere in this
    # codebase's ETPMAG exit rule) -- weighted highest since it was the single
    # biggest factor in the THM walkthrough that prompted this feature.
CHART_SETUP_SCORE_ENTRY_MAX = 25  # did the trade land in the bottom third of
    # its own trailing CHART_SETUP_RANGE_LOOKBACK_DAYS range (bought weakness)
    # or the top third (chased strength) -- second-biggest factor in that
    # walkthrough.
CHART_SETUP_SCORE_MOMENTUM_MAX = 20  # RSI(14) right now, against GOLD_TA_RSI_*.
CHART_SETUP_SCORE_EXTENSION_MAX = 15  # chase-risk read: how far price has
    # already run above its nearest long-term MA.
CHART_SETUP_EXTENSION_TIERS: list[tuple[float, int]] = [
    (10.0, CHART_SETUP_SCORE_EXTENSION_MAX), (25.0, 8),
]  # (max_pct_above_nearest_long_term_MA, points) -- below 10% above is "still
    # near the breakout level", 10-25% is "getting extended", past that is 0.

GOLD_BACKTEST_HISTORY_START = date(2000, 1, 1)  # comfortably before every
                                     # signal's earliest data (GC=F/SI=F
                                     # 2000-08-30, VIX 1990-01-02, DFII10
                                     # 2003-01-02, DTWEXBGS 2006-01-02).
GOLD_BACKTEST_TRAIN_VALIDATION_SPLIT_DATE = date(2018, 1, 1)  # fixed calendar
                                     # date -- only occurrences/states on/after
                                     # this date are ever reported.
GOLD_BACKTEST_FORWARD_HORIZONS_TRADING_DAYS = (1, 5)  # 1 trading day ~=
                                     # today/tomorrow, 5 trading days ~= this
                                     # week. Used by BOTH backtest methodologies
                                     # -- the 5 macro-signal episodes are cheap
                                     # to re-check at these short horizons too
                                     # (N is bounded by episode count either way,
                                     # not by horizon), and the 6 technical
                                     # indicator states are the whole reason
                                     # these horizons exist.
GOLD_BACKTEST_FORWARD_HORIZONS_MONTHS = (1, 3, 6, 12, 24)  # macro-signal
                                     # episodes only (see NOTES for why
                                     # technical-indicator states stop at 1
                                     # month) -- 3/6/12/24 matches briefs-
                                     # finance's own stock backtest + a 24m leg
                                     # for gold's longer cycles; 1m is this
                                     # plan's own addition for "this month".
GOLD_BACKTEST_MIN_EPISODE_GAP_DAYS = 60  # calendar days -- collapses
                                     # threshold-hugging noise into one episode
                                     # per genuine event for the 4 magnitude-
                                     # threshold macro signals. Does NOT apply
                                     # to gold_trend's cross episodes (already
                                     # discrete) or to any state-conditioned
                                     # technical indicator (state-conditioning
                                     # uses every day a state holds, not
                                     # discrete episodes -- there's nothing to
                                     # de-duplicate).
GOLD_BACKTEST_REFRESH_MAX_AGE_DAYS = 1  # Monitor calls
                                     # gold_backtest.get_cached_or_refresh() on
                                     # every run -- capped at ~1 day (not the
                                     # originally-planned week) so each day's
                                     # new price/FRED data is actually folded
                                     # into the historical dataset daily, per
                                     # Shaun's explicit correction 2026-08-07
                                     # ("each day's new data needs to be added
                                     # to the historical data") -- confirmed
                                     # cheap enough to run daily (a handful of
                                     # bulk fetches, not per-day loops), so
                                     # there's no real cost to refreshing this
                                     # often. The on-demand `gold-backtest` CLI
                                     # subcommand always force-refreshes
                                     # regardless of this cache.

# Added 2026-08-08 -- COT (Commitments of Traders) large-speculator positioning,
# a real gap identified in conversation (positioning/sentiment data the Outlook had
# zero coverage of) -- see .agent/plans/gold-tracker-phase2-outlook.md conversation
# history. CFTC's public Socrata API, free, no login/key required, weekly cadence
# (published every Friday, data as-of the prior Tuesday), history back to 1986
# (confirmed live 2026-08-08: 1927 weekly reports for COMEX gold).
COT_API_URL = "https://publicreporting.cftc.gov/resource/6dca-aqww.json"
COT_MARKET_NAME = "GOLD - COMMODITY EXCHANGE INC."  # COMEX gold futures, Legacy
                                     # report -- confirmed live 2026-08-08 against
                                     # the real Socrata dataset (distinct from
                                     # "PAX GOLD PERP STYLE", a crypto-synthetic
                                     # contract that also matches a looser filter).
COT_LOOKBACK_WEEKS = 156  # 3 years of weekly reports -- Larry Williams' original
                             # COT Index formulation's standard lookback, a
                             # widely-cited methodology (not an invented
                             # threshold): (current net - rolling min) /
                             # (rolling max - rolling min) * 100 over this window.
COT_EXTREME_LONG_PCT = 90.0  # COT Index >= this -- large speculators near their
                                # most-long in 3 years, the classic "crowded long"
                                # contrarian-watch level (Williams' own convention).
COT_EXTREME_SHORT_PCT = 10.0  # symmetric "crowded short" level.

# Added 2026-08-11 -- IBKR Holdings Sync (see investments/my-trader/ibkr-sync-handoff.md
# and .agent/plans/ibkr-holdings-sync.md). Local-only, read-only, on-demand -- never
# wired into monitor.py or any systemd unit. Live account confirmed with Shaun
# 2026-08-11; IB Gateway (not TWS) is the app he's running.
IBKR_HOST = "127.0.0.1"
IBKR_PORT = 4001  # IB Gateway, live account. Paper would be 4002; TWS equivalents are
                   # 7496 (live) / 7497 (paper), not used here.
IBKR_CLIENT_ID = 27  # arbitrary, must be unique per simultaneous API client connected
                      # to the same Gateway instance -- change if this ever collides.

# OpenInsider.com scraper config (mytrader/openinsider.py), moved here from
# goat/goat/config.py 2026-08-19 -- goat's insider_scan.py and
# fourteen_crash_signals_daily_check's insider_trend.py both already depend on
# my-trader, not the reverse, and the scraper itself only ever depended on
# mytrader.tickers -- this was the correct import direction to let a new Find-only
# check (checks/insider_selling.py) reuse it without a circular workspace dependency.
OPENINSIDER_BASE_URL = "http://openinsider.com"
OPENINSIDER_USER_AGENT = "Mozilla/5.0 (compatible; SecondBrainGoat/1.0)"

# Insider selling check (Find-only deep-dive, checks/insider_selling.py). Added
# 2026-08-19 after Shaun asked whether Chevron's Michael Wirth selling 90%+ of his
# CVX position would have been caught -- it wasn't, since goat's Holdings Watch only
# tracks tickers Shaun already holds. This closes that gap at Find time instead.
INSIDER_SELLING_LOOKBACK_DAYS = 30  # deliberately wider than goat's
    # GOAT_INSIDER_HOLDINGS_WATCH_LOOKBACK_DAYS (5d, tuned for a daily incremental
    # poll) -- Find is a one-shot deep dive with no persisted state between runs to
    # catch a sale a narrow window would miss. Shaun's number, 2026-08-19.
INSIDER_SELLING_MIN_VALUE = 1_000  # same near-zero noise floor as
    # GOAT_INSIDER_SALE_MIN_VALUE -- filters fractional-share administrative trades
    # only; the real gate is the pct-of-position threshold below.
INSIDER_SELLING_FLAG_PCT_THRESHOLD = 10.0  # % of the insider's own position --
    # matches GOAT_INSIDER_SALE_PCT_THRESHOLD_FIRST. No repeat-sale state exists in a
    # one-shot Find check (unlike goat's Holdings Watch), so there's one threshold
    # here, not a first/repeat pair.

# ---------------------------------------------------------------------------
# Cash-Value Scanner -- mytrader/cash_value_scan.py, per
# .agent/plans/cash-value-scanner.md. Scheduled daily on the VPS. Screens for
# companies trading near cash value: net cash (cash + short-term investments minus
# total debt) >= CASH_VALUE_RATIO_THRESHOLD of market cap, AND positive operating
# cash flow (free cash flow is shown + tagged, not a hard gate).
# Advisor-notes report only; no staging, no alerts. Shaun's idea 2026-08-26.
# ---------------------------------------------------------------------------
CASH_VALUE_REPORT_PATH = MY_TRADER_DIR / "cash-value-report.md"

CASH_VALUE_RATIO_THRESHOLD = 0.50  # qualifies when net cash / market cap >= this.
    # Higher = more of the share price is just the bank balance. 0.50 = "the market
    # values the whole operating business at ~50c on the dollar and hands the other
    # ~50c back as balance-sheet cash." Still squarely deep-value (a normal healthy
    # company runs 5-15% net cash / mcap; 20%+ is already cash-rich). Loosened from
    # 0.80 by Shaun 2026-08-26 after the first live run returned zero names -- 0.80
    # is near-net-net territory, effectively non-existent in developed markets.
CASH_VALUE_MICRO_CAP_TAG_USD = 50_000_000.0  # tag (NOT drop) US rows below this
    # market cap with "micro" -- cash-value micro-caps are disproportionately
    # distressed / illiquid, but Finviz's coarse filter (avg vol > 100K, price > $1)
    # already removes the untradeable shells and Shaun wants to eyeball everything.
    # Smaller = less liquid / higher risk. Shaun's call, 2026-08-26.
CASH_VALUE_MICRO_CAP_TAG_AUD = 75_000_000.0  # ~same threshold for AUD-denominated
    # ASX rows (rough USD->AUD, not a live FX rate -- this is a display tag only).
CASH_VALUE_EXCLUDED_SECTORS = frozenset({
    "Financial",           # Finviz's sector string
    "Financials",          # GICS / Wikipedia S&P/ASX 200 sector string
    "Financial Services",  # yfinance's .info["sector"] string
    "Real Estate",         # all three vocabularies agree on this one
})  # net cash is not a meaningful concept for a bank / REIT -- Shaun's call,
    # 2026-08-26. Checked against BOTH the coarse universe sector (Finviz/Wikipedia)
    # and yfinance's .info sector, which use different wording -- verified live
    # 2026-08-26 that the ASX 200 Wikipedia table says "Financials".
CASH_VALUE_REPORT_MAX_ROWS = 60  # if more than this qualify, show the top N by cash
    # ratio and note the overflow count. Ratio sort + the OCF gate should keep it
    # well under this in practice. v1 best-guess cap.
CASH_VALUE_FETCH_DELAY_SECONDS = 0.2  # pause between per-ticker yfinance .info calls
    # in the enrichment loop -- ~700 back-to-back lookups reliably trips Yahoo's
    # rate limit, and a throttled lookup is indistinguishable from "no data" (the
    # ticker silently drops). ~700 * 0.2s = ~2.5min added to a nightly job -- fine.
CASH_VALUE_DEGRADED_ASX_MIN_FRACTION = 0.20  # the S&P/ASX 200 is large-caps with
    # near-complete yfinance coverage, so it's a controlled reference set: if fewer
    # than this fraction of ASX constituents return balance-sheet data in a run,
    # Yahoo is hard-rate-limiting and the whole run is treated as degraded -- keep
    # the previous report with a banner rather than overwrite it with a throttled-
    # empty one (same instinct as the stale-Finviz banner). Healthy runs clear ~0.7+
    # (200 minus ~35 financials/REITs minus a few genuine data gaps).

# Finviz screener scraper (mytrader/finviz_screener.py) -- the US universe source for
# the cash-value scan. Coarse Price/Cash prefilter only; the precise net-cash test
# runs in the yfinance enrichment pass. Live-verified 2026-08-26: 492 matches / 25
# pages, public, no login. robots.txt disallows /screener?* and /export + /api/*,
# but not the legacy /screener.ashx path used here, and the export endpoints are
# never touched -- same acceptable-scrape class as openinsider.com / en.wikipedia.org
# already scraped in this repo.
FINVIZ_SCREENER_URL = "https://finviz.com/screener.ashx"
FINVIZ_USER_AGENT = (  # a real browser UA -- Finviz blocks obviously-bot UAs on
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "  # some paths,
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"              # same reason
)                                                                     # as ASX_USER_AGENT.
FINVIZ_SCREENER_FILTERS = "fa_pc_u3,geo_usa,sh_avgvol_o100,sh_price_o1"  # Price/Cash
    # < 3 + US-listed + avg vol > 100K + price > $1. P/C uses GROSS cash and net cash
    # <= gross cash, so net cash >= 80% of mcap implies P/C <= 1.25 -- a P/C < 3 net
    # safely contains every true positive. Lower P/C = more cash-like.
FINVIZ_SCREENER_ROWS_PER_PAGE = 20  # free tier; pagination is &r=1,21,41,...
FINVIZ_MAX_PAGES = 40  # safety cap (~25 pages of real data today) -- stop paginating
    # past this even if the end-of-results signal is somehow missed.
FINVIZ_REQUEST_DELAY_SECONDS = 0.5  # courtesy delay between sequential page GETs --
    # same class as SEC_REQUEST_DELAY_SECONDS (0.2), a little wider for a third-party
    # site with bot detection.

# S&P/ASX 200 constituent scrape (mytrader/asx200_universe.py) -- the ASX universe
# source. Wikipedia is scrape-friendly; a descriptive UA is enough (same style as
# OPENINSIDER_USER_AGENT). Live-verified 2026-08-26: a "Constituent companies"
# wikitable, 200 rows, columns Code / Company / Sector / Market Capitalisation (A$) /
# Headquarters. yfinance ticker form is <CODE>.AX.
ASX200_WIKI_URL = "https://en.wikipedia.org/wiki/S%26P/ASX_200"
ASX200_USER_AGENT = "Mozilla/5.0 (compatible; SecondBrainMyTrader/1.0)"

# GOAT_INDUSTRY_ETFS + its two lookback/window constants, moved here from
# goat/goat/config.py 2026-09 -- goat depends on my-trader (one-way workspace
# dependency, `goat/pyproject.toml` declares `my-trader = { workspace = true }`),
# not the reverse, so this was the only workspace-safe home for
# earnings_watch.py's industry-context signal (checks/earnings_deterioration.py,
# Decision #6) to read this map without creating a circular import. Same precedent
# as OPENINSIDER_BASE_URL/OPENINSIDER_USER_AGENT above -- values/names unchanged,
# `goat.config` re-exports these via `from mytrader.config import ...` so
# `goat.industry_rotation.py`'s own `config.GOAT_INDUSTRY_ETFS` usage is
# unaffected. The ranking functions themselves (`industry_rotation.py`) stay in
# `goat/` untouched -- only the config dict moved.
GOAT_INDUSTRY_ETFS: dict[str, str] = {
    "ITA": "Aerospace & Defense", "JETS": "Airlines", "CARZ": "Auto Manufacturers",
    "KBWB": "Banks - Diversified", "KRE": "Banks - Regional", "XBI": "Biotechnology",
    "XHB": "Building Products & Equipment", "IAI": "Capital Markets",
    "COPX": "Copper", "ESPO": "Electronic Gaming & Multimedia",
    "PAVE": "Engineering & Construction", "BJK": "Gambling", "GDX": "Gold",
    "IHF": "Healthcare Plans", "KIE": "Insurance - Diversified",
    "FDN": "Internet Content & Information", "IBUY": "Internet Retail",
    "WOOD": "Lumber & Wood Production", "BOAT": "Marine Shipping",
    "IHI": "Medical Devices", "XOP": "Oil & Gas E&P",
    "XES": "Oil & Gas Equipment & Services", "CRAK": "Oil & Gas Refining & Marketing",
    "PICK": "Other Industrial Metals & Mining", "INDS": "REIT - Industrial",
    "REM": "REIT - Mortgage", "ITB": "Residential Construction",
    "EATZ": "Restaurants", "SMH": "Semiconductors", "SIL": "Silver",
    "IGV": "Software - Application", "TAN": "Solar", "SLX": "Steel",
    "IYZ": "Telecom Services", "URA": "Uranium",
    "PHO": "Utilities - Regulated Water", "ICLN": "Utilities - Renewable",
    "MOO": "Agricultural Inputs", "EVX": "Waste Management",
}  # 39 of 143 Finviz industries with a real, dedicated, currently-trading ETF --
   # researched 2026-08-23. dict[ticker, label] shape mirrors GOAT_SECTOR_ETFS.
GOAT_INDUSTRY_HISTORY_LOOKBACK_DAYS = 400  # calendar days -- comfortably exceeds
                                              # the 126-trading-day rank window below.
GOAT_INDUSTRY_RANK_WINDOW_TRADING_DAYS = 126  # ~6 calendar months of trading days.

# ---------------------------------------------------------------------------
# Earnings Deterioration Watch -- mytrader/earnings_watch.py, per
# .agent/plans/earnings-deterioration-watch.md. Daily advisor-notes check on
# holdings only (never watchlist), also wired as an opt-in Find check
# (checks/earnings_deterioration.py). Confirmed with Shaun 2026-09-17.
# ---------------------------------------------------------------------------
EARNINGS_WATCH_REPORT_PATH = MY_TRADER_DIR / "earnings-watch-report.md"

EARNINGS_WATCH_8K_LOOKBACK_DAYS = 90  # Find's one-shot lookback window -- no
    # persisted state at Find time, same reasoning as INSIDER_SELLING_LOOKBACK_DAYS
    # being wider than Goat's own incremental-poll window.
EARNINGS_WATCH_8K_ITEM_ALLOWLIST = frozenset({"2.02", "2.05", "2.06", "1.01", "1.02", "7.01"})
    # SEC 8-K Item codes considered earnings-relevant: 2.02 (Results of Operations
    # and Financial Condition), 2.05 (Costs Associated with Exit/Disposal
    # Activities), 2.06 (Material Impairments), 1.01/1.02 (Entry into/Termination
    # of a Material Definitive Agreement), 7.01 (Regulation FD Disclosure) -- from
    # the source handoff's own Item-code research.
EARNINGS_WATCH_TREND_WINDOW_DAYS = 30  # rolling window for the estimate-trend read.
EARNINGS_WATCH_TREND_MIN_DATAPOINTS = 5  # minimum recorded daily snapshots before
    # the trend check will flag anything -- this tool starts with zero history on
    # day one, must degrade to "insufficient history" for the first ~5 days, not
    # silently flag on noise from 1-2 data points.
EARNINGS_WATCH_TREND_FLAG_PCT = 3.0  # best-guess default -- no history exists yet
    # to derive this from (this is the first thing in the codebase to record this
    # data); ship, then tune against real accumulated history, same "ship then
    # tune" arc as CASH_VALUE_RATIO_THRESHOLD.
EARNINGS_WATCH_GUIDANCE_CACHE_HOURS = 20.0  # mirrors NEWS_EVENTS_CACHE_HOURS exactly
    # -- no version identifier to key off, time-based TTL.
EARNINGS_WATCH_SUMMARY_MODEL = "sonnet"  # mirrors SEC_FILING_SUMMARY_MODEL/
                                            # NEWS_EVENTS_SUMMARY_MODEL's
                                            # already-locked-in tier.

# ---------------------------------------------------------------------------
# Price Check -- mytrader/price_check.py. Ad-hoc ticker/target-price watch,
# checked every 4 hours by its own systemd timer
# (second-brain-mytrader-pricecheck.timer), pinging WhatsApp the moment a
# ticker's price crosses its set target in either direction. Deliberately
# separate from watchlist/holdings -- Shaun's own request 2026-11-04, not tied
# to bucket/status semantics. Cheap (one market_data.fetch_current_price call
# per tracked ticker, no LLM), so a 4-hourly cadence is fine cost-wise.
#
# Changed 2026-11-04 (same session) from a CLI-add/remove-driven DB list to a
# plain hand-edited markdown file, PRICE_CHECK_LIST_PATH -- Shaun: "I just
# want to have an md file that I have you add stocks to and prices over which
# if the stock price crosses I get a whatsapp ping." That file is now the
# single source of truth (same pattern as industry-etf-reference.md ->
# ETF_REFERENCE); the price_checks DB table is purely derived sync state
# (crossing-detection baseline), rewritten from the list on every run by
# sync_price_checks_from_list -- never hand-edited directly.
# ---------------------------------------------------------------------------
PRICE_CHECK_LIST_PATH = MY_TRADER_DIR / "price-check-list.md"
PRICE_CHECK_REPORT_PATH = MY_TRADER_DIR / "price-check-report.md"

# ---------------------------------------------------------------------------
# Repo Watch -- mytrader/repo_watch.py. Polls the NY Fed's public Repo
# Operations API every 6 hours (second-brain-mytrader-repowatch.timer) and
# sends exactly one WhatsApp message every run, regardless of outcome (Shaun's
# explicit request 2026-12-10 -- positive confirmation the tool fired, not
# silence-on-nothing-found): "LARGE"/"ELEVATED" when a single Repo
# (liquidity-adding) operation's totalAmtAccepted clears
# REPO_WATCH_ALERT_THRESHOLD_USD, otherwise a quiet "no injections found".
# Built 2026-12-07, triggered by the Nov 27-Dec 1 2026 $98.83B three-day
# injection (live-confirmed against this same API: $23.15B + $41.67B +
# $34.01B) -- a daily/weekly cadence would have caught the rally too late to
# act on it.
#
# Injections only -- Reverse Repo (liquidity-draining) operations are
# deliberately out of scope per Shaun's explicit "just injections" (2026-12-07).
# Endpoint response shape confirmed live: {"repo": {"operations": [...]}}, each
# entry keyed by operationId/operationDate/operationType/term/totalAmtAccepted.
# ---------------------------------------------------------------------------
REPO_WATCH_API_URL = "https://markets.newyorkfed.org/api/rp/repo/all/results/last/10.json"
REPO_WATCH_REPORT_PATH = MY_TRADER_DIR / "repo-watch-report.md"
REPO_WATCH_ALERT_THRESHOLD_USD = 15_000_000_000.0  # single-op accepted amount at/above this triggers a WhatsApp alert
REPO_WATCH_LARGE_THRESHOLD_USD = 30_000_000_000.0  # bumps the alert to the more urgent "LARGE" tier/emoji
REPO_WATCH_ROLLING_WINDOW_DAYS = 3  # trailing window shown for context -- matches the 3-day event above

# ---------------------------------------------------------------------------
# Balance Sheet Watch -- mytrader/balance_sheet_watch.py. Polls the NY Fed's
# public SOMA Treasury + Agency MBS outright-operation APIs every 6 hours
# (second-brain-mytrader-balancesheetwatch.timer) for genuine balance-sheet
# expansion (outright securities purchases -- the real QE/QT signal), as
# distinct from Repo Watch's short-term repo plumbing above. Same
# every-run-regardless-of-outcome WhatsApp behavior as Repo Watch (Shaun's
# explicit answer, 2026-12-20: "Mirror repo notification -- it helps me to
# know it's still working").
#
# Built 2026-12-20. Research finding this same session (live NY Fed API data):
# the Nov 27-Dec 1 2026 $98.83B event that triggered Repo Watch above was a
# Repo event, not a SOMA outright operation -- checking the same window on the
# Treasury SOMA endpoint found no outright purchase/sale at all between
# 2026-11-20 and 2026-12-05 (nearest ops: $1.76B on 11-18, $3.51B on 11-24,
# both inside the routine range below). No SOMA-side threshold was breached in
# that window -- these thresholds are NOT informed by that event the way Repo
# Watch's are.
#
# Live-sampled Treasury outright bill purchases (last ~20 ops, several weeks)
# cluster $1.7B-$4.2B per operation, roughly every 2-4 days -- the Fed's
# ongoing reserve-management purchase program, not stimulus-style QE.
# Live-sampled Agency MBS outright operations are far smaller (tens of
# millions per op) and were mostly sales (continuing QT) in the sampled
# window, with no outright purchases observed live.
#
# Only operationType starting with "Outright" carries a real net change in
# SOMA holdings -- Dollar Roll / Coupon Swap are balance-sheet-neutral
# technical operations, logged for completeness but never counted toward
# either threshold below. Endpoint response shapes confirmed live:
# {"treasury": {"auctions": [...]}} / {"ambs": {"auctions": [...]}}.
# ---------------------------------------------------------------------------
BALANCE_SHEET_WATCH_TSY_API_URL = "https://markets.newyorkfed.org/api/tsy/all/results/details/last/10.json"
BALANCE_SHEET_WATCH_AMBS_API_URL = "https://markets.newyorkfed.org/api/ambs/all/results/details/last/10.json"
BALANCE_SHEET_WATCH_REPORT_PATH = MY_TRADER_DIR / "balance-sheet-watch-report.md"
BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD = 6_000_000_000.0  # single outright-purchase op at/above this triggers a WhatsApp alert -- clearly above the observed $1.7-4.2B routine ceiling
BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD = 20_000_000_000.0  # trailing rolling outright-purchase total at/above this triggers a WhatsApp alert -- routine run-rate is roughly $7-14B/week given the observed cadence, so $20B+ is a clear step-up
BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS = 7  # deliberately longer than Repo Watch's 3 -- Treasury outright ops are smaller/more frequent than repo ops

# ---------------------------------------------------------------------------
# Liquidity Watch -- mytrader/liquidity_watch.py. Polls two independent public
# sources every 6 hours (second-brain-mytrader-liquiditywatch.timer) that
# neither Repo Watch nor Balance Sheet Watch cover: the Treasury General
# Account (TGA) daily closing balance and the Fed's weekly H.4.1 bank reserve
# balance. A draining TGA injects liquidity similarly to QE even with zero
# Fed balance-sheet growth; reserves are the confirming read on whether the
# system overall is gaining or losing liquidity. Built 2026-12-21.
#
# Unlike Repo Watch/Balance Sheet Watch, WhatsApp fires only when a source has
# genuinely new data to report (TGA updates daily, reserves weekly -- an
# every-6-hour cadence would otherwise ping about unchanged numbers), with one
# exception: both sources failing to fetch always notifies (a dead run must
# never read as a quiet one).
#
# TGA: Treasury Fiscal Data API's operating_cash_balance endpoint, filtered to
# account_type == "Treasury General Account (TGA) Closing Balance". Daily
# series, ~1-business-day publication lag. Field quirk: open_today_bal carries
# the day's CLOSING balance despite its name. Live-sampled Sept-Dec 2026 daily
# drawdowns cluster $10-37B, with three recurring ~$88-90B month-boundary
# drawdowns (2026-10-01, 2026-10-30, 2026-12-01) -- routine Treasury
# disbursement activity, not QE-style. Only a drawdown (falling balance) is
# alert-eligible, matching Repo Watch's injections-only scoping -- a rising
# TGA is logged for context but never alerts.
#
# Reserves: the Fed's weekly H.4.1 release, machine-readable via
# FRB_h41_xml.zip (no FRED API key needed). The exact series, live-confirmed
# 2026-12-21 by downloading and parsing the real zip and matching its tail
# value against the Fed's own published $2,995,713M for the week ended
# 2026-12-16: SERIES_NAME="RESH4R_XAW_N.WW", COMPONENT="RBFRB",
# SERIESTYPE="A" ("week average" -- this is the FRED WRESBAL series). A
# same-COMPONENT sibling series (SERIESTYPE="L", Wednesday point level) exists
# in the same file and must NOT be used -- its values don't match the live
# headline number. Alerts on the absolute week-over-week change in EITHER
# direction (both a rise and a fall are a meaningful confirming signal). Live
# H.4.1 data for the four weeks ended 2026-11-25 through 2026-12-16 showed
# changes of -$16.0B, -$58.2B, +$86.9B, +$3.4B -- the +$86.9B week was
# independently reported as ~96% driven by a TGA drawdown that same week,
# exactly the kind of move this leg exists to confirm.
# ---------------------------------------------------------------------------
TGA_API_URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance"
FED_H41_XML_URL = "https://www.federalreserve.gov/releases/h41/data/FRB_h41_xml.zip"
LIQUIDITY_WATCH_REPORT_PATH = MY_TRADER_DIR / "liquidity-watch-report.md"
TGA_DAILY_DRAWDOWN_ALERT_USD = 100_000_000_000.0  # single-day TGA fall at/above this triggers a WhatsApp alert -- clearly above the observed ~$90B recurring monthly-disbursement ceiling (2026-10-01/10-30/12-01)
RESERVES_WEEKLY_CHANGE_ALERT_USD = 50_000_000_000.0  # week-over-week |change| at/above this triggers a WhatsApp alert -- above the "routine" $20-30B band, below the live-observed $58B/$87B TGA-driven swings so a real TGA-driven week still confirms here

# Shared across Repo Watch, Balance Sheet Watch + Liquidity Watch. Changing
# this alone does NOT change the deployed poll cadence -- run
# `render-liquidity-timers` then redeploy all three .timer files (see
# scripts/systemd/). Shaun's 2026-12-20 request for one shared frequency knob
# instead of hand-editing multiple systemd .timer files. Liquidity Watch's two
# sources don't update faster than their own native (daily/weekly) cadence
# regardless of this value -- it only bounds how often we check, not how often
# new data actually shows up.
LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS = 6
