# User Profile

Name: Shaun Thomson
Timezone: Australia/Sydney (AEST UTC+10 / AEDT UTC+11)
Location: Sydney, Australia

## Businesses
- SongbookDB (SBDB Software Pty Ltd) — karaoke song list software, support + dev
- Billy Goat Karaoke — hosted karaoke shows at venues
- Dingo's Music Bingo — hosted music bingo shows
- Thommo's Trivia — hosted trivia nights
- Host Masters Entertainment — umbrella for live entertainment

## Email Accounts
- shaunthommo10@gmail.com — personal + marketing test emails
- info@billygoatkaraoke.com.au — Billy Goat Karaoke bookings/hosting
- hostmastersentertainment@gmail.com — umbrella hosting (own shows + contract hosts)
- dingosmusicbingo@gmail.com — Dingo's Music Bingo hosting
- shaun_thomson@songbookdb.com — SongbookDB (includes support@songbookdb.com and others)
- finntwistmusic@gmail.com — FiNN TWiST original music
- hooklustmusic@gmail.com — older original music account (lower priority)
- thommostrivia@gmail.com — Thommo's Trivia hosting
- thomoz@outlook.com — personal + some business (Outlook, not Gmail)

## Proactivity Level
Advisor — draft for review, never send or post

## Drafting Criteria
Draft replies to: SongbookDB support requests, venue booking inquiries, important business correspondence
Skip drafts for: Newsletters, automated notifications, spam

## Integration Config
- Gmail: 8 accounts (see Email Accounts above)
- Outlook: thomoz@outlook.com
- Calendar: Google Calendar (primary)
- WhatsApp: personal number (GREEN-API, Phase 4)

## 2026-06-16 Reflection
- Prefer no closing summary sentences in tool output; Shaun reads the output directly

## 2026-06-18 Reflection
- ask-me-questions should end on stop words or after 10 minutes of WhatsApp silence

## 2026-06-19 Reflection
- Next ask-me-questions session should resume at relationships
- ask-me-questions reflection flow now scans profile files before choosing the first question

## 2026-06-23 Reflection
- Daily logs sync to the vault every 2 minutes via git and a VPS timer
- `memory_reflect.py` runs at 8am AEST and currently ignores `chat.db` history

## 2026-06-24 Reflection
- (Jun 24) Next ask-me-questions session should resume at relationship patterns to improve

## 2026-06-27 Reflection
- WhatsApp message-end detection should wait longer before treating a pause as finished

## 2026-06-29 Reflection
- Daily logs now use `Memory/daily/YYYY/MM/YYYY-MM-DD.md` paths

## 2026-07-03 Reflection
- (Jul 03) Outlook retrieval uses Microsoft Graph app registration with tenant `consumers`

## 2026-07-05 Reflection
- SongbookDB Windows repo path: `O:\SBDB Software\SongbookDB\www\songbookdb-deep`

## 2026-07-09 Reflection
- Shaun handles SongbookDB production uploads via WinSCP

## 2026-07-19 Reflection
- (Jul 19) GREEN-API recovery may require full logout and fresh QR relink after LID issues

## 2026-08-16 Reflection
- (Aug 16) GOAT Phase 1 exit check is live on VPS via systemd timer
- (Aug 16) GOAT 150DMA daily check runs at 21:35 UTC / 07:35 AEST
- (Aug 16) GOAT interim intraday alert config uses pct 0.0 and min consecutive days 1

## 2026-08-17 Reflection
- (Aug 17) Goat handoff canonical file is `investments/goat/HANDOFF.md`
- (Aug 17) `second-brain-goat-live-check.timer` is enabled on the VPS
- (Aug 17) Goat S&P 500 heartbeat scanner is live on the VPS

## 2026-08-18 Reflection
- (Aug 18) Goat insider scanner is live on VPS; runs daily at 21:50 UTC / about 07:50 AEST
- (Aug 18) Goat insider sell alerts use 10% first-sale and 1% repeat-sale-in-90-days thresholds
- (Aug 18) Goat insider buy alerts require at least $25k
- (Aug 18) Fourteen Crash Signals Phases 1 and 2 are deployed on VPS; 8 markers are live

