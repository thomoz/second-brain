# Feature: Liquidity Watch (Treasury General Account + Bank Reserves)

The following plan should be complete, but it's important to validate documentation and
codebase patterns and task sanity before implementing. Pay special attention to naming
of existing utils/types/models — import from the right files.

## Feature Description

A new scheduled scanner in the `my-trader` package that polls two public sources Repo
Watch and Balance Sheet Watch don't cover — the Treasury General Account (TGA) daily
closing balance and the Fed's weekly H.4.1 "Reserve balances with Federal Reserve
Banks" figure — and flags genuinely large moves in either as a liquidity signal
distinct from (and a confirming cross-check on) the other two tools. Unlike those two,
this tool only sends WhatsApp when a source actually has new data to report, not every
6-hourly poll, since TGA updates once a day and reserves update once a week.

Source handoff: `investments/tga-reserves-watch-handoff.md` (read it in full before
starting — it documents live-confirmed API shapes, the reasoning behind the design, and
the open questions this plan resolves). Companion tools: `repo_watch.py` and
`balance_sheet_watch.py` (built from `.agent/plans/balance-sheet-watch.md`) in the same
package — mirror their structure wherever this plan doesn't call out a deliberate
difference.

## User Story

As Shaun (sole user, advisor-mode only)
I want a tool that tells me when the Treasury's cash account is draining unusually fast
(liquidity-adding, QE-like effect even with zero Fed balance-sheet growth) or when bank
reserve levels move by an unusual amount in a week (the confirming read on whether the
system overall is gaining or losing liquidity)
So that I have the full three-part picture — repo plumbing, actual SOMA purchases, and
TGA/reserves — without being pinged every 6 hours about numbers that haven't changed
since sources this slow-moving don't update that often.

## Problem Statement

Repo Watch covers repo plumbing and Balance Sheet Watch covers actual SOMA Treasury/MBS
purchases, but two other levers move system liquidity without necessarily showing up in
either: a draining Treasury General Account injects liquidity into markets similarly to
QE even with zero balance-sheet growth, and bank reserve levels (published in the same
weekly H.4.1 release as the Fed's balance sheet) are the actual confirming read on
whether all of this is net adding or draining liquidity. Both were flagged as a "common
blind spot" Shaun wants closed.

## Solution Statement

Build `mytrader/liquidity_watch.py`, polling two independent sources every 6 hours
(shared `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` cadence, even though neither source
updates that fast):

- **TGA**: Treasury Fiscal Data API's `operating_cash_balance` endpoint, filtered to
  `account_type == "Treasury General Account (TGA) Closing Balance"`. Live-confirmed
  this session (2026-12-21) this is a daily series with a ~1-business-day publication
  lag (field quirk: `open_today_bal` carries the day's **closing** balance despite its
  name).
- **Reserves**: the Fed's weekly H.4.1 release, machine-readable via
  `FRB_h41_xml.zip`. Live-confirmed this session (downloaded and parsed the real zip,
  not just the release's HTML page) the exact series to read is
  `SERIES_NAME="RESH4R_XAW_N.WW"` with `COMPONENT="RBFRB"` and `SERIESTYPE="A"`
  ("week average" per its own `<common:AnnotationText>` — this is the FRED `WRESBAL`
  series) inside `H41_data.xml`. **This resolves the handoff's open question #1 (XML
  vs. FRED key) and its "confirm the exact XML tag/series ID" note** — no FRED API key
  needed, the XML zip has it. A sibling series with the same `COMPONENT`/different
  `SERIESTYPE` ("L", Wednesday point level) exists in the same file and must NOT be
  used — its values don't match the live-published headline number (verified: the "A"
  series' latest value matched the Fed's own published $2,995,713M for the week ended
  2026-12-16 exactly; the "L" series did not).

