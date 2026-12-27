# Investments Tools — What Runs, When, Where It Writes, How to Run It Now

Six packages share `investments/briefs-finance/data/investments.db` (VPS-only since
2026-08-23 — see `.agent/plans/completed/investments-db-ssh-single-source.md`):
**my-trader**, **briefs-finance**, **goat**, **fourteen-crash-signals-daily-check**,
**superinvestor-filings**, **ai-resistant-moat-scanner**.

Last updated 2026-12-21 (Liquidity Watch added) — update this file whenever a tool's
schedule, command, or output path changes; it isn't regenerated automatically.

## Daily Read

Freshest reports worth actually opening most days:

| File | From | |
|------|------|---|
| [investments/my-trader/holdings.md](my-trader/holdings.md) | Current holdings snapshot — refreshed by my-trader Monitor (7:30am Sydney) and by any holdings change | [→](#holdings-md) |
| [investments/my-trader/my-trader-report.md](my-trader/my-trader-report.md) | my-trader Monitor (7:30am Sydney) | [→](#mytrader-monitor) |
| [investments/goat/goat-report.md](goat/goat-report.md) | Goat Monitor (~7:35am Sydney) | [→](#goat-monitor) |
| [investments/goat/industry-ranking.md](goat/industry-ranking.md) | Part of Goat Monitor, industry rotation section (~7:35am Sydney) | [→](#goat-monitor) |
| [investments/goat/industry-ranking-full.md](goat/industry-ranking-full.md) | Goat Full-Coverage Industry Ranking, all 144 Finviz industries (~7:40am Sydney) | [→](#goat-industry-full-scan) |
| [investments/goat/rotation-watch.html](goat/rotation-watch.html) | Rotation Watch local dashboard — open directly in a browser (not markdown); rebuilt daily (~7:45am Sydney) | [→](#goat-rotation-watch) |
| [investments/goat/insider-scan-report.md](goat/insider-scan-report.md) | Goat Insider Scan (~7:50am Sydney) | [→](#goat-insider-scan) |
| [investments/fourteen-crash-signals-daily-check/crash-signals-report.md](fourteen-crash-signals-daily-check/crash-signals-report.md) | Fourteen Crash Signals (daily) | [→](#fourteen-crash-signals) |
| [investments/my-trader/gold-outlook.md](my-trader/gold-outlook.md) | Part of my-trader Monitor, gold section | [→](#mytrader-monitor) |
| [investments/my-trader/cash-value-report.md](my-trader/cash-value-report.md) | Cash-Value Scan (daily, ~22:30 UTC) | [→](#cashvalue-scan) |
| [investments/goat/heartbeat-candidates-pending-review.md](goat/heartbeat-candidates-pending-review.md) | Goat Heartbeat Scan (daily, ~22:45 UTC) | [→](#goat-heartbeat) |
| [investments/goat/dma-breakout-candidates-pending-review.md](goat/dma-breakout-candidates-pending-review.md) | Goat DMA Breakout Scan (daily, ~21:55 UTC) | [→](#goat-dma-breakout-scan) |
| [investments/goat/hated-industries-report.md](goat/hated-industries-report.md) | Goat Hated Industries Scan (daily, 23:50 UTC) | [→](#goat-hated-industries-scan) |
| [investments/superinvestor-filings/superinvestor-filings-report.md](superinvestor-filings/superinvestor-filings-report.md) | Superinvestor Filings Scanner — US EDGAR leg (daily, 02:35 UTC) + India BSE SAST leg (daily, 12:30 UTC) | [→](#superinvestor-filings) |
| [investments/ai-resistant-moat-scanner/moat-candidates-pending-review.md](ai-resistant-moat-scanner/moat-candidates-pending-review.md) | AI-Resistant Moat Scan (daily, 23:30 UTC) | [→](#ai-moat-scan) |
| [investments/my-trader/earnings-watch-report.md](my-trader/earnings-watch-report.md) | Earnings Deterioration Watch (daily, 23:55 UTC) | [→](#earnings-watch) |
| [investments/my-trader/price-check-report.md](my-trader/price-check-report.md) | Price Check — ad-hoc ticker/target-price watch list (every 4 hours) | [→](#price-check) |
| [investments/my-trader/repo-watch-report.md](my-trader/repo-watch-report.md) | Repo Watch — NY Fed Repo (liquidity-injection) operations; WhatsApp every run, found or not (every 6 hours) | [→](#repo-watch) |
| [investments/my-trader/balance-sheet-watch-report.md](my-trader/balance-sheet-watch-report.md) | Balance Sheet Watch — NY Fed SOMA Treasury + Agency MBS outright operations (real QE/QT); WhatsApp every run, found or not (every 6 hours) | [→](#balance-sheet-watch) |
| [investments/my-trader/liquidity-watch-report.md](my-trader/liquidity-watch-report.md) | Liquidity Watch — Treasury General Account (TGA) daily closing balance + Fed H.4.1 weekly bank reserve balance; WhatsApp only when a source has new data or on a total fetch failure, not every run (every 6 hours) | [→](#liquidity-watch) |

Staging files (only worth checking when you want to review pending candidates, not a
daily habit): `investments/my-trader/synced-candidates-pending-review.md`,
`investments/goat/sector-candidates-pending-review.md`. WhatsApp already pushes new
alerts/discoveries as they fire — these files are for batch review, not discovery.

## Automated (scheduled)

| Tool | What it does | Where it runs | Schedule | Output |
|------|--------------|----------------|----------|--------|
| <a id="holdings-md"></a>[↑](#daily-read) **Holdings tracking** (`holdings.md`) | Markdown snapshot of your current holdings (qty, avg price, market value, unrealized P&L, bucket). Fully regenerated — not merged — on every holdings change: my-trader Monitor's daily run, any buy/sell, watchlist ops, or an IBKR sync. To pull it fresh from your real Interactive Brokers account instead of updating it by hand, see the simple steps in [ibkr-setup-guide.md](my-trader/ibkr-setup-guide.md#quick-steps-super-simple-version). | VPS systemd (`second-brain-mytrader-monitor.timer`) + on-demand | Daily, 21:30 UTC (07:30 AEST / 08:30 AEDT) (also refreshes on any holdings write) | `investments/my-trader/holdings.md` |
| <a id="mytrader-monitor"></a>[↑](#daily-read) **my-trader Monitor** | Re-checks all holdings + vetted watchlist rows | VPS systemd (`second-brain-mytrader-monitor.timer`) | Daily, 21:30 UTC (07:30 AEST / 08:30 AEDT) | `investments/my-trader/my-trader-report.md`, refreshes `gold-outlook.md` |
| [↑](#daily-read) **Cash-Value Scan** ([details + tuning ↓](#cashvalue-scan)) | Screens US (Finviz) + ASX 200 (Wikipedia) for net cash ≥ 50% of market cap + positive operating cash flow; ranked advisor-notes list, no staging/alerts | VPS systemd (`second-brain-mytrader-cashvalue-scan.timer`) | Daily, 22:30 UTC | `investments/my-trader/cash-value-report.md` |
| <a id="goat-monitor"></a>[↑](#daily-read) **Goat Monitor** (150DMA exit check + sector/industry rotation scan) | Flags holdings AND every watchlist ticker closing below their 150-day MA; ranks the 11 SPDR sector ETFs and the 39 covered industry ETFs, stages fresh breakout candidates at BOTH granularities, and captures a daily rotation snapshot showing a Rotation Flow (long + 1-week short window) section on both ranking reports | VPS systemd (`second-brain-goat-monitor.timer`) | Daily, 21:35 UTC (07:35 AEST / 08:35 AEDT) | `investments/goat/goat-report.md`, `sector-ranking.md`, `sector-candidates-pending-review.md`, `industry-ranking.md`, `industry-candidates-pending-review.md` |
| <a id="goat-industry-full-scan"></a>[↑](#daily-read) **Goat Full-Coverage Industry Ranking** | Ranks all 144 Finviz industries (not just the 39 with a dedicated ETF) by this week's price move, scraped straight from Finviz's own Groups view — no yfinance. Pure informational ranking, no breakout signal/candidate staging/WhatsApp alert. Also captures a daily rotation snapshot (`scope="industry_full"`) showing Rotation Flow (6mo + 1-week) sections, same mechanism as Goat Monitor's own industry ranking. | VPS systemd (`second-brain-goat-industry-full-scan.timer`) | Daily, 21:40 UTC (~07:40 AEST / 08:40 AEDT) | `investments/goat/industry-ranking-full.md` |
| <a id="goat-rotation-watch"></a>[↑](#daily-read) **Goat Rotation History Export + Rotation Watch Page Rebuild** | Dumps the `sector` + `industry_full` rotation snapshot history to JSON, then deterministically substitutes it into a committed HTML template — no DB access from the template-build step, no LLM/API call of any kind. Replaced an earlier Anthropic-cloud-routine plan Shaun declined on privacy grounds; output is a plain static file, not a Claude Artifact. | VPS systemd (`second-brain-goat-rotation-export.timer`, two `ExecStart` lines) | Daily, 21:45 UTC (~07:45 AEST / 08:45 AEDT) | `investments/goat/rotation-history-export.json` + `investments/goat/rotation-watch.html` (open the `.html` directly in a browser — vault sync carries it to your laptop) |
| **Goat Intraday Live-Check** | Live-price 150DMA check against currently-open-market holdings | VPS systemd (`second-brain-goat-live-check.timer`) | Every 10 min around the clock (no-ops outside ASX/US session hours) | WhatsApp alert only if breached — no standalone report file |
| <a id="goat-heartbeat"></a>[↑](#daily-read) **Goat Heartbeat Scan** (S&P 500 + FTSE 100 + ASX 200, sector-gated) | Screens US + LSE + ASX constituents of currently-rising sectors for a tight sideways base sitting at/above a flat-to-rising 150-day MA (price mostly below its 50-day MA through the base), then a fresh 50-day-MA breakout, with fundamentals survival context. Stages fresh finds into `goat_pending_candidates` (`source="goat_heartbeat_scan"`) and pushes new ones to WhatsApp; zero-candidate days are silent. | VPS systemd (`second-brain-goat-heartbeat-scan.timer`) | Daily, 22:45 UTC (~08:45 AEST / 09:45 AEDT) | `investments/goat/heartbeat-candidates-pending-review.md` |
| <a id="goat-industry-heartbeat"></a>[↑](#daily-read) **Goat Industry Heartbeat Scan** | Stock-level heartbeat scan gated on industries whose ETF is CURRENTLY IN A FRESH BREAKOUT (tighter than the sector-level "any rising" gate, since the industry universe is much larger). Scans each gated industry's cached US (Finviz) + ASX (hand-curated) constituent list for the same tight-base pattern + fundamentals survival context. `--industries` flag bypasses gate computation. Stages into `goat_pending_candidates` (`source="goat_industry_heartbeat_scan"`). | VPS systemd (`second-brain-goat-industry-heartbeat-scan.timer`, not yet created — see Manual VPS step below) | Daily, ~22:50 UTC (suggested) | `investments/goat/industry-heartbeat-candidates-pending-review.md` |
| <a id="goat-etf-heartbeat"></a>[↑](#daily-read) **Goat ETF Heartbeat Scan** | Scans the full curated 57-ticker ETF universe (11 sector + 39 industry + 7 broad/commodity) unconditionally for the same tight-base pattern + AUM liquidity floor — no sector/industry rising-filter applies (an ETF has no GICS-sector membership of its own). Stages into `goat_pending_candidates` (`source="goat_etf_heartbeat_scan"`). | VPS systemd (`second-brain-goat-etf-heartbeat-scan.timer`, not yet created — see Manual VPS step below) | Daily, ~23:00 UTC (suggested) | `investments/goat/etf-heartbeat-candidates-pending-review.md` |
| <a id="goat-dma-breakout-scan"></a>[↑](#daily-read) **Goat DMA Breakout Scan** | Broad discovery scan across the combined S&P 500 + ASX 200 universe for names whose close just crossed ABOVE their 150-day or 200-day MA with that MA itself sloping up (checked independently, no base pattern, no rising-sector filter), with ethical filter, liquidity/market-cap floor, and fundamentals survival-context insolvency suppression. Stages fresh finds into `goat_pending_candidates` (`source="goat_dma_breakout_scan"`) and pushes new ones to WhatsApp; zero-candidate days are silent. | VPS systemd (`second-brain-goat-dma-breakout-scan.timer`) | Daily, 21:55 UTC (~07:55 AEST / 08:55 AEDT) | `investments/goat/dma-breakout-candidates-pending-review.md` |
| <a id="goat-insider-scan"></a>[↑](#daily-read) **Goat Insider Scan** (OpenInsider) | Checks Form 4 filings on holdings, stages market-wide $25k+ buys as candidates (institutional 10%-owner filers excluded — outside asset managers/funds, not company insiders), tracks $100k+ sells; price-since-trade tracking; feeds pattern analysis | VPS systemd (`second-brain-goat-insider-scan.timer`) | Daily, 21:50 UTC (~15min after Goat Monitor) | `investments/goat/insider-scan-report.md`; nightly pattern slice in `insider-pattern-analysis.md` |
| <a id="goat-hated-industries-scan"></a>[↑](#daily-read) **Goat Hated Industries Scan** | Contrarian counterpart to industry rotation ranking — a severity gate (bottom-5 of the 39 industry ETFs, underperforming SPY on both a 3mo and 6mo window, ≥25% drawdown from 52-week high, not already reversing) followed by an LLM web-search narrative read (industry-wide vs. concentrated in one/two names, plus the ETF's top holdings) and a fundamentals-divergence check (did revenue/earnings actually deteriorate, or just the price?) on the flagged industry's largest constituents. Industries only, no ticker staging; pushes new ones to WhatsApp, zero-candidate days are silent. | VPS systemd (`second-brain-goat-hated-industries-scan.timer`) | Daily, 23:50 UTC (~09:50 AEST / 10:50 AEDT) | `investments/goat/hated-industries-report.md` |
| <a id="fourteen-crash-signals"></a>[↑](#daily-read) **Fourteen Crash Signals Daily Check** | Tracks all 14 crash-warning markers against a dynamically-recomputed hot-company watchlist | VPS systemd (`second-brain-fourteen-signals.timer`) | Daily, 22:05 UTC | `investments/fourteen-crash-signals-daily-check/crash-signals-report.md` |
| <a id="superinvestor-filings"></a>[↑](#daily-read) **Superinvestor Filings Scanner** — US EDGAR leg | Polls each tracked concentrated-value investor's SEC EDGAR submissions feed (Mohnish Pabrai / Dalal Street first) for fast-disclosure forms (13D/G + Form 3/4/5), parses each genuinely-new filing, tags 5%/10%/below-5% crossings, fires one grouped WhatsApp digest. Advisor notes only — never touches watchlist/holdings. Modelled on Goat Insider Scan; a Form 4 by a >10%-owner fund entity can surface in both, not cross-suppressed. | VPS systemd (`second-brain-superinvestor-edgar.timer`) | Daily, 02:35 UTC (~12:35 AEST) | `investments/superinvestor-filings/superinvestor-filings-report.md` (shared — both legs write it) + DB seen-log + WhatsApp digest |
| [↑](#daily-read) **Superinvestor Filings Scanner** — India BSE SEBI SAST leg | Polls BSE's "Insider Trading / SAST" feed for Regulation 29(1)/(2) disclosures, name-matches the acquirer against each tracked investor's `india_aliases`, same seen-log + grouped WhatsApp digest as the EDGAR leg. Catches Pabrai's India-only FPI positions (Rain Industries etc.) that never touch EDGAR. NSE is blocked for the VPS IP so this is BSE-only (SAST disclosures are dual-filed). The exact % is in a (usually scanned) PDF — the alert links to it rather than parsing it. | VPS systemd (`second-brain-superinvestor-sast.timer`) | Daily, 12:30 UTC (~22:30 AEST / ~18:00 IST) | same shared report (`superinvestor-filings-report.md` shows the full both-leg seen-log) |
| <a id="ai-moat-scan"></a>[↑](#daily-read) **AI-Resistant Moat Scan** ([details + tuning ↓](#ai-moat-scan-how)) | Ranks US-listed firms by how AI-durable their embedded-software moat is (Salesforce-style lock-in). Scores 1/5 of a Finviz sector-screen → industry-allow-list universe (rotating by date) + all seed names + all staged names; blended 0–100 (50% quant yfinance margins/Rule-of-40/revenue-durability, 50% an LLM 6-part rubric against the latest 10-K, cached per accession). Stages fresh names ≥ 80 into `moat_pending_candidates`, one WhatsApp + toast "AI-Resistant Moat Alert" on a fresh name, silent on zero. Advisor notes only. | VPS systemd (`second-brain-ai-moat-scan.timer`) | Daily, 23:30 UTC (after the 22:45 Goat Heartbeat) | `moat-scan-report.md` (full ranked table) + `moat-candidates-pending-review.md` (fresh ≥ 80) |
| <a id="earnings-watch"></a>[↑](#daily-read) **Earnings Deterioration Watch** | Daily early-warning check on **holdings only** (never watchlist) for signs earnings may be deteriorating before the next 10-Q/10-K confirms it — analyst estimate-revision trend (daily-recorded `yfinance` eps_trend/estimate/revisions history), earnings-relevant SEC 8-Ks (Item-code allowlist filter before any document fetch), and a guidance/management-commentary web search. Also wired as an always-on opt-in check into `find --ticker X`. Advisor notes only, never a sell verdict. | VPS systemd (`second-brain-mytrader-earnings-watch.timer`) | Daily, 23:55 UTC (after the 23:50 Goat Hated Industries Scan) | `investments/my-trader/earnings-watch-report.md` |
| <a id="price-check"></a>[↑](#daily-read) **Price Check** | Tracks `investments/my-trader/price-check-list.md` — a plain hand-edited table (Ticker / Target Price / Name) you edit directly or ask Claude to edit for you. Every run re-syncs the DB from that file (add/remove/change a row there, it's picked up next run — no separate CLI add/remove step). Direction-agnostic: pings WhatsApp the moment a tracked ticker's price crosses its target in either direction, every time it crosses (not a one-time alert like the breakout scans). Separate from watchlist/holdings. First check after a ticker's added (or its target changes) just establishes a baseline side (no alert). | VPS systemd (`second-brain-mytrader-pricecheck.timer`) | Every 4 hours (00:00/04:00/08:00/12:00/16:00/20:00 UTC) | `investments/my-trader/price-check-report.md` |
| <a id="repo-watch"></a>[↑](#daily-read) **Repo Watch** ([details ↓](#repo-watch-how)) | Polls the NY Fed's public Repo Operations API for Repo (liquidity-injection) operations. Sends exactly one WhatsApp message every run regardless of outcome: "🚨 LARGE"/"⚠️ ELEVATED" at $30B+/$15B+, otherwise a quiet "✅ no injections found". Reverse Repo (draining) operations are out of scope — injections only. | VPS systemd (`second-brain-mytrader-repowatch.timer`) | Every 6 hours (00:00/06:00/12:00/18:00 UTC) | `investments/my-trader/repo-watch-report.md` |
| <a id="balance-sheet-watch"></a>[↑](#daily-read) **Balance Sheet Watch** | Polls the NY Fed's public SOMA Treasury + Agency MBS results APIs for OUTRIGHT purchase/sale operations — the operations that permanently change the Fed's actual securities holdings (real QE/QT), distinct from Repo Watch's short-term repo plumbing. Sends exactly one WhatsApp message every run regardless of outcome: "🚨 Fed Balance Sheet — QE detected" on a single outright purchase ≥ $6B or a trailing 7-day outright-purchase total ≥ $20B, otherwise a quiet "✅ no QE-relevant purchases above threshold". Dollar Roll / Coupon Swap operations are logged but never alert-eligible. A single leg (Treasury or MBS) failing to fetch doesn't blank the run — the other leg's data still reports, with the degraded leg called out. | VPS systemd (`second-brain-mytrader-balancesheetwatch.timer`) | Every 6 hours (00:00/06:00/12:00/18:00 UTC) | `investments/my-trader/balance-sheet-watch-report.md` |
| <a id="liquidity-watch"></a>[↑](#daily-read) **Liquidity Watch** | Polls two sources neither Repo Watch nor Balance Sheet Watch cover: the Treasury Fiscal Data API's Treasury General Account (TGA) daily closing balance, and the Fed's weekly H.4.1 bank reserve balance (via the FRB_h41_xml.zip release, no FRED key needed). A draining TGA injects liquidity similarly to QE even with zero balance-sheet growth; reserves are the confirming read on whether the system overall is gaining or losing liquidity. TGA only alerts on a drawdown ≥ $100B (a rising TGA never alerts); reserves alert on a week-over-week |change| ≥ $50B in either direction. **WhatsApp only when a source has new data to report, or on a total fetch failure — not every 6-hourly poll**, since TGA updates daily and reserves update weekly. | VPS systemd (`second-brain-mytrader-liquiditywatch.timer`) | Every 6 hours (00:00/06:00/12:00/18:00 UTC), but only notifies on genuinely new data | `investments/my-trader/liquidity-watch-report.md` |

## Manual / on-demand only

Every command below runs on the VPS via `scripts/invoke_investments.ps1` — **never**
run a package locally with `uv run --directory investments/<pkg> ...`; that talks to a
local `investments.db` that no longer exists and would silently recreate an empty one,
undoing the 2026-08-23 fix.

| Tool | What it does | Command | Output |
|------|--------------|---------|--------|
| **my-trader Find** | Conversational ticker assessment (7 checks + Briefs Finance score) | `invoke_investments.ps1 -Package my-trader -Command "find --ticker TICKER"` | Terminal only (ephemeral) |
| **my-trader watchlist ops** | Add/remove/move a watchlist ticker, or flag one for the "Keep an eye on" block at the top of `watchlist.md` | `-Package my-trader -Command "watchlist-add / watchlist-remove / watchlist-move-bucket / watchlist-watch --ticker X --note '...' / watchlist-unwatch --ticker X ..."` | DB row + regenerates `holdings.md`/`watchlist.md` |
| **my-trader holding ops** | Record a buy/sell | `-Package my-trader -Command "holding-buy / holding-sell ..."` | DB row + regenerates `holdings.md`/`watchlist.md` |
| **my-trader snapshot** | Regenerate markdown from the DB | `-Package my-trader -Command "snapshot"` | `investments/my-trader/holdings.md`, `watchlist.md` |
| **my-trader sync-candidates** | Pull new Briefs Finance recs into staging | `-Package my-trader -Command "sync-candidates"` | `investments/my-trader/synced-candidates-pending-review.md` |
| **my-trader gold-backtest** | Force a fresh gold backtest | `-Package my-trader -Command "gold-backtest"` | `investments/my-trader/gold-outlook.md` |
| **Cash-Value Scan (on-demand)** | Same US + ASX net-cash screen (net cash ≥ 50% of market cap + positive operating cash flow), right now | `-Package my-trader -Command "cash-value-scan"` | `investments/my-trader/cash-value-report.md` |
| **Earnings Deterioration Watch (on-demand)** | Same daily holdings-only earnings-deterioration check, right now | `-Package my-trader -Command "scan-earnings-watch"` | `investments/my-trader/earnings-watch-report.md` |
| **my-trader price-check list (read-only)** | Show current price checks + their status, without changing anything (to add/remove/change a ticker, edit `price-check-list.md` directly, or ask Claude to) | `-Package my-trader -Command "price-check-list"` | Terminal only |
| **Price Check (on-demand)** | Syncs `price-check-list.md`, then runs the same 4-hourly price-crossed check right now | `-Package my-trader -Command "scan-price-check"` | `investments/my-trader/price-check-report.md` |
| **Repo Watch status (read-only)** | Lists tracked NY Fed Repo operations + trailing 3-day rolling total, without polling | `-Package my-trader -Command "repo-watch-status"` | Terminal only |
| **Repo Watch (on-demand)** | Same 6-hourly NY Fed Repo Operations API poll, right now | `-Package my-trader -Command "scan-repo-watch"` | `investments/my-trader/repo-watch-report.md` |
| **Balance Sheet Watch status (read-only)** | Lists tracked NY Fed SOMA Treasury/MBS outright operations + trailing 7-day rolling purchase/sale totals, without polling | `-Package my-trader -Command "balance-sheet-watch-status"` | Terminal only |
| **Balance Sheet Watch (on-demand)** | Same 6-hourly NY Fed SOMA Treasury + Agency MBS API poll, right now | `-Package my-trader -Command "scan-balance-sheet-watch"` | `investments/my-trader/balance-sheet-watch-report.md` |
| **Liquidity Watch status (read-only)** | Lists tracked TGA closing balance + reserve balance observations, without polling | `-Package my-trader -Command "liquidity-watch-status"` | Terminal only |
| **Liquidity Watch (on-demand)** | Same 6-hourly TGA + Fed H.4.1 poll, right now — only pings WhatsApp if a source has new data or both sources fail | `-Package my-trader -Command "scan-liquidity-watch"` | `investments/my-trader/liquidity-watch-report.md` |
| **Render liquidity timers (on-demand)** | Regenerates all three (Repo Watch + Balance Sheet Watch + Liquidity Watch) `.timer` files from `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` — run after changing that config value, then redeploy all three unit files | `-Package my-trader -Command "render-liquidity-timers"` | `scripts/systemd/second-brain-mytrader-repowatch.timer`, `second-brain-mytrader-balancesheetwatch.timer`, `second-brain-mytrader-liquiditywatch.timer` |
| **my-trader IBKR sync** | Diff real IB Gateway positions against tracked holdings — fetch is local (IB Gateway only runs here), diff/write happens on the VPS | `uv run --directory investments/my-trader python -m mytrader.main sync-ibkr [--apply]` (this one stays local — see `ibkr-setup-guide.md`) | Terminal report; `--apply` writes DB corrections + stages new positions |
| **Goat sector scan (on-demand)** | Same sector-rotation ranking, without the 150DMA holdings check | `-Package goat -Command "scan-sectors"` | `investments/goat/sector-ranking.md`, `sector-candidates-pending-review.md` |
| **Goat industry scan (on-demand)** | Same industry-rotation ranking + breakout candidate staging (39 of 143 Finviz industries with a dedicated ETF, 6-month window), right now | `-Package goat -Command "scan-industries"` | `investments/goat/industry-ranking.md`, `industry-candidates-pending-review.md` |
| **Goat live-check (on-demand)** | Same intraday 150DMA check, right now | `-Package goat -Command "check-live"` | WhatsApp alert only |
| **Goat heartbeat scan (on-demand)** | Same daily US+LSE+ASX sector-gated scan, right now | `-Package goat -Command "scan-heartbeat"` | `investments/goat/heartbeat-candidates-pending-review.md` |
| **Goat industry heartbeat scan (on-demand)** | Same daily industry-breakout-gated stock scan, right now; `--industries "Semiconductors,Oil & Gas Equipment & Services"` bypasses the gate | `-Package goat -Command "scan-industry-heartbeat [--industries \"A,B\"]"` | `investments/goat/industry-heartbeat-candidates-pending-review.md` |
| **Goat ETF heartbeat scan (on-demand)** | Same daily unconditional 57-ticker ETF universe scan, right now | `-Package goat -Command "scan-etf-heartbeat"` | `investments/goat/etf-heartbeat-candidates-pending-review.md` |
| **Goat rotation history query (on-demand, read-only)** | Prints JSON snapshot history for a scope — no DB writes, no notification; feeds an on-demand Claude Code Artifact chart on request | `-Package goat -Command "query-rotation-history --scope sector\|industry [--ticker X] [--days N]"` | Terminal only (ephemeral) |
| **Goat DMA breakout scan** | On-demand discovery scan (also runs daily) | `-Package goat -Command "scan-dma-breakout"` | `investments/goat/dma-breakout-candidates-pending-review.md` |
| **Goat hated-industries scan (on-demand)** | Same severity gate + narrative + fundamentals-divergence check, right now | `-Package goat -Command "scan-hated-industries"` | `investments/goat/hated-industries-report.md` |
| **Goat insider scan (on-demand)** | Same OpenInsider scan, right now | `-Package goat -Command "scan-insiders"` | `investments/goat/insider-scan-report.md` |
| **Goat Hormuz risk scan (on-demand)** | Strait of Hormuz war-risk check — not on a timer, manual only | `-Package goat -Command "scan-hormuz"` | `investments/goat/hormuz-risk-report.md` |
| **Goat promote/dismiss candidate** | Move a staged Goat candidate into my-trader's real watchlist, or discard it | `-Package goat -Command "promote-candidate --ticker TICKER"` / `"dismiss-candidate --ticker TICKER"` | Watchlist DB row (promote only) |
| **Briefs Finance ingest** | Ingest a PDF report into the scoring pipeline | `-Package briefs-finance -Command "ingest ..."` (scp the PDF up first if it's local — see `.claude/skills/investments/SKILL.md`) | DB only |
| **Briefs Finance backtest** | Backtest historical recommendations | `-Package briefs-finance -Command "backtest"` | DB only |
| **Briefs Finance score** | Compute 0–100% likelihood scores | `-Package briefs-finance -Command "score"` | DB only |
| **Briefs Finance assess / context / stats / excluded** | Full assessment / sector+macro context / track record / exclusion list | `-Package briefs-finance -Command "assess --ticker TICKER [--output markdown]"` / `"context"` / `"stats"` / `"excluded"` | Terminal by default; `--output markdown` writes to `investments/briefs-finance/assessments/` |
| **Fourteen Crash Signals (on-demand)** | Same daily check, right now | `-Package fourteen-signals -Command "daily-check"` | `investments/fourteen-crash-signals-daily-check/crash-signals-report.md` |
| **Fourteen Crash Signals: record bond yield** | Manually record a bond yield for Marker #12 (no live source exists) | `-Package fourteen-signals -Command "record-bond-yield TICKER YIELD_PCT [--cusip CUSIP]"` | DB only |
| **Superinvestor Filings scan (on-demand)** | Both legs (US EDGAR + India BSE SAST) right now; `--edgar-only` / `--india-only` to restrict | `-Package superinvestor-filings -Command "scan"` | `investments/superinvestor-filings/superinvestor-filings-report.md` |
| **Superinvestor Filings resolve-ciks** | Print `(entity name, CIK)` pairs EDGAR full-text search returns for a tracked filer's name — for manual `config.py` editing, never writes | `-Package superinvestor-filings -Command "resolve-ciks"` | Terminal only |
| **AI-Resistant Moat Scan (on-demand)** | Same daily scan (universe slice + seed + staged, blended quant/qualitative 0–100, stages ≥ 80), right now | `-Package ai-resistant-moat-scanner -Command "scan"` | `investments/ai-resistant-moat-scanner/moat-scan-report.md` + `moat-candidates-pending-review.md` |
| **AI-Resistant Moat promote/dismiss candidate** | Move a staged AI-moat candidate into my-trader's real watchlist (`source="ai_resistant_moat"`, thesis in notes), or discard it | `-Package ai-resistant-moat-scanner -Command "promote-candidate --ticker TICKER"` / `"dismiss-candidate --ticker TICKER"` | Watchlist DB row + regenerates `watchlist.md` (promote only) |

Full invocation is `.\scripts\invoke_investments.ps1` from the repo root — table rows
above show only the `-Package`/`-Command` args for brevity.

## <a id="cashvalue-scan"></a>Cash-Value Scan — how it works + tuning [↑](#daily-read)

**The idea.** A deep-value / Graham-style screen: find companies where the cash pile
(after subtracting *all* debt) is large relative to what the whole company costs, so
you're effectively buying the operating business at a steep discount and getting the
balance-sheet cash on top. Built 2026-08-26 (`.agent/plans/cash-value-scanner.md`);
tuned the same day after the first run at the original 0.80 threshold found nothing.

**Two universes, both re-tested precisely via yfinance every run:**
- **US** — scraped from the Finviz screener with a coarse Price/Cash prefilter
  (`FINVIZ_SCREENER_FILTERS`, ~500 names/day). Finviz watermarks tickers for
  unauthenticated scrapers by doubling the first character (`AAPL`→`AAAPL`);
  `finviz_screener._descramble_ticker` undoes it.
- **ASX** — the S&P/ASX 200 constituent list from Wikipedia (all 200, `.AX`).
  Deliberately not wider — ASX large-caps rarely trade at cash value, and a full
  board scrape would be too many nightly yfinance calls.

**The precise test (per ticker, in `mytrader/cash_value_scan.py`):**
- `net_cash = totalCash − totalDebt` (yfinance bundles IFRS 16 leases into
  `totalDebt` — kept, it's the conservative number).
- Qualifies if `net_cash / marketCap ≥ CASH_VALUE_RATIO_THRESHOLD` **and**
  `operatingCashflow > 0` (annual-statement fallback when `.info` lacks the field).
  Free cash flow is shown and gets a `negative FCF` tag but is **not** a filter —
  positive OCF with negative FCF is usually growth capex, not cash burn.
- The ratio is currency-consistent per company (both figures in the listing
  currency), so no FX math; dollar columns are labelled with each row's currency.
- Excludes Financials + Real Estate (net cash is meaningless for a bank/REIT) and
  runs the shared ethical filter (defense contractors dropped, `BA`/`PLTR` tagged
  `REVIEW:`).

**Output.** One ranked Markdown table (by `Net cash / mcap`, desc) at
`investments/my-trader/cash-value-report.md` — overwritten every run, advisor notes
only, no staging / watchlist-add / alerts. Header carries a **Last run** date + a
count of how many scanned names returned balance-sheet data. Row tags: `held` /
`watchlist` (matched against the real DB, read-only), `micro` (small market cap),
`shrinking revenue`, `negative FCF`, `REVIEW:`.

**Failure handling.** yfinance rate-limits hard if you run the scan several times in
quick succession (a throttled lookup is silently indistinguishable from "no data",
so names just vanish). Guards: a small delay between lookups
(`CASH_VALUE_FETCH_DELAY_SECONDS`); the ASX 200 is used as a rate-limit tripwire —
if fewer than `CASH_VALUE_DEGRADED_ASX_MIN_FRACTION` of its constituents return data
the run is **DEGRADED** and the previous report is kept with a banner rather than
blanked; if the Finviz scrape fails outright the previous report is kept with a
`STALE` banner; if only the ASX scrape fails the US report still writes with a note.
The systemd timer has **no `Persistent=`** — a missed day is fine, and a catch-up
run right after a manual one just gets throttled.

**Tweakable config** — all in `investments/my-trader/mytrader/config.py`:

| Constant | Now | What it does |
|----------|-----|--------------|
| `CASH_VALUE_RATIO_THRESHOLD` | `0.50` | **The headline knob.** Min `net_cash / marketCap` to qualify. 0.50 = "market prices the whole business at ~50c on the dollar." Raise toward 0.80–1.0 for near-net-net only (found 0 names); lower toward 0.33 for a looser, noisier list. |
| `CASH_VALUE_MICRO_CAP_TAG_USD` / `_AUD` | `50M` / `75M` | Market cap below which a row gets the `⚠ micro` tag (never dropped, just flagged as thinner/riskier). |
| `CASH_VALUE_EXCLUDED_SECTORS` | Financial(s) / Financial Services / Real Estate | Sectors dropped before the test. Matches Finviz, GICS/Wikipedia, and yfinance wording. |
| `CASH_VALUE_REPORT_MAX_ROWS` | `60` | If more than this qualify, show the top N by ratio and note the overflow count. |
| `CASH_VALUE_FETCH_DELAY_SECONDS` | `0.2` | Pause between per-ticker yfinance lookups (~700/run) to ease off Yahoo's rate limit. Adds ~2.5 min to a run. |
| `CASH_VALUE_DEGRADED_ASX_MIN_FRACTION` | `0.20` | If fewer than this fraction of ASX 200 constituents return balance-sheet data, the run is treated as rate-limited (DEGRADED) and the previous report is kept. Healthy runs clear ~0.7+. |
| `FINVIZ_SCREENER_FILTERS` | `fa_pc_u3,geo_usa,sh_avgvol_o100,sh_price_o1` | The coarse US prefilter (Price/Cash < 3, US-listed, avg vol > 100K, price > $1). P/C < 3 safely contains any true net-cash positive. |
| `FINVIZ_MAX_PAGES` / `FINVIZ_REQUEST_DELAY_SECONDS` | `40` / `0.5` | Scrape safety cap + courtesy delay between the ~25 sequential page fetches. |

The cash-flow gate (`operatingCashflow > 0`, FCF as a tag not a filter) is a one-line
rule in `compute_cash_value_metrics`, not a config constant — change it there if you
want OCF+FCF back or an OCF margin floor.

## <a id="ai-moat-scan-how"></a>AI-Resistant Moat Scan — how it works + tuning [↑](#daily-read)

**The idea.** Find the next Salesforce: a public company whose software is embedded so
deeply in its customers' operations that the ROI of building an AI replacement doesn't
make sense (system of record, switching costs, ecosystem lock-in, regulatory
entrenchment, workflow breadth, mission criticality). Built 2026-09 from
`.agent/plans/ai-resistant-moat-scanner.md`. **Dated caveat:** the rubric
(`RUBRIC_VERSION`, currently `2026-09b`) encodes a 2026 view of what AI can cheaply
rebuild — revisit it periodically; bumping `RUBRIC_VERSION` re-scores every cached
name. (`2026-09b` = first-live-run tuning: the anti-signal guidance was tightened so
the rubric only flags material weaknesses, and the per-anti-signal penalty was halved
— the first run put even Salesforce at qual 53 because routine competitive boilerplate
maxed the penalty.)

**Two universes:**
- **Screened** — one coarse Finviz screen per target sector
  (`cap_midover,fa_grossmargin_o60,geo_usa,sh_avgvol_o100,sec_<sector>`, sectors
  technology / healthcare / financial / communicationservices / industrials), then
  filtered client-side to `MOAT_TARGET_INDUSTRIES` (Finviz can't OR industries in
  `f=`). Cached in `moat_universe_cache` for 7 days with a stale-fallback.
- **Seed** — 30 curated known-embedded-moat names (`MOAT_SEED_TICKERS`: CRM, NOW,
  INTU, VEEV, TYL, ADSK, FICO, MSCI …), re-scored every day so the scan is anchored
  even if the Finviz screen drifts.

Each run scores **1/5 of the screened universe** (rotating by calendar date) **+ all
seed names + all currently-staged names**.

**The blended score (0–100, `0.5*quant + 0.5*qualitative`):**
- **Quant** (`quant.py`, pure over yfinance `.info` + revenue history) — six ramped
  sub-metrics: gross margin, FCF margin, operating margin, Rule of 40, revenue
  durability (worst annual YoY over ~4 yrs of `income_stmt`; degrades to neutral below
  3 years), and disclosed recurring-revenue %. Plus up to +5 disclosure bonus for
  strong disclosed NRR / growing RPO / low logo churn. Below `$2B` market cap or no
  gross margin → no score.
- **Qualitative** (`qualitative.py`) — one LLM extraction call (nullable NRR / RPO /
  churn / customer count, "not disclosed → null, never guessed") + one LLM rubric call
  (six 0–10 sub-scores + anti-signals + a one-line thesis) against the latest 10-K's
  Item 1 / 1A. Cached per `(ticker, accession_number, rubric_version)` — a same-day
  re-run or an unchanged filing costs zero LLM calls. A failed rubric call → `None` →
  quant-only row, never staged (no fabricated 50).

**Staging.** A fresh name scoring ≥ `MOAT_STAGE_THRESHOLD` (80) that isn't held /
watchlisted / already staged goes into `moat_pending_candidates` and fires one
WhatsApp + toast "AI-Resistant Moat Alert". Held / watchlisted names are scored and
shown (tagged) but never staged. Ethical filter: `DEFENSE_TICKERS` dropped entirely,
`BA`/`PLTR` shown with a `REVIEW:` tag. `promote-candidate` writes the one deliberate
cross-package row into my-trader's watchlist.

**Tweakable config** — all in `investments/ai-resistant-moat-scanner/ai_resistant_moat_scanner/config.py`:

| Constant | Now | What it does |
|----------|-----|--------------|
| `MOAT_STAGE_THRESHOLD` | `80.0` | **The headline knob.** Blended score at/above which a fresh name is staged + alerted. Start conservative; loosen after the first live run (cash-value's 0.80 → 0.50 precedent). |
| `MOAT_BLEND_QUANT_WEIGHT` | `0.5` | Quant vs qualitative weight in the blend (qualitative = `1 - this`). |
| `MOAT_QUANT_WEIGHTS` | dict, sums to 1.0 | Relative weight of the six quant sub-metrics. |
| `MOAT_UNIVERSE_SLICES` | `5` | Fraction of the screened universe scored per day (1/N, rotating). Seed + staged names are every day regardless. |
| `MOAT_FINVIZ_SECTOR_SCREENS` | 5 sector strings | The coarse Finviz screens. Verified live at build; a wrong token → smaller/empty screened universe, seed list still carries the scan. |
| `MOAT_SEED_TICKERS` | 30 names | Curated embedded-moat anchor list. |
| `MOAT_ANTI_SIGNAL_PENALTY_EACH` / `_CAP` | `4.0` / `16.0` | Points knocked off the qualitative half per rubric-flagged anti-signal, and the max total. Halved from `8.0`/`30.0` after the first live run (see `RUBRIC_VERSION` note). |
| `MOAT_SEC_REQUEST_DELAY_SECONDS` / `_RETRY_BACKOFF_SECONDS` | `0.7` / `8.0` | Pause before every SEC EDGAR request + the extra wait before one retry on a throttled (None) response. Raised from `0.2` after the first run got ~35/46 names throttled to "no 10-K". |
| `RUBRIC_VERSION` | `"2026-09b"` | Bump when the rubric prompt changes — invalidates every cached qualitative sub-score. |

## <a id="repo-watch-how"></a>Repo Watch — how it works + tuning [↑](#daily-read)

**The idea.** Shaun flagged (2026-12-07) that the Fed injected ~$98.83B via Repo
operations over Nov 27–Dec 1 2026 ($23.15B + $41.67B + $34.01B — live-confirmed
against this same API), and the market rallied on it; a daily/weekly cadence would
have surfaced that too late to act on. Built same day, `mytrader/repo_watch.py`.

**Data source.** The NY Fed's public Markets Data API,
`https://markets.newyorkfed.org/api/rp/repo/all/results/last/10.json` — no scraping,
no auth. Response shape (live-confirmed, not assumed): `{"repo": {"operations": [...]}}`,
each entry carrying `operationId` / `operationDate` / `operationType` (`"Repo"` vs
`"Reverse Repo"`) / `term` / `totalAmtAccepted`. Published same-day, shortly after each
operation closes (~08:15/08:30 and ~13:30/13:45 ET) — a 6-hourly poll comfortably
catches it. **Injections only** — Reverse Repo (draining) operations are filtered out
entirely, per Shaun's explicit "just injections."

**Dedupe + rolling total.** Every Repo-type operation polled (not just alert-worthy
ones) is upserted into `repo_watch_operations` keyed by `operation_id` — the API's
"last 10" window overlaps every poll, so re-seeing the same operation never
double-alerts. That same table is the source for the trailing 3-day rolling total
shown in both the report and the WhatsApp alert, for context (not itself a trigger).

**Alert.** Unlike every other scanner in this codebase, this one does NOT stay silent
on a clean run — Shaun explicitly wants confirmation the tool fired every single poll
(2026-12-10), so exactly one WhatsApp message goes out every 6 hours regardless of
outcome: a single operation's `totalAmtAccepted` at/above `REPO_WATCH_ALERT_THRESHOLD_USD`
fires "⚠️ FED REPO INJECTION — ELEVATED" ($15B+), bumping to
"🚨🚨 FED REPO INJECTION — LARGE 🚨🚨" at `REPO_WATCH_LARGE_THRESHOLD_USD` ($30B+);
otherwise a quiet "✅ Repo Watch — no injections found" with the rolling total for
context. A failed API fetch sends its own "⚠️ Repo Watch — check failed" message
rather than going silent, so a dead run is never mistaken for a quiet one.

**Tweakable config** — all in `investments/my-trader/mytrader/config.py`:

| Constant | Now | What it does |
|----------|-----|--------------|
| `REPO_WATCH_ALERT_THRESHOLD_USD` | `$15B` | **The headline knob.** Single-operation accepted amount at/above which a WhatsApp alert fires. Below this is treated as routine baseline. |
| `REPO_WATCH_LARGE_THRESHOLD_USD` | `$30B` | Bumps the alert to the more urgent "LARGE" tier/emoji — doesn't change whether it fires, only how loud it reads. |
| `REPO_WATCH_ROLLING_WINDOW_DAYS` | `3` | Trailing window summed for context in the report + alert. Matches the Nov 27–Dec 1 2026 event that prompted this tool. |
| `REPO_WATCH_API_URL` | `.../last/10.json` | How many most-recent operations to pull per poll — comfortably covers a 6-hourly cadence (typically ~2 ops/day). |

## Notes on the schedule mismatch (resolved 2026-09-28)

my-trader Monitor used to run on this Windows machine via Task Scheduler
(`SecondBrain-MyTraderMonitor`) instead of the VPS's own matching timer, to
avoid double-running the same check from two places. That local task
repeatedly missed its 7:30am trigger (laptop asleep/on battery/off at that
hour), silently going days without a fresh `my-trader-report.md`/`gold-
outlook.md` or a WhatsApp alert for anything that crossed a threshold that
day. Migrated to the VPS: `second-brain-mytrader-monitor.timer` is now
enabled there (was previously deliberately disabled) and
`SecondBrain-MyTraderMonitor` is disabled on Windows. `deploy.ps1`'s timer
stop/start list includes it now too.