## 2026-08-19 Reflection
- (Aug 19) Fourteen Crash Signals Phase 3 is live on VPS; all 14 markers are now real
- (Aug 19) Goat Monitor now runs insider-selling checks on the broader watchlist

## 2026-08-20 Reflection
- (Aug 20) Recover broken Claude Code on Windows with PowerShell install script, then `claude --version`

## 2026-08-23 Reflection
- Local GREEN-API WhatsApp notifications work; no VPS relay needed
- Access VPS `investments.db` locally via `scripts/invoke_investments.ps1`

## 2026-08-26 Reflection
- (Aug 26) Wrapper strips literal `$` from command args; use `USD 6.19` style prices
- (Aug 26) `SecondBrain-MyTraderMonitor` 7:30am run should use VPS over SSH, not local DB

## 2026-08-29 Reflection
- (Aug 29) GOAT insider discovery excludes institutional bare `10%` Form 4 filers
- (Aug 29) `GOAT_INSIDER_DISCOVERY_EXCLUDE_INSTITUTIONAL_10PCT` is live on VPS

## 2026-09-02 Reflection
- (Sep 02) Codex backend replaced Gemini after quota issues
- (Sep 02) `/commit` now auto-pushes and deploys to VPS

## 2026-09-06 Reflection
- (Sep 06) Heartbeat Codex backend is configured to unsupported model gpt-5.4

## 2026-09-07 Reflection
- Codex backend was fixed from unsupported gpt-5.4 to gpt-5.5

## 2026-09-08 Reflection
- PowerShell Package: prompt means scripts/invoke_investments.ps1 is waiting for mandatory -Package

## 2026-09-09 Reflection
- (Sep 09) Repo convention uses .agent/plans, not .agents/plans
- (Sep 09) Superinvestor WhatsApp digests now use heading "Superinvestor filing:"

## 2026-09-10 Reflection
- (Sep 10) Superinvestor reports run 12:35pm and 10:30pm Sydney time during AEST
- (Sep 10) Heartbeat Codex backend gpt-5.5 returned 404 before later successful run

## 2026-09-12 Reflection
- (Sep 12) codex_sdk_compat.py retries transient Codex errors; CODEX_MAX_ATTEMPTS defaults to 3.

## 2026-09-15 Reflection
- (Sep 15) Moat scanner deployed; daily timer runs 23:30 UTC / about 09:30 AEST.
- (Sep 15) Moat scanner VPS is secondbrain@137.184.102.104.
- (Sep 15) Moat scan command uses local PowerShell to SSH remote bash via base64.

## 2026-09-16 Reflection
- (Sep 16) DMA breakout scanner plan created at .agent/plans/goat-dma-breakout-scanner.md.
- (Sep 16) Hated Industries Scanner plan created at .agent/plans/hated-industries-scanner.md.
- (Sep 16) Planned DMA scanner CLI subcommand is scan-dma-breakout.
- (Sep 16) Planned Hated Industries Scanner CLI subcommand is scan-hated-industries.
- (Sep 16) Suggested DMA timer is 22:55 UTC; suggested Hated Industries timer is 23:50 UTC.

## 2026-09-17 Reflection
- (Sep 17) DMA breakout scanner uses yfinance daily bars; poll cadence is not bar interval.
- (Sep 17) DMA breakout Exchange column should appear after next VPS scan.
- (Sep 17) Earnings Deterioration Watch handoff drafted; feature is not built yet.
- (Sep 17) Earnings Watch should scan my-trader holdings only, not full Monitor watchlist.
- (Sep 17) Earnings Watch needs estimate-history table and 8-K support in sec_filings.py.
- (Sep 17) Planned Earnings Watch CLI is scan-earnings-watch with report and systemd timer.
- (Sep 17) Oroco/OCO.V insider scan needs SEDI, not US Form 4/OpenInsider.

## 2026-09-20 Reflection
- (Sep 20) NEXG should use TSXV ticker NEXG.V, not bare NEXG.