Each poll inserts at most one new row per source into `liquidity_watch_observations`
(dedupe key: `(source, as_of_date)`), computing `delta_vs_prior_usd` against that
source's previously-stored latest observation. **Notification is gated on new data**
(Shaun's explicit answer, 2026-12-21): WhatsApp fires only when a run sees a TGA
`record_date` or an H.4.1 release week it has never stored before — not every poll.
**Exception, resolved by this plan rather than re-asked**: if both sources fail to
fetch, the run still notifies — a dead run must never read as a quiet one, the same
principle Repo Watch's and Balance Sheet Watch's own notify docstrings already state,
and nothing in Shaun's "notify on new data" answer was about suppressing failure
alerts.

Alert direction is asymmetric between the two sources (this plan's own finding, not
just a mirror of the other tools): **TGA only alerts on a drawdown** (a falling
balance — liquidity-adding — matching Repo Watch's "injections only" scoping
precedent; a rising TGA is logged for context but never alert-eligible).
**Reserves alerts on the absolute week-over-week change in either direction**
— both a rise and a fall are a meaningful confirming signal per the handoff's own
framing ("rising = more liquidity... falling = QT biting").

Thresholds (both starting values, tune after 2-4 weeks of real data — same precedent
as every other scanner in this codebase):
- `TGA_DAILY_DRAWDOWN_ALERT_USD = $100B` — live-sampled Sept-Dec 2026 TGA closing
  balances show most daily drawdowns cluster $10-37B, but three separate ~$88-90B
  drawdowns recur on a clear monthly pattern (2026-10-01, 2026-10-30, 2026-12-01) —
  routine month-boundary Treasury disbursement activity, not a QE-style event. $100B
  sits clearly above that recurring ~$90B ceiling so the alert doesn't fire every
  month.
- `RESERVES_WEEKLY_CHANGE_ALERT_USD = $50B` — live H.4.1 data for the four weeks
  ended 2026-11-25 through 2026-12-16 shows changes of -$16.0B, -$58.2B, +$86.9B,
  +$3.4B. The +$86.9B week (ended 2026-12-09) is independently reported in financial
  media as ~96% driven by a TGA drawdown that same week — exactly the kind of
  TGA-driven move this tool's reserves leg exists to confirm. $50B sits above the
  "routine" $20-30B band the handoff cited but below the live-observed $58B/$87B
  TGA-driven swings, so a real TGA-driven week like the one just sampled would still
  trigger the confirming reserves alert.

Extends the existing `render_liquidity_timers.py` generator (built for Repo Watch +
Balance Sheet Watch) to also produce `second-brain-mytrader-liquiditywatch.timer` — no
new frequency constant, `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` already covers all three
tools by name.

## Feature Metadata

**Feature Type**: New Capability
**Estimated Complexity**: Medium
**Primary Systems Affected**: `investments/my-trader` package (`mytrader/` module,
`db.py`, `main.py`, `config.py`, `render_liquidity_timers.py`), `scripts/systemd/`,
`scripts/deploy.ps1`, `investments/TOOLS.md`
**Dependencies**: `requests` (already a dependency); stdlib `zipfile`, `io`,
`xml.etree.ElementTree` (no new external libraries — the H.4.1 zip needs unzip + XML
parsing, both stdlib)

---

## CONTEXT REFERENCES

### Relevant Codebase Files — READ THESE BEFORE IMPLEMENTING

- `investments/tga-reserves-watch-handoff.md` (full file) — Why: the original spec;
  has the live-confirmed TGA JSON response shape. Its H.4.1 XML open question is
  superseded by this plan's own live-confirmed finding above (series name/component/
  type) — don't re-derive it, don't use FRED/a new API key.
- `investments/my-trader/mytrader/balance_sheet_watch.py` (full file, 283 lines) — Why:
  the most recent and most structurally similar companion tool (two independent
  sources, partial-tolerant fetch, per-source ok flags). Mirror `_today_sydney()`
  (lines 43-47), the `fetch_*` never-raises pattern (lines 50-84), the
  `sys.path.insert` notification-import trick (lines 234-239), and the module
  docstring style (lines 1-28). **Do NOT mirror its every-run notify gating** — that's
  the one deliberate behavioral difference this plan makes, see Solution Statement.
- `investments/my-trader/mytrader/repo_watch.py` (full file, 172 lines) — Why:
  `fetch_recent_repo_operations` (35-51) for the simpler single-source fetch shape;
  its notify docstring ("a dead run isn't mistaken for a quiet one") is the direct
  justification for this plan's failure-always-notifies exception.
- `investments/my-trader/mytrader/config.py` lines 820-864 — Why: the exact Balance
  Sheet Watch + `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` block to mirror immediately
  below (add the new block right after line 858, before the shared-interval constant;
  update that constant's comment to say "three tools" and name Liquidity Watch). Also
  read lines 1-14 for `MY_TRADER_DIR`.
- `investments/my-trader/mytrader/db.py` lines 194-210 (table DDL inside
  `init_mytrader_tables`) and lines 880-959 (the full Balance Sheet Watch query
  block, end of file) — Why: exact schema + query patterns to mirror, adapted for a
  `(source, as_of_date)` composite-key dedupe instead of a single `operation_id`.
- `investments/my-trader/mytrader/main.py` lines 448-492 (`cmd_balance_sheet_watch_status`,
  `cmd_scan_balance_sheet_watch`, `cmd_render_liquidity_timers`), lines 609-635
  (subparser registration), lines 684-688 (dispatch dict) — Why: exact CLI wiring
  pattern; this plan adds two new cmd functions + two subparsers + two dispatch
  entries in the same style, and extends the render-liquidity-timers help text.
- `investments/my-trader/mytrader/render_liquidity_timers.py` (full file, 54 lines) —
  Why: the `_TIMERS` list (lines 22-29) is a plain list of 3-tuples — add the third
  tuple for Liquidity Watch, update the module docstring's "two" → "three" tools, no
  other change needed (the function already iterates the list generically).
- `investments/my-trader/mytrader/tests/test_balance_sheet_watch.py` (full file) —
  Why: `_FakeResponse`/`_mock_both`-style HTTP mocking convention
  (`monkeypatch.setattr("requests.get", ...)`) and the notify-header-selection test
  shape (lines 188-219) to mirror, adapted for this tool's two independent fetch
  functions (one JSON, one zip+XML — the zip fetch needs its own fake-response shape
  carrying `.content` bytes, not `.json()`, see GOTCHA below).
- `investments/my-trader/mytrader/tests/conftest.py` (full file) — Why: `db_conn`
  fixture (lines 19-26) — use it, don't hand-roll a connection. No new autouse
  fixture needed (this module's only I/O is two `requests.get` calls, both directly
  mockable per-test).
- `scripts/systemd/second-brain-mytrader-balancesheetwatch.service` (full file) — Why:
  exact `.service` file shape to mirror (`ExecStart=... scan-liquidity-watch`, log
  `liquidity_watch_runs.log`).
- `scripts/deploy.ps1` lines 17-41 (`$TIMERS` array) — Why: already lists
  `second-brain-mytrader-repowatch.timer` and `...-balancesheetwatch.timer` (this is
  the "stop during deploy, since these run inside the repo working tree" list, not a
  copy-unit-files list) — add `"second-brain-mytrader-liquiditywatch.timer"` alongside
  them.
- `investments/TOOLS.md` lines 34-35 (Daily Read table), 65-66 (Automated table),
  89-91 (on-demand commands table) — Why: Balance Sheet Watch's rows are the pattern
  to copy; note Balance Sheet Watch did **not** get its own "how it works" detail
  section (only Repo Watch has one, line 246) — Liquidity Watch doesn't need one
  either, stay consistent with the lighter Balance Sheet Watch precedent.
- `investments/my-trader/DEPLOY-balance-sheet-watch.md` (full file) — Why: the
  pasteable `&&`-chained SSH install-block pattern to copy
  ([[feedback_manual_command_chaining]]).

### New Files to Create

- `investments/my-trader/mytrader/liquidity_watch.py` — core module (fetch TGA, fetch
  reserves, run, render, write, notify).
- `investments/my-trader/mytrader/tests/test_liquidity_watch.py` — unit tests.
- `scripts/systemd/second-brain-mytrader-liquiditywatch.service` — hand-written,
  mirrors the Balance Sheet Watch `.service` file, `ExecStart=... scan-liquidity-watch`,
  log `liquidity_watch_runs.log`.
- `scripts/systemd/second-brain-mytrader-liquiditywatch.timer` — **generated** by
  `render_liquidity_timers.py` after this plan's third-tuple addition, not
  hand-written.
- `investments/my-trader/DEPLOY-liquidity-watch.md` — one-time manual sudo install
  block for the new timer/service pair (the other two are already deployed —
  this doc is just for the new pair, unlike Balance Sheet Watch's doc which installed
  two pairs at once).

### Patterns to Follow

**Fetch functions never raise** — same `requests.get(..., timeout=...)`, check
`status_code != 200` → return `None`, wrap in bare `try/except Exception: return
None`. TGA's fetch returns `list[dict] | None`; reserves' fetch returns
`dict | None` (a single `{"as_of_date": ..., "value_usd": ...}` observation, not a
list — there's only ever one "latest" reserves figure per poll, unlike TGA/Balance
Sheet Watch's multi-row "last N" responses).

**Dedupe is composite-key, not single-ID** — `(source, as_of_date)` is the natural
key (no per-event ID exists for either source, per the handoff). `INSERT OR IGNORE`
still applies, just against a 2-column primary key instead of one.

**Delta computed at insert time, not via a rolling-window query** — unlike Repo
Watch/Balance Sheet Watch's `SUM()`-over-a-window queries, this tool only ever needs
the single most-recent-prior observation per source to compute
`delta_vs_prior_usd = new_value - prior_value`. Read that prior row BEFORE inserting
the new one (same ordering discipline as Balance Sheet Watch's
has-seen-before-insert pattern, db.py:132-133 equivalent in `balance_sheet_watch.py`).

**Config block placement** — new block goes directly after the Balance Sheet Watch
block in `config.py` (after line 858), before `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS`
(which then needs its own comment updated to reflect three tools, not two).

**CLI dispatch** — same thin `cmd_*` shape as every other scheduled job: open
connection, call `run_*`, write report, close connection, call `notify()`, print a
one-line summary. Register both `liquidity-watch-status` (read-only) and
`scan-liquidity-watch` subparsers.

**Report rendering** — plain markdown string builder, `config.LIQUIDITY_WATCH_REPORT_PATH.write_text(...)`. Always include a "what this is" explainer + advisor-notes-only
disclaimer, matching the other two tools' report headers.

**Notification three/four-state shape, but gated differently** — build the body the
same way (`send_toast_notification` + `send_whatsapp_notification` via the
`Path(__file__).resolve().parent.parent.parent.parent / ".claude" / "scripts"`
sys.path trick, copy exactly from `balance_sheet_watch.py` lines 234-239), but call
`notify()` from `run_liquidity_watch`'s caller (`cmd_scan_liquidity_watch`) **only
when** `result["should_notify"]` is `True` — compute that flag inside
`run_liquidity_watch` itself (`new_tga or new_reserves or not result["ok"]`) so the
gating logic lives in one tested place, not duplicated in `main.py`.

---

## IMPLEMENTATION PLAN

### Phase 1: Config + DB Foundation

**Tasks:**
- Add the `liquidity_watch` config block to `mytrader/config.py` (after the Balance
  Sheet Watch block, before the shared interval constant).
- Update `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS`'s comment to name all three tools.
- Add `liquidity_watch_observations` table DDL to `db.py`'s `init_mytrader_tables`.
- Add the four `db.py` accessor functions (has_seen / get_latest / insert /
  get_recent).

### Phase 2: Core Implementation

**Tasks:**
- Implement `fetch_tga_closing_balance()` (Treasury Fiscal Data API, JSON).
- Implement `fetch_reserve_balance()` (H.4.1 zip download + stream-parse via
  `iterparse`, early-break once the target series is fully read).
- Implement `run_liquidity_watch(conn)`: fetch both sources independently, compute
  each one's delta-vs-prior and new-data flag, insert, apply the asymmetric alert
  rules (TGA drawdown-only, reserves either-direction), compute `should_notify`.
- Implement `render_liquidity_watch_report`.
- Implement `write_report`.
- Implement `notify` (covers: both-failed, TGA-only-new, reserves-only-new,
  both-new, with a degraded-leg note when exactly one source failed to fetch but the
  other had new data to report).

### Phase 3: Integration

**Tasks:**
- Wire `cmd_liquidity_watch_status` / `cmd_scan_liquidity_watch` into `main.py`,
  register both subparsers, add both to the dispatch dict.
- Add the third tuple to `render_liquidity_timers.py`'s `_TIMERS` list; update its
  module docstring.
- Hand-write `second-brain-mytrader-liquiditywatch.service`.
- Run `render-liquidity-timers` once locally to regenerate all three `.timer` files
  for commit (confirms the existing two are unaffected, produces the new third one).
- Add `"second-brain-mytrader-liquiditywatch.timer"` to `scripts/deploy.ps1`'s
  `$TIMERS` array.
- Add Liquidity Watch's row to `investments/TOOLS.md` (Daily Read table, Automated
  table, on-demand commands table).
- Write `investments/my-trader/DEPLOY-liquidity-watch.md`.

### Phase 4: Testing & Validation

**Tasks:**
- Unit tests for TGA fetch + delta computation (including the first-ever observation
  for a source, where there is no prior row — `delta_vs_prior_usd` must be `None`,
  not raise or default to `0.0` in a way that reads as a real zero-change week).
- Unit tests for the H.4.1 XML parse against a small synthetic zip fixture (don't
  ship or fetch the real 127MB file in tests).
- Unit tests for dedupe (`(source, as_of_date)` round-trip).
- Unit tests for the asymmetric alert rules (TGA rise never alerts, TGA drawdown at/
  above threshold alerts; reserves rise AND fall both alert at/above threshold).
- Unit tests for `should_notify` gating: no new data from either source → False;
  new data from either source → True; both sources fail → True (the exception).
- Unit test for `render_liquidity_timers` now producing three files including the
  new one.

---

## STEP-BY-STEP TASKS

### UPDATE `investments/my-trader/mytrader/config.py`

- **IMPLEMENT**: New block immediately after line 858 (end of Balance Sheet Watch
  block), before `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS`:
  ```python
  TGA_API_URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance"
  FED_H41_XML_URL = "https://www.federalreserve.gov/releases/h41/data/FRB_h41_xml.zip"
  LIQUIDITY_WATCH_REPORT_PATH = MY_TRADER_DIR / "liquidity-watch-report.md"
  TGA_DAILY_DRAWDOWN_ALERT_USD = 100_000_000_000.0  # single-day TGA fall at/above this triggers a WhatsApp alert -- clearly above the observed ~$90B recurring monthly-disbursement ceiling (2026-10-01/10-30/12-01)
  RESERVES_WEEKLY_CHANGE_ALERT_USD = 50_000_000_000.0  # week-over-week |change| at/above this triggers a WhatsApp alert -- above the "routine" $20-30B band, below the live-observed $58B/$87B TGA-driven swings so a real TGA-driven week still confirms here
  ```
- **PATTERN**: Comment-block style of lines 821-852 (Balance Sheet Watch's block) —
  include the full "why/when/live-confirmed" prose from this plan's Solution
  Statement above the constants (the XML series-name finding, the TGA monthly-pattern
  finding, the reserves-swing finding, and the asymmetric-alert-direction rule).
- **UPDATE**: the existing `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` comment (currently
  says "Shared across Repo Watch + Balance Sheet Watch") to say "Shared across Repo
  Watch, Balance Sheet Watch + Liquidity Watch" and note Liquidity Watch's two
  sources don't update faster than their own native cadence regardless of this value.
- **GOTCHA**: Don't reuse `BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS` or add a new
  rolling-window constant — this tool has no rolling window, only a single
  prior-observation delta per source.
- **VALIDATE**: `uv run --directory investments/my-trader python -c "from mytrader import config; print(config.TGA_DAILY_DRAWDOWN_ALERT_USD, config.RESERVES_WEEKLY_CHANGE_ALERT_USD)"`

### UPDATE `investments/my-trader/mytrader/db.py`

- **IMPLEMENT**: Table DDL inside `init_mytrader_tables`'s existing multi-statement
  string (right after `balance_sheet_watch_operations`, before the closing `"""`):
  ```sql
  CREATE TABLE IF NOT EXISTS liquidity_watch_observations (
      source              TEXT NOT NULL,
      as_of_date          TEXT NOT NULL,
      value_usd           REAL NOT NULL,
      delta_vs_prior_usd  REAL,
      fetched_at          TEXT NOT NULL,
      PRIMARY KEY (source, as_of_date)
  );
  ```
- **IMPLEMENT**: Four functions, appended at the end of `db.py` (after line 959):
  `has_seen_liquidity_observation(conn, source, as_of_date)`;
  `get_latest_liquidity_observation(conn, source) -> sqlite3.Row | None` (ORDER BY
  `as_of_date` DESC LIMIT 1 — the row to diff the new observation against, read
  BEFORE inserting the new one);
  `insert_liquidity_watch_observation(conn, *, source, as_of_date, value_usd,
  delta_vs_prior_usd)` (plain `INSERT OR IGNORE`);
  `get_recent_liquidity_watch_observations(conn, source, limit=15)`.
- **PATTERN**: `has_seen_balance_sheet_operation`/`insert_balance_sheet_watch_operation`
  (db.py:896-922) for the shape, adapted to the two-column key.
- **GOTCHA**: `get_latest_liquidity_observation` must run and have its result stored
  in a local variable **before** `insert_liquidity_watch_observation` runs for that
  same source in the same call to `run_liquidity_watch` — otherwise the "prior"
  observation you diff against is the one you just inserted, making every delta
  `0.0`. Same ordering class of bug as the has-seen-before-insert discipline in
  `balance_sheet_watch.py`.
- **GOTCHA**: `delta_vs_prior_usd` is `None` (SQL `NULL`), not `0.0`, when
  `get_latest_liquidity_observation` returns nothing (the very first observation ever
  stored for that source) — a `0.0` would be indistinguishable from a real
  no-change week/day when read back later.
- **VALIDATE**: `uv run --directory investments/my-trader python -m pytest mytrader/tests/test_db.py -q`

### CREATE `investments/my-trader/mytrader/liquidity_watch.py`

- **IMPLEMENT**: `fetch_tga_closing_balance() -> list[dict] | None` —
  `requests.get(config.TGA_API_URL, params={"filter": "account_type:eq:Treasury General Account (TGA) Closing Balance", "sort": "-record_date", "page[size]": "10"}, timeout=30)`
  (pass brackets via the `params` dict, not a hand-built query string — `requests`
  percent-encodes them correctly, resolving the handoff's `%5B%5D` concern cleanly).
  Returns `data.get("data", [])` or `None` on any failure/non-200.
- **IMPLEMENT**: `fetch_reserve_balance() -> dict[str, Any] | None` —
  `requests.get(config.FED_H41_XML_URL, timeout=60)` (longer timeout, ~8.7MB
  download), then `zipfile.ZipFile(io.BytesIO(r.content))`, open member
  `"H41_data.xml"`, stream-parse with `xml.etree.ElementTree.iterparse(f, events=("start", "end"))`.
  Track a boolean "in our target series" by checking, on each `start` event where the
  tag (after stripping the `{namespace}` prefix via `elem.tag.rsplit("}", 1)[-1]`)
  equals `"Series"`, whether `elem.get("SERIES_NAME") == "RESH4R_XAW_N.WW"` and
  `elem.get("COMPONENT") == "RBFRB"` and `elem.get("SERIESTYPE") == "A"`. While inside
  that series, on each `end` event for tag `"Obs"`, overwrite a `latest` dict with
  `{"as_of_date": elem.get("TIME_PERIOD"), "value_usd": float(elem.get("OBS_VALUE")) * 1_000_000}`
  (file lists observations oldest-to-newest, so the last one seen before the series
  closes is the current release's figure). Call `elem.clear()` on every `end` event
  to bound memory, and `break` out of the loop once the target series' closing `end`
  event fires — **don't parse the remaining ~73% of the ~1.68M-line file** once the
  one series you need is fully read. Return `latest` (or `None` if never found or on
  any exception).
- **IMPLEMENT**: `run_liquidity_watch(conn) -> dict[str, Any]` — fetch both sources
  independently (`tga_ok`/`reserves_ok`). For TGA: if fetched rows non-empty, take
  `rows[0]` (API already sorts `-record_date`), parse `record_date` +
  `float(rows[0]["open_today_bal"])` → value in **millions**, convert to dollars
  (`* 1_000_000`). Check `has_seen_liquidity_observation(conn, "tga", record_date)`
  — if already seen, `new_tga = False`; else read
  `get_latest_liquidity_observation(conn, "tga")` first, compute delta, insert, set
  `new_tga = True`. Alert only if `new_tga` and `delta < 0` (a drawdown) and
  `abs(delta) >= config.TGA_DAILY_DRAWDOWN_ALERT_USD`. For reserves: same shape
  (source `"reserves"`), alert only if `new_reserves` and
  `abs(delta) >= config.RESERVES_WEEKLY_CHANGE_ALERT_USD` (either sign). Compute
  `should_notify = new_tga or new_reserves or not (tga_ok or reserves_ok)`. Return a
  dict with `ok`, `tga_ok`, `reserves_ok`, `new_tga`, `new_reserves`,
  `tga_alert` (bool), `reserves_alert` (bool), `tga_observation`/`reserves_observation`
  (the latest row data or `None`), `should_notify`.
- **PATTERN**: `balance_sheet_watch.run_balance_sheet_watch` (lines 97-154) for the
  overall "fetch both independently, track per-source ok, don't let one leg's
  failure blank the run" shape — but note this tool's dedupe/delta logic per source
  is simpler (no loop over many ops, just the single newest row each poll).
- **IMPORTS**: `from . import config, db`; `import requests`, `import io`,
  `import zipfile`, `import xml.etree.ElementTree as ET` — the latter three only
  inside `fetch_reserve_balance` (matches this codebase's lazy-import-in-fetch-
  function convention).
- **GOTCHA**: The TGA API's `page[size]=10` can return **fewer than 10** rows if
  it's early in the API's data window, and the first row isn't guaranteed to be a
  *new* `record_date` vs. what's already stored — always run the
  `has_seen_liquidity_observation` check, don't assume the sort order plus "did we
  see this run before" are the same thing.
- **VALIDATE**: `uv run --directory investments/my-trader python -m pytest mytrader/tests/test_liquidity_watch.py -q`

- **IMPLEMENT**: `render_liquidity_watch_report(conn, result)` — markdown with: an
  explainer paragraph distinguishing this from Repo Watch / Balance Sheet Watch by
  name; a run-date header; the latest TGA closing balance + its delta-vs-prior
  (framed as "draining" if negative, "building" if positive); the latest reserves
  figure + its delta-vs-prior; a recent-observations table per source (pulling from
  `get_recent_liquidity_watch_observations`); a "New Alerts This Run" section; and —
  if either source failed to fetch — an explicit "TGA (or Reserves) data unavailable
  this run" line.
- **PATTERN**: `render_balance_sheet_watch_report` (balance_sheet_watch.py:160-219)
  for structure/tone.
- **VALIDATE**: covered by the same pytest run above (assert report string contains
  expected substrings).

- **IMPLEMENT**: `write_report(conn, result)` — one-liner, mirrors
  `balance_sheet_watch.write_report` exactly, using `config.LIQUIDITY_WATCH_REPORT_PATH`.

- **IMPLEMENT**: `notify(result)` — only called by `cmd_scan_liquidity_watch` when
  `result["should_notify"]` is `True` (the gating lives in `run_liquidity_watch`'s
  return value, not inside `notify` itself — keep `notify` a pure "given this
  already-decided-to-notify result, build and send the right message" function,
  easier to unit test). States: (1) both sources failed → "⚠️ Liquidity Watch —
  check failed"; (2) `tga_alert` or `reserves_alert` → "🚨 Liquidity Watch — large
  move detected" body naming which source(s) alerted and by how much; (3) new data
  arrived but neither crossed its threshold → "✅ Liquidity Watch — new data, no
  alert" quiet body showing both latest figures/deltas for context; call out a
  degraded leg (one source failed to fetch while the other had new data) with a
  one-line note in any of these bodies, same style as Balance Sheet Watch's
  `degraded_note`.
- **PATTERN**: `balance_sheet_watch.notify` (lines 228-283) — copy the
  `sys.path.insert`/import trick verbatim; this tool has fewer states to cover
  since the "nothing new, don't even call notify" case is handled by the caller,
  not by a fourth branch inside `notify` itself.
- **VALIDATE**: unit test asserting the right header string for each of the three
  states `notify` itself can produce (failed / alert / quiet-with-new-data) — the
  "don't call notify at all" case is tested at the `run_liquidity_watch` /
  `should_notify` level instead, not inside `notify`.

### UPDATE `investments/my-trader/mytrader/render_liquidity_timers.py`

- **IMPLEMENT**: Add a third tuple to `_TIMERS` (line 22-29):
  `("second-brain-mytrader-liquiditywatch", "my-trader Liquidity Watch Timer", "second-brain-mytrader-liquiditywatch.service")`.
- **UPDATE**: module docstring's "Repo Watch + Balance Sheet Watch" → "Repo Watch,
  Balance Sheet Watch + Liquidity Watch"; no other code change needed, the function
  body already iterates `_TIMERS` generically.
- **VALIDATE**: `uv run --directory investments/my-trader python -m mytrader.main render-liquidity-timers` then inspect all three written `.timer` files by hand — confirm the pre-existing two are byte-identical to before (only the new third file is new).

### UPDATE `investments/my-trader/mytrader/main.py`

- **IMPLEMENT**: `cmd_liquidity_watch_status(args)` — read-only, lists recent
  observations per source + their deltas (mirror
  `cmd_balance_sheet_watch_status`, lines 448-470, adapted field names).
- **IMPLEMENT**: `cmd_scan_liquidity_watch(args)` — open conn, call
  `run_liquidity_watch(conn)`, write report, close conn, call `notify(result)`
  **only if** `result["should_notify"]`, print a one-line summary that also says
  whether a WhatsApp message was sent this run (so a quiet run is visibly
  distinguishable from a notifying one in the terminal, not just in the WhatsApp
  history).
- **ADD**: two subparsers (`liquidity-watch-status`, `scan-liquidity-watch`) near the
  existing Balance Sheet Watch subparsers (after line 630, before the
  `render-liquidity-timers` subparser or after it — keep all four liquidity-tool
  subparsers grouped together for discoverability).
- **UPDATE**: `render-liquidity-timers` subparser's help text to say "all three"
  instead of "both".
- **ADD**: two new dispatch dict entries (`"liquidity-watch-status"`,
  `"scan-liquidity-watch"`) near line 688.
- **PATTERN**: lines 448-492, 609-635, 684-688.
- **VALIDATE**: `uv run --directory investments/my-trader python -m mytrader.main --help` (confirm both new subcommands listed)

### CREATE `investments/my-trader/mytrader/tests/test_liquidity_watch.py`

- **IMPLEMENT**: For the TGA leg, mirror `test_balance_sheet_watch.py`'s
  `_FakeResponse`/`monkeypatch.setattr("requests.get", ...)` convention with a
  `_FakeResponse.json()` method. For the reserves leg, build a **small synthetic**
  zip fixture in a test helper (not the real 127MB file): use `zipfile.ZipFile` in
  write mode against an `io.BytesIO`, write a minimal `H41_data.xml` member
  containing just one `<kf:Series SERIES_NAME="RESH4R_XAW_N.WW" ... COMPONENT="RBFRB"
  ... SERIESTYPE="A" ...>` block with 2-3 `<frb:Obs TIME_PERIOD="..." OBS_VALUE="...">`
  children plus a second, deliberately-wrong series (different `SERIESTYPE` or
  `COMPONENT`) to prove the parser picks the right one — needs real namespace
  declarations on the root element for `ET.iterparse` to parse it the same way as the
  real file (copy the root-element namespace declarations straight from
  `H41_struct.xml`/`H41_data.xml`'s own header if easier than hand-rolling them).
  `_FakeResponse` for this leg needs a `.content` attribute (raw bytes), not `.json()`.
  Test cases (minimum set):
  1. First-ever TGA observation for a source → `delta_vs_prior_usd is None`, no alert
     (nothing to compare against yet).
  2. TGA drawdown at/above threshold → `tga_alert is True`, `should_notify is True`.
  3. TGA rise (even a large one) → never alerts, regardless of magnitude.
  4. Reserves rise at/above threshold → `reserves_alert is True`.
  5. Reserves fall at/above threshold (either direction) → `reserves_alert is True`.
  6. Same `(source, as_of_date)` polled twice → second call produces `new_tga`/
     `new_reserves is False`, no re-alert, no `should_notify` from that source alone.
  7. Both sources already seen (nothing new) and both still fetch fine →
     `should_notify is False` — **no WhatsApp message this run**, the core behavioral
     difference from Repo Watch/Balance Sheet Watch.
  8. Both sources fail to fetch → `ok is False`, `should_notify is True` regardless
     of there being no new data (the exception).
  9. One source fails, the other has new alert-worthy data → `should_notify is True`,
     report/notify reflect the degraded source.
  10. `notify()` header selection for its three states (failed / alert / quiet-
      with-new-data), mocking the WhatsApp/toast sends — same pattern as
      `test_balance_sheet_watch.py` lines 188-219.
- **PATTERN**: `test_balance_sheet_watch.py` (HTTP mocking + notify-header test
  shape), `conftest.py`'s `db_conn` fixture.
- **VALIDATE**: `uv run --directory investments/my-trader python -m pytest mytrader/tests/test_liquidity_watch.py -v`

### CREATE `scripts/systemd/second-brain-mytrader-liquiditywatch.service`

- **IMPLEMENT**: Mirror `second-brain-mytrader-balancesheetwatch.service` exactly,
  substituting `ExecStart=.../python -m mytrader.main scan-liquidity-watch` and log
  path `liquidity_watch_runs.log`.
- **VALIDATE**: `Get-Content` (or `cat`) the file and visually confirm against the
  Balance Sheet Watch `.service` file's shape before committing.

### UPDATE `scripts/deploy.ps1`

- **ADD**: `"second-brain-mytrader-liquiditywatch.timer"` to the `$TIMERS` array
  (line ~37), next to the existing Repo Watch / Balance Sheet Watch entries.
- **VALIDATE**: `Select-String -Path scripts/deploy.ps1 -Pattern 'liquiditywatch'` (confirm the new line is present)

### UPDATE `investments/TOOLS.md`

- **ADD**: a Daily Read row for `liquidity-watch-report.md` (copy the Balance Sheet
  Watch row's phrasing style, note the new-data-only notify behavior explicitly
  since it differs from the other two rows' "every run" phrasing).
- **ADD**: an Automated-table row (same copy-Balance-Sheet-Watch-row pattern,
  substituting thresholds/output path, and correcting "WhatsApp every run" to
  "WhatsApp only when a source has new data, or on a total fetch failure").
- **ADD**: two on-demand-commands rows (`liquidity-watch-status`,
  `scan-liquidity-watch`), mirroring lines 89-91's Balance Sheet Watch pair, and
  update the existing "Render liquidity timers" row's description to say "all three"
  tools and list the third generated filename.
- **VALIDATE**: manual read-through — confirm all new/edited rows render correctly
  as markdown tables.

### CREATE `investments/my-trader/DEPLOY-liquidity-watch.md`

- **IMPLEMENT**: One pasteable `&&`-chained SSH block (per
  [[feedback_manual_command_chaining]]): `ssh`, `cd` + `git pull`, `uv sync`,
  `sudo cp` the new `.service` + `.timer` pair only (Repo Watch's and Balance Sheet
  Watch's are already live — don't re-copy or re-enable those), `daemon-reload`,
  `enable --now` the new timer, then one `scan-liquidity-watch` run as the tool's
  first real poll.
- **VALIDATE**: n/a (manual doc) — Shaun runs this himself per CLAUDE.md's advisor-
  mode rule; do not execute `sudo` commands autonomously.

---

## TESTING STRATEGY

### Unit Tests
All new logic (fetch/delta/run/render/notify/should_notify/render_liquidity_timers)
gets direct pytest coverage using `conftest.py`'s `db_conn` fixture and
`requests.get` monkeypatch mocking — no real network calls, no real 127MB zip
download in the suite, matching every other scanner module in this codebase.

### Integration Tests
None needed beyond the unit suite — same precedent as Repo Watch / Balance Sheet
Watch (no separate integration-test tier for scanner modules in this codebase).

### Edge Cases
- First-ever observation for a source (no prior row to diff against).
- Both sources fail on the same run.
- TGA API returns a `record_date` that's already stored (re-poll inside the
  publication-lag window, same day's figure served twice).
- TGA/reserves rise vs. fall, at/below/above each threshold, independently.
- The H.4.1 zip's target series block containing zero `Obs` children (malformed/
  empty release) — `fetch_reserve_balance` must return `None`, not raise.
- `page[size]=10` TGA response returning an empty list (API/filter mismatch) —
  `fetch_tga_closing_balance` must return `[]` cleanly, `run_liquidity_watch` must
  treat that as `tga_ok = True` (fetch succeeded) but nothing new to process, not
  confuse it with a fetch failure.

---

## VALIDATION COMMANDS

### Level 1: Syntax & Style
```powershell
uv run --directory investments/my-trader ruff check mytrader/liquidity_watch.py mytrader/render_liquidity_timers.py mytrader/db.py mytrader/config.py mytrader/main.py
```

### Level 2: Unit Tests
```powershell
uv run --directory investments/my-trader python -m pytest -q
```
(full package suite — confirm zero regressions, not just the new test file)

### Level 3: Integration Tests
N/A — see Testing Strategy above.

### Level 4: Manual Validation
```powershell
.\scripts\invoke_investments.ps1 -Package my-trader -Command "render-liquidity-timers"
.\scripts\invoke_investments.ps1 -Package my-trader -Command "scan-liquidity-watch"
.\scripts\invoke_investments.ps1 -Package my-trader -Command "liquidity-watch-status"
```
Confirm `investments/my-trader/liquidity-watch-report.md` is written and reads
sensibly. Unlike Repo Watch/Balance Sheet Watch, **the first manual run SHOULD send
a WhatsApp message** (both sources will be new — nothing stored yet) — a silent
first run is a bug. Run `scan-liquidity-watch` a **second** time immediately after
and confirm it does NOT send a WhatsApp message (same-day TGA figure, same-week
reserves figure, nothing new) — that silent second run is the feature working
correctly, not a bug.

### Level 5: Additional Validation
Run `scan-liquidity-watch` against the real live Treasury Fiscal Data API and the
real live H.4.1 zip (not mocked) at least once before deploying, to catch any live
response-shape or XML-series drift since this session's research (2026-12-21) before
it reaches the VPS unattended. Pay particular attention to download/parse time for
the ~8.7MB zip — confirm it completes well within the systemd service's implicit
timeout under real VPS network conditions, not just locally.

---

## ACCEPTANCE CRITERIA

- [ ] `liquidity_watch.py` polls both TGA and reserves independently and correctly
      computes delta-vs-prior per source
- [ ] TGA only alerts on a drawdown; reserves alert on either-direction change
- [ ] WhatsApp fires only when a source has genuinely new data, OR when both sources
      fail to fetch (the one unconditional-notify exception)
- [ ] A repeated poll with no new TGA `record_date`/H.4.1 release week produces zero
      WhatsApp messages
- [ ] `render_liquidity_timers` now regenerates three `.timer` files, the two
      pre-existing ones unchanged in content
- [ ] `second-brain-mytrader-liquiditywatch.timer`/`.service` exist in the repo
- [ ] All validation commands pass with zero errors, zero regressions in the
      existing `my-trader` suite
- [ ] `TOOLS.md` and `deploy.ps1` updated
- [ ] `DEPLOY-liquidity-watch.md` written, not executed autonomously

## COMPLETION CHECKLIST

- [ ] All tasks completed in order
- [ ] Each task's validation command passed immediately after that task
- [ ] Full `my-trader` test suite passes
- [ ] No ruff errors
- [ ] Manual `invoke_investments.ps1` smoke test performed twice in a row (confirming
      both the "new data, notify" and "no new data, stay quiet" behaviors) against
      real live APIs, not the VPS — do not deploy without Shaun's go-ahead
- [ ] Acceptance criteria all met
- [ ] Shaun has reviewed the generated `.timer` file and the DEPLOY doc before any
      `sudo` command is run on the VPS

---

## NOTES

**Decisions confirmed by Shaun, 2026-12-21 (do not re-ask):**
1. Name: "Liquidity Watch" (not renamed, unlike the SOMA Watch → Balance Sheet Watch
   precedent).
2. Reserves source: the H.4.1 XML zip, no new FRED API key/secret.
3. Notify behavior: new-data-only, not every-poll.
4. TGA scope: net closing balance only for v1, no deposits/withdrawals
   sub-components.

**Resolved by this planning pass itself (research, not asked):**
- The exact H.4.1 XML series to parse (`RESH4R_XAW_N.WW` / `COMPONENT=RBFRB` /
  `SERIESTYPE=A`) — confirmed by downloading and parsing the real zip and matching
  its tail value against two independently-fetched live sources (the Fed's own
  H.4.1 HTML page and FRED's WRESBAL page), both showing $2,995,713M for the week
  ended 2026-12-16. A same-`COMPONENT` sibling series (`SERIESTYPE=L`, "Wednesday
  level") exists in the same file and does NOT match — do not use it.
- Both alert thresholds, grounded in live data pulled this session rather than a
  guess (full reasoning in the Solution Statement and the `config.py` task above).
- The failure-always-notifies exception to the new-data-only gate — not explicitly
  asked, because it follows directly from principles Shaun already stated when Repo
  Watch was built ("a dead run isn't mistaken for a quiet one") and nothing in his
  2026-12-21 answer was about suppressing failure alerts specifically.
- The TGA-drawdown-only / reserves-either-direction alert asymmetry — follows
  directly from the handoff's own framing of what each figure means, made explicit
  here so the execution agent doesn't have to re-derive it.

**Deferred (explicitly out of scope, per the original handoff):**
- No change to Repo Watch or Balance Sheet Watch themselves — purely additive.
- No debt-ceiling-specific modeling (TGA behaves unusually around debt-limit
  binds/resolutions — a known confound, not modeled in v1). Worth a note in the
  report, not a filter.
- No TGA sub-components (deposits/withdrawals) — net closing balance only.

**Threshold tuning expectation:** like every other newly-launched scanner in this
codebase, expect to revisit `TGA_DAILY_DRAWDOWN_ALERT_USD` and
`RESERVES_WEEKLY_CHANGE_ALERT_USD` after 2-4 weeks of real production data — these
are reasoned starting points from one live sample (four reserves weeks, roughly
three months of TGA days), not a backtested calibration. In particular, watch
whether the $100B TGA threshold ever fires at all in the first month — if the
monthly ~$90B pattern turns out to have a fourth/fifth recurrence even larger than
observed, the threshold may need to move up rather than down.