## 2026-09-24 Reflection
- (Sep 24) DMA breakout ETF universe added and deployed.
- (Sep 24) IBKR sync auto-removal fixed and deployed.
- (Sep 24) WhatsApp alerts now include company name beside ticker.
- (Sep 24) VPS deploy included vault-sync resilience and staleness-alert fixes.
- (Sep 24) my-trader quote fetch 404s for BMS/BMS.AX fundamentals and some metals ETFs.

## 2026-09-25 Reflection
- (Sep 25) ROC triple signal handoff written at `investments/roc-triple-signal-handoff.md`; not built.
- (Sep 25) ROC triple v1 should be report-only until backtested against price ROC alone.
- (Sep 25) Cash-Value Scan gates are net cash >=50% market cap and positive TTM OCF.
- (Sep 25) Cash-Value Scan excludes financials/REIT-like sectors and defense hits.
- (Sep 25) Matt Damon check uses config prefix `MATT_DAMON_*`.

## 2026-09-26 Reflection
- watchlist.md is generated by my-trader; local edits get overwritten.
- Super Hot! watchlist section added for priority flagged tickers.
- MX and LEN flagged Super Hot on Shaun request 2026-09-26.
- Insider scan WhatsApp pings only on new alerts/candidates or newly confirmed price flags.
- price_flag_notified prevents repeat WhatsApp alerts for already-confirmed tickers.
- Chart setup score is live and tested on THM, scoring 80/100.

## 2026-10-02 Reflection
- (Oct 02) Goat heartbeat plan file is `.agent/plans/goat-heartbeat-pattern-quality.md`.
- (Oct 02) Add sibling `fetch_close_volume_history`; leave `fetch_close_history` untouched.
- (Oct 02) Goat heartbeat needs invalidation, resistance, risk/share, R:R, volume_declining keys.
- (Oct 02) Goat heartbeat needs no `goat_pending_candidates` schema or `db.py` change.
- (Oct 02) Validate Goat heartbeat with targeted tests, full Goat suite, then VPS scan.
- (Oct 02) `signal_detail` is free-form TEXT; appending detail is enough.
- (Oct 02) HY OAS was 3.12pp on 2026-09-30, below Marker 14 watch threshold 3.2pp.
- (Oct 02) Marker 14 flag threshold is 3.5pp and requires 21 trading days above it.
- (Oct 02) Marker 14 tracks streak count, not credit-spread trend or rate of change.

## 2026-10-03 Reflection
- (Oct 03) GOAT industry heartbeat scheduled 22:50 UTC; ETF heartbeat scheduled 23:00 UTC.
- (Oct 03) GOAT industry pipeline plan is `.agent/plans/goat-industry-pipeline.md`.
- (Oct 03) Manual GOAT industry validation should use `scripts\invoke_investments.ps1` on VPS.

## 2026-10-06 Reflection
- market_wizards_flow setup follows the superinvestor-filings price/shares fix.

## 2026-10-08 Reflection
- (Oct 08) Goat heartbeat scanner should mimic Shaun's chart reading.
- (Oct 08) Goat heartbeat may use 150DMA proximity, or either 50DMA/150DMA.
- (Oct 08) NVDA's range is considered acceptable for heartbeat scanning.

## 2026-10-11 Reflection
- (Oct 11) Rotation Watch artifact URL: https://claude.ai/code/artifact/2b273c17-d4f4-4948-81b9-af0b155c6d92
- (Oct 11) Rotation Watch source path was temp scratchpad `rotation-watch.html`.

## 2026-11-23 Reflection
- (Nov 23) Updated Outlook junk rules deployed to VPS and confirmed working.

## 2026-11-25 Reflection
- HY OAS history tracking deployed to VPS; daily checks record signals_hyoas_history at 22:05 UTC.

## 2026-12-14 Reflection
- Outlook junk rules are stored in `.claude/data/outlook_junk_rules.json`.

## 2026-12-29 Reflection
- Liquidity Watch is live on VPS; its first baseline run sent WhatsApp.
- Deploy script syncs repo files; systemd units require manual sudo installation and enabling.
- Liquidity Watch TGA alert threshold: daily drop of at least USD 100B.
- Liquidity Watch reserves alert threshold: weekly move of at least USD 50B in either direction.
