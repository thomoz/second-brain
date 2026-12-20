# Feature: Balance Sheet Watch (NY Fed SOMA Treasury + Agency MBS operations)

The following plan should be complete, but it's important to validate documentation and
codebase patterns and task sanity before implementing. Pay special attention to naming
of existing utils/types/models — import from the right files.

## Feature Description

A new scheduled scanner in the `my-trader` package that polls the NY Fed's public
System Open Market Account (SOMA) Treasury and Agency MBS operation results APIs and
flags genuine Fed balance-sheet expansion (outright securities purchases — the real
QE/QT signal) as distinct from [[project_repo_watch_tool]]'s short-term repo plumbing.
Same WhatsApp-every-run confirmation behavior as Repo Watch, plus a new shared config
knob (`LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS`) and a small generator script so Shaun can
change both tools' poll cadence by editing one number instead of hand-editing two
systemd `.timer` files.

Source handoff: `investments/soma-qe-watch-handoff.md` (read it in full before starting
— it documents live-confirmed API response shapes and the reasoning behind every
threshold below; this plan resolves every "confirm with Shaun" open question it raised).

## User Story

As Shaun (sole user, advisor-mode only)
I want a tool that tells me when the Fed is actually growing its balance sheet (real
QE/QT via outright Treasury/MBS purchases or sales), separately from Repo Watch's
short-term repo plumbing, with one WhatsApp ping every poll so I know it's still alive
So that I can tell "the Fed did a routine reserve-management purchase" apart from
"the Fed is doing something that actually matters," without the two tools blurring
together in my head the way Repo Watch and this one currently do.

## Problem Statement

Repo Watch (`mytrader/repo_watch.py`, built 2026-12-07) only polls the NY Fed's
`rp/repo` endpoint — temporary, collateralized overnight/term lending that affects
reserves for days, not the Fed's actual holdings. Shaun asked (2026-12-14) whether
Repo Watch was the only thing tracking "is the government printing money" — it isn't.
There is currently zero tracking of the NY Fed's **outright** Treasury/Agency MBS
purchase and sale operations, which are the operations that permanently change SOMA
holdings (the literal balance-sheet-expansion mechanism commentators mean by "QE").

**Research finding (2026-12-20, this session, live NY Fed API data):** the Nov 27 –
Dec 1 2026 $98.83B three-day event already referenced in `repo_watch`'s own
`config.py` comments (line ~805) was a **Repo** event — it is already fully covered by
Repo Watch and is unrelated to this tool. Checking the same window on the Treasury
SOMA endpoint found no outright Treasury purchase/sale operation at all between
2026-11-20 and 2026-12-05 (nearest ops: $1.76B on 11-18, $3.51B on 11-24 — both
well inside the routine range below). **No SOMA-side threshold was breached in that
window** — worth saying to Shaun explicitly so he doesn't read the Repo Watch alert he
already got as evidence this tool would also have fired.

Live-sampled Treasury outright bill purchases (last ~20 ops, spanning several weeks)
cluster **$1.7B–$4.2B per operation**, roughly every 2-4 days — this is the Fed's
ongoing reserve-management purchase program, not stimulus-style QE. Live-sampled
Agency MBS outright operations are far smaller (tens of millions per op) and were
mostly **sales** (continuing QT) in the sampled window, with no outright purchases
observed live (the handoff's TBA-Purchase shape reference is from 2026-10-07, not in
this session's sample).

## Solution Statement

Build `mytrader/balance_sheet_watch.py`, module-for-module mirroring
`mytrader/repo_watch.py`'s structure (fetch → dedupe-insert → threshold-check →
render report → notify), polling both the Treasury and Agency MBS "last 10" results
endpoints every run, filtering to `operationType` starting with `"Outright"` (Dollar
Roll / Coupon Swap are balance-sheet-neutral and must be logged but never counted
toward a QE/QT total or an alert), and flagging:

- A **single outright purchase operation** (Treasury or MBS) at/above
  `BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD` ($6B — chosen because it sits clearly
  above the observed $1.7–4.2B routine ceiling, so it only fires on something
  genuinely larger than business-as-usual), **or**
- A **trailing rolling purchase total** (outright purchases only, Treasury + MBS
  combined) over `BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS` (7) at/above
  `BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD` ($20B — the routine run-rate is
  roughly $7–14B/week given the observed cadence, so $20B+ is a clear step-up,
  catching a *string* of routine-sized purchases that add up to something that
  matters, which is the actual pattern worth flagging per the handoff).

Both thresholds are starting values to tune after the first week of real data —
same precedent as `cash_value_scan`'s net-cash floor and the AI-Resistant Moat
Scanner's stage threshold, both tuned post-launch.

Sends exactly one WhatsApp message every run regardless of outcome — Shaun's explicit
answer this session ("Mirror repo notification — it helps me to know it's still
working"), identical three-state shape to Repo Watch (alert / clean run / fetch
failed), except a fetch "failure" here is partial-tolerant: if one of the two legs
(Treasury vs. MBS) fails to fetch, the run still proceeds using whatever leg
succeeded, with the degraded leg called out in the report and WhatsApp body — unlike
Repo Watch, there are two independent upstream endpoints here, not one, so a single
leg's outage shouldn't blank the whole run.

Also builds the shared frequency knob Shaun asked for directly ("Can't all the QE
related tools just auto look for a variable somewhere... that I can tell you to
change if needed?"): one new constant, `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` (default
`6`) in `mytrader/config.py`, plus a new `render-liquidity-timers` CLI command that
regenerates **both** `second-brain-mytrader-repowatch.timer` and
`second-brain-mytrader-balancesheetwatch.timer` from that one value. Neither timer
file is committed to the repo yet (Repo Watch's was never checked in — a gap this
plan closes at the same time, per the handoff's explicit instruction to "build and
deploy both timers together").

## Feature Metadata

**Feature Type**: New Capability
**Estimated Complexity**: Medium
**Primary Systems Affected**: `investments/my-trader` package (`mytrader/` module,
`db.py`, `main.py`, `config.py`), `scripts/systemd/`, `scripts/deploy.ps1`,
`investments/TOOLS.md`
**Dependencies**: `requests` (already a dependency, used by `repo_watch.py` /
`openinsider.py`), no new external libraries

---

## CONTEXT REFERENCES

### Relevant Codebase Files — READ THESE BEFORE IMPLEMENTING

- `investments/soma-qe-watch-handoff.md` (full file) — Why: the original spec; has the
  live-confirmed API response shapes for both endpoints including every field name
  and sub-type quirk (Specified Pool vs. TBA use different dollar-amount fields on the
  MBS side) — re-derive nothing, it's all live-confirmed there.
- `investments/my-trader/mytrader/repo_watch.py` (full file, 172 lines) — Why: this is
  the structural template. `fetch_recent_repo_operations` (lines 35-51) → mirror as two
  fetch functions. `run_repo_watch` (54-85) → mirror as `run_balance_sheet_watch`.
  `render_repo_watch_report` (88-126) → mirror for the new report. `notify` (133-172)
  → mirror the three-state WhatsApp shape, adding the degraded-leg case.
- `investments/my-trader/mytrader/config.py` lines 797-819 — Why: the exact Repo Watch
  config block to mirror immediately below (add the new block right after it, same
  file, same section style/comment density). Also read lines 1-10 for `MY_TRADER_DIR`.
- `investments/my-trader/mytrader/db.py` lines 194-200 (table DDL inside
  `init_mytrader_tables`) and lines 815-868 (the full Repo Watch query block) — Why:
  exact schema + query patterns to mirror for the new table and its accessor functions.
- `investments/my-trader/mytrader/main.py` lines 416-445 (`cmd_repo_watch_status`,
  `cmd_scan_repo_watch`) and lines 563-572, 621-622 (subparser registration + dispatch
  dict entries) — Why: exact CLI wiring pattern, including the dispatch dict Line ~602
  onward that this plan adds two (really three, with `render-liquidity-timers`) new
  entries to.
- `investments/my-trader/mytrader/tests/conftest.py` (full file) — Why: `db_conn`
  fixture (lines 19-26) is what every new test uses instead of the real
  `investments.db`; also shows the project's "never let a real network call leak into
  the suite" autouse-fixture convention — a new `balance_sheet_watch` module does NOT
  need a new autouse stub since its only I/O is `requests.get`, directly mockable
  per-test (see next item), but don't copy this pattern incorrectly into a
  module-level autouse fixture — it isn't needed here.
- `investments/my-trader/mytrader/tests/test_openinsider.py` lines 25-33 — Why:
  `monkeypatch.setattr("requests.get", lambda *a, **k: _FakeResponse(json_or_html))`
  is this codebase's established HTTP-mocking convention; `_FakeResponse` needs
  `.status_code` and `.json()` (repo_watch/balance_sheet_watch call `.json()`, not
  `.text`, so adapt `_FakeResponse` accordingly — see `requests.get` usage in
  `repo_watch.fetch_recent_repo_operations`, line 44-47, for the exact call shape
  being mocked).
- `investments/my-trader/mytrader/tests/test_price_check.py` lines 1-60 — Why: style
  reference for small, focused, table-driven unit tests against a dedupe-table module
  — **note**: `repo_watch.py` itself has **zero** test coverage anywhere in this repo,
  so there is no direct 1:1 test file to copy from for the fetch/run/notify functions
  themselves — build `test_balance_sheet_watch.py` fresh, combining this file's
  table-assertion style with `test_openinsider.py`'s HTTP-mock style.
- `scripts/systemd/second-brain-mytrader-pricecheck.timer` and `.service` (both full
  files) — Why: exact `.timer`/`.service` file shape to mirror (note `OnCalendar=*-*-*
  0/4:00:00 UTC` syntax — the new generator produces the same syntax with `6` instead
  of `4`).
- `scripts/deploy.ps1` lines 10-39 — Why: `$timersToManage`-style array (exact name
  may differ — read the surrounding code) already lists
  `"second-brain-mytrader-repowatch.timer"` (line ~36) even though that file doesn't
  exist in the repo yet — this plan finally creates it, and must add
  `"second-brain-mytrader-balancesheetwatch.timer"` alongside it in the same list.
- `investments/TOOLS.md` lines 41-64 (Automated table) and lines 11-34 (Daily Read
  table) — Why: add this tool's row to both, following the Repo Watch row (line 64)
  immediately as the pattern to copy (same column shape, same "every run regardless of
  outcome" phrasing style).
- `investments/volume-earnings-scanner/DEPLOY.md` (full file) — Why: the most recent
  example of the "manual one-time sudo install block" pattern this plan's deploy step
  also follows — copy its pasteable `&&`-chained SSH block shape
  ([[feedback_manual_command_chaining]]).

### New Files to Create

- `investments/my-trader/mytrader/balance_sheet_watch.py` — core module (fetch, run,
  render, write, notify), mirroring `repo_watch.py`.
- `investments/my-trader/mytrader/tests/test_balance_sheet_watch.py` — unit tests.
- `scripts/systemd/second-brain-mytrader-repowatch.timer` — **generated**, not
  hand-written (closing the pre-existing gap — Repo Watch has never had a committed
  timer file).
- `scripts/systemd/second-brain-mytrader-repowatch.service` — hand-written, mirrors
  `second-brain-mytrader-pricecheck.service` but `ExecStart=... python -m
  mytrader.main scan-repo-watch`, log file `repo_watch_runs.log`.
- `scripts/systemd/second-brain-mytrader-balancesheetwatch.timer` — **generated**.
- `scripts/systemd/second-brain-mytrader-balancesheetwatch.service` — hand-written,
  `ExecStart=... python -m mytrader.main scan-balance-sheet-watch`, log file
  `balance_sheet_watch_runs.log`.
- `investments/my-trader/mytrader/render_liquidity_timers.py` — the generator script
  (new CLI-dispatched module-level function, see Task list).
- `investments/my-trader/DEPLOY-balance-sheet-watch.md` (or append to an existing
  deploy doc if Shaun prefers one file — default to a new file, matching the
  volume-earnings-scanner precedent of one DEPLOY.md per newly-added tool) — the
  one-time manual sudo install block for both new timer/service pairs.

### Patterns to Follow

**Fetch functions never raise** — `requests.get(url, timeout=30)`, check
`status_code != 200` → return `None`, wrap in bare `try/except Exception: return
None`. Exact copy of `repo_watch.fetch_recent_repo_operations` (lines 35-51). Two
copies needed here (Treasury, MBS), each returning `None` independently so one leg's
outage doesn't blank the other.

**Dedupe is `INSERT OR IGNORE` keyed by `operation_id`** — the API's "last 10" window
overlaps every poll; this is the entire de-dup mechanism, no separate "seen" table.

**Config block placement** — new block goes directly after the existing Repo Watch
block in `config.py` (after line 819), same comment-density style (a multi-line
docstring-style comment block above the constants explaining why each exists, citing
the live-confirmed research and the date).

**CLI dispatch** — every scheduled job is a thin `cmd_*` function in `main.py` that:
opens a connection (`_open_conn()`), calls the module's `run_*`, writes the report,
closes the connection, calls `notify()`, prints a one-line human-readable summary.
Register both a `*-status` (read-only) and `scan-*` (does the work) subparser, exactly
like Repo Watch's pair (lines 563-572).

**Report rendering** — plain markdown string builder (`lines = [...]`, `"\n".join`),
written via `config.<X>_REPORT_PATH.write_text(..., encoding="utf-8")`. Always include
a "what this is" explainer line and an advisor-notes-only disclaimer, matching
`render_repo_watch_report` lines 93-98.

**Notification three-state shape** — `notify(result)` imports
`send_toast_notification`/`send_whatsapp_notification` via the
`Path(__file__).resolve().parent.parent.parent.parent / ".claude" / "scripts"`
sys.path trick (repo_watch.py lines 140-145) — copy exactly, this is the established
way mytrader modules reach the shared notification helpers outside the uv workspace.

---

## IMPLEMENTATION PLAN

### Phase 1: Config + DB Foundation

Add every new constant and the new table/query functions before any fetch/run logic
depends on them.

**Tasks:**
- Add the `balance_sheet_watch` config block to `mytrader/config.py`.
- Add `balance_sheet_watch_operations` table DDL to `db.py`'s `init_mytrader_tables`.
- Add the four `db.py` accessor functions (has_seen / insert / get_recent /
  get_rolling_totals).
- Add `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` to `config.py`.

### Phase 2: Core Implementation

**Tasks:**
- Implement both fetch functions in `balance_sheet_watch.py`.
- Implement the per-operation-type amount extractor (Treasury: always
  `totalParAmtAccepted`; MBS: `totalAcceptedCurrFace` if present, else
  `totalAmtAcceptedPar`, else `0.0`).
- Implement `run_balance_sheet_watch(conn)`: fetch both legs independently, insert
  every operation from both (including Dollar Roll / Coupon Swap, unfiltered, for the
  raw log), but compute `new_alerts` and rolling totals from **outright + direction
  == "P"** rows only; also compute an outright-sales rolling total for report context
  (QT side) without it driving any alert.
- Implement `render_balance_sheet_watch_report`.
- Implement `write_report`.
- Implement `notify` (three states + the degraded-single-leg case).

### Phase 3: Integration

**Tasks:**
- Wire `cmd_balance_sheet_watch_status` / `cmd_scan_balance_sheet_watch` into
  `main.py`, register both subparsers, add both to the dispatch dict.
- Implement `render_liquidity_timers.py`: reads
  `config.LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS`, writes both `.timer` files (full file
  content, not a line patch) to `scripts/systemd/` using
  `config.MY_TRADER_DIR.parent.parent / "scripts" / "systemd"` to reach the repo root.
- Wire a `render-liquidity-timers` subcommand into `main.py` (no args, dispatches to
  the above).
- Hand-write both new `.service` files (Repo Watch's, which never existed, and
  Balance Sheet Watch's).
- Run `render-liquidity-timers` once locally to produce both `.timer` files for commit.
- Add `"second-brain-mytrader-balancesheetwatch.timer"` to `scripts/deploy.ps1`'s
  managed-timers list, alongside the pre-existing (but previously orphaned)
  `"second-brain-mytrader-repowatch.timer"` entry.
- Add Balance Sheet Watch's row to `investments/TOOLS.md` (Daily Read + Automated
  tables), and fix the Repo Watch row's Output column / Manual VPS Step note now that
  its timer file finally exists in the repo.
- Write `investments/my-trader/DEPLOY-balance-sheet-watch.md` with the one-time
  pasteable SSH `&&` block (copy both new unit files to `/etc/systemd/system/`,
  `daemon-reload`, `enable --now` both timers, run both `scan-*` commands once).

### Phase 4: Testing & Validation

**Tasks:**
- Unit tests for the amount extractor (Treasury always-present field, MBS both
  sub-type shapes).
- Unit tests for dedupe (`INSERT OR IGNORE` round-trip via `has_seen_*`).
- Unit tests for the Outright-filter (Dollar Roll / Coupon Swap logged but excluded
  from rolling totals and `new_alerts`).
- Unit tests for both alert paths (single-op threshold, rolling-total threshold) and
  for "neither fires" and "one leg's fetch fails" cases.
- Unit test for `render_liquidity_timers` producing both expected `.timer` file
  contents from a monkeypatched `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS`.

---

## STEP-BY-STEP TASKS

### UPDATE `investments/my-trader/mytrader/config.py`

- **IMPLEMENT**: New block immediately after line 819 (end of Repo Watch block):
  ```python
  BALANCE_SHEET_WATCH_TSY_API_URL = "https://markets.newyorkfed.org/api/tsy/all/results/details/last/10.json"
  BALANCE_SHEET_WATCH_AMBS_API_URL = "https://markets.newyorkfed.org/api/ambs/all/results/details/last/10.json"
  BALANCE_SHEET_WATCH_REPORT_PATH = MY_TRADER_DIR / "balance-sheet-watch-report.md"
  BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD = 6_000_000_000.0
  BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD = 20_000_000_000.0
  BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS = 7

  # Shared across Repo Watch + Balance Sheet Watch. Changing this alone does NOT
  # change the deployed poll cadence -- run `render-liquidity-timers` then redeploy
  # both .timer files (see scripts/systemd/). See both tools' comment blocks above
  # for why this exists (Shaun's 2026-12-20 request for one shared frequency knob).
  LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS = 6
  ```
- **PATTERN**: Comment-block style of lines 797-814 — include the same kind of
  "why/when/live-confirmed" prose above the constants, citing this session's finding
  that no SOMA threshold was breached in the Nov27-Dec1 window (so a future reader
  doesn't assume that event informed these numbers the way it informed Repo Watch's).
- **GOTCHA**: Don't reuse `REPO_WATCH_ROLLING_WINDOW_DAYS` (3) — Treasury outright ops
  are smaller/more frequent than repo ops, 7 days is the deliberately different value.
- **VALIDATE**: `uv run --directory investments/my-trader python -c "from mytrader import config; print(config.BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD, config.LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS)"`

### UPDATE `investments/my-trader/mytrader/db.py`

- **IMPLEMENT**: Table DDL inside `init_mytrader_tables`'s existing `CREATE TABLE IF
  NOT EXISTS` multi-statement string (right after `repo_watch_operations`, before the
  closing `"""`):
  ```sql
  CREATE TABLE IF NOT EXISTS balance_sheet_watch_operations (
      operation_id        TEXT PRIMARY KEY,
      security_type       TEXT NOT NULL,
      operation_type      TEXT NOT NULL,
      operation_direction TEXT,
      operation_date      TEXT NOT NULL,
      settlement_date     TEXT,
      amount_accepted     REAL NOT NULL,
      first_seen_at       TEXT NOT NULL
  );
  ```
- **IMPLEMENT**: Four functions mirroring lines 827-868 exactly in shape:
  `has_seen_balance_sheet_operation(conn, operation_id)`;
  `insert_balance_sheet_watch_operation(conn, *, operation_id, security_type,
  operation_type, operation_direction, operation_date, settlement_date,
  amount_accepted)` (plain `INSERT OR IGNORE`, no filtering — every operation type
  gets logged); `get_recent_balance_sheet_watch_operations(conn, limit=15)`;
  `get_balance_sheet_watch_rolling_totals(conn, window_days)` returning
  `{"purchases": float, "sales": float}`, each summed with `operation_type LIKE
  'Outright%'` added to the existing `WHERE` clause from
  `get_repo_watch_rolling_total` (lines 850-868), split by `operation_direction = 'P'`
  / `'S'` respectively, using the same "N most recent **distinct dates present in the
  table**" trick (not N calendar days) for the same weekend-gap reason documented at
  lines 851-856.
- **PATTERN**: `get_repo_watch_rolling_total` (db.py:850-868) for the rolling-window
  subquery shape — reuse it twice (purchases, sales) rather than inventing a new
  windowing approach.
- **GOTCHA**: `operation_direction` is nullable (Dollar Roll / Coupon Swap carry no
  top-level direction per the handoff) — the rolling-total queries must filter
  `operation_type LIKE 'Outright%'` **and** the direction equality; don't let a NULL
  direction silently match neither bucket in a way that looks like a bug later (it's
  correct — Dollar Roll/Coupon Swap simply never counts — but leave a comment saying so
  explicitly, same density as the repo_watch comment block at db.py:818-824).
- **VALIDATE**: `uv run --directory investments/my-trader python -m pytest mytrader/tests/test_db.py -q`

### CREATE `investments/my-trader/mytrader/balance_sheet_watch.py`

- **IMPLEMENT**: `fetch_recent_treasury_operations()` / `fetch_recent_ambs_operations()`
  — each returns `data.get("treasury", {}).get("auctions", [])` /
  `data.get("ambs", {}).get("auctions", [])` or `None` on any failure.
- **IMPLEMENT**: `_extract_amount(op: dict, security_type: str) -> float` — `security_type
  == "tsy"` → `float(op.get("totalParAmtAccepted") or 0)`; `security_type == "ambs"` →
  `float(op.get("totalAcceptedCurrFace") or op.get("totalAmtAcceptedPar") or 0)`.
- **IMPLEMENT**: `run_balance_sheet_watch(conn)` — fetch both legs independently
  (track `tsy_ok`/`ambs_ok` separately); for every operation from whichever leg(s)
  succeeded: skip if no `operationId`; always `insert_balance_sheet_watch_operation`
  (every type, unfiltered); if `operationType` starts with `"Outright"` and
  `operationDirection == "P"` and `amount_accepted >= BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD`
  and this operation was newly-seen this run (not already in the table before this
  call — check `has_seen_*` **before** inserting, same ordering as
  `repo_watch.run_repo_watch` lines 73-81), append to `new_alerts`. After the insert
  loop, call `get_balance_sheet_watch_rolling_totals` and set `rolling_alert = (
  rolling["purchases"] >= BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD)`. Return
  `{"ok": tsy_ok or ambs_ok, "tsy_ok": tsy_ok, "ambs_ok": ambs_ok, "new_alerts": [...],
  "rolling": rolling, "rolling_alert": bool}`.
- **PATTERN**: `repo_watch.run_repo_watch` (lines 54-85) for the overall fetch →
  dedupe-check → insert → threshold-check loop shape.
- **IMPORTS**: `from . import config, db`; `import requests` inside the fetch
  functions (matches `repo_watch.py`'s lazy import at line 41).
- **GOTCHA**: `has_seen_balance_sheet_operation` must be checked for **every**
  operation before inserting (not just outright ones) — otherwise a Dollar Roll seen
  twice would be silently re-counted as "new" in some future feature; insert is
  `INSERT OR IGNORE` either way so this only matters for whatever "newly seen" logic
  you build on top of it later — be deliberate about it now rather than leaving it
  ambiguous.
- **VALIDATE**: `uv run --directory investments/my-trader python -m pytest mytrader/tests/test_balance_sheet_watch.py -q`

- **IMPLEMENT**: `render_balance_sheet_watch_report(conn, result)` — markdown with: an
  explainer paragraph distinguishing this from Repo Watch by name (reinforce the
  naming decision in the report text itself, since that's the whole point of the
  rename); a run-date header; both rolling totals (purchases + sales) over
  `BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS`; a combined Treasury+MBS recent-operations
  table (columns: Date | Security | Type | Direction | Amount) pulling from
  `get_recent_balance_sheet_watch_operations`; a "New Alerts This Run" section
  (single-op alerts list, plus a line noting if the rolling-total alert tripped even
  with no single new alert-worthy op); and — if either leg failed — an explicit "MBS
  (or Treasury) leg unavailable this run" line so a degraded run is visible in the
  file, not just inferred from its absence.
- **PATTERN**: `render_repo_watch_report` (repo_watch.py:88-126) for structure/tone.
- **VALIDATE**: covered by the same pytest run above (assert report string contains
  expected substrings).

- **IMPLEMENT**: `write_report(conn, result)` — one-liner, mirrors
  `repo_watch.write_report` (line 129-130) exactly, using
  `config.BALANCE_SHEET_WATCH_REPORT_PATH`.

- **IMPLEMENT**: `notify(result)` — four states: (1) both legs failed → "⚠️ Balance
  Sheet Watch — check failed"; (2) one leg failed but the other succeeded → still
  report normally on the successful leg's data, but prefix the body with a one-line
  "(Treasury|MBS leg unavailable this run)" note, no separate emoji tier needed for
  this case alone; (3) `new_alerts` non-empty or `rolling_alert` true → "🚨 Fed
  Balance Sheet — QE detected" body listing each new alert-worthy operation (date,
  security, amount) plus the rolling purchase total, and if it was the rolling total
  alone that tripped (no single new alert), say so explicitly ("rolling 7-day
  total crossed $20B — no single operation exceeded $6B"); (4) otherwise → "✅ Balance
  Sheet Watch — no QE-relevant purchases above threshold" quiet body, still showing
  the rolling total for context (same as Repo Watch's clean-run body, line 164-167).
- **PATTERN**: `repo_watch.notify` (lines 133-172) — copy the
  `sys.path.insert`/import trick (140-145) verbatim.
- **VALIDATE**: unit test asserting the right header string is chosen for each of the
  four states, mocking `send_whatsapp_notification`/`send_toast_notification`.

### CREATE `investments/my-trader/mytrader/render_liquidity_timers.py`

- **IMPLEMENT**: A single function `render_liquidity_timers() -> list[Path]` that
  builds the `.timer` file text for a small hard-coded list of
  `(timer_filename, description, requires_service)` tuples —
  `("second-brain-mytrader-repowatch", "my-trader Repo Watch Timer",
  "second-brain-mytrader-repowatch.service")` and
  `("second-brain-mytrader-balancesheetwatch", "my-trader Balance Sheet Watch Timer",
  "second-brain-mytrader-balancesheetwatch.service")` — and writes each to
  `config.MY_TRADER_DIR.parent.parent / "scripts" / "systemd" / f"{timer_filename}.timer"`,
  using `OnCalendar=*-*-* 0/{config.LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS}:00:00 UTC` and
  `Persistent=true`, matching `second-brain-mytrader-pricecheck.timer`'s exact `[Unit]`
  / `[Timer]` / `[Install]` section shape. Print each path written and the interval
  used.
- **PATTERN**: `scripts/systemd/second-brain-mytrader-pricecheck.timer` (full file) for
  the exact section/field shape to emit, substituting the computed `OnCalendar` value.
- **GOTCHA**: `MY_TRADER_DIR` is `investments/my-trader` (config.py:10) — `.parent.parent`
  from there is the repo root, so `.parent.parent / "scripts" / "systemd"` is correct;
  double-check this resolves correctly from wherever the module actually runs (it must
  work identically whether invoked locally for committing the generated files, or on
  the VPS where the path structure is the same relative shape under
  `/home/secondbrain/second-brain/`).
- **VALIDATE**: `uv run --directory investments/my-trader python -m mytrader.main render-liquidity-timers` then inspect both written `.timer` files by hand.

### UPDATE `investments/my-trader/mytrader/main.py`

- **IMPLEMENT**: `cmd_balance_sheet_watch_status(args)` / `cmd_scan_balance_sheet_watch(args)`
  mirroring `cmd_repo_watch_status`/`cmd_scan_repo_watch` (lines 416-445) exactly in
  shape, substituting the new module/table/config names.
- **IMPLEMENT**: `cmd_render_liquidity_timers(args)` — thin wrapper calling
  `render_liquidity_timers.render_liquidity_timers()`, prints a summary.
- **ADD**: two subparsers (status + scan) mirroring lines 563-572, plus one no-arg
  subparser for `render-liquidity-timers`, placed near the Repo Watch subparsers for
  discoverability.
- **ADD**: three new dispatch dict entries (`"balance-sheet-watch-status"`,
  `"scan-balance-sheet-watch"`, `"render-liquidity-timers"`) near lines 621-622.
- **PATTERN**: lines 416-445, 563-572, 602-627.
- **VALIDATE**: `uv run --directory investments/my-trader python -m mytrader.main --help` (confirm all three new subcommands listed)

### CREATE `investments/my-trader/mytrader/tests/test_balance_sheet_watch.py`

- **IMPLEMENT**: Fixtures/helpers mirroring `test_openinsider.py`'s `_FakeResponse`
  (status_code + `.json()` instead of `.text`). Test cases (minimum set, per the
  handoff's own suggested fixture list):
  1. Treasury "Outright Bill Purchase" (P) at/above threshold → single-op alert fires.
  2. Treasury "Outright ... Sale" (S, hypothetical for symmetry) → logged, counted in
     `rolling["sales"]`, never in `new_alerts`.
  3. MBS "Outright Specified Pool Sale" (S) using `totalAcceptedCurrFace` → amount
     extracted correctly, counted as a sale.
  4. MBS "Outright TBA Purchase" (P) using `totalAmtAcceptedPar` → amount extracted
     correctly, eligible for `new_alerts` if above threshold.
  5. Dollar Roll and Coupon Swap (both legs) → inserted into the table (assert via
     `get_recent_balance_sheet_watch_operations`) but excluded from both rolling
     totals and `new_alerts` even when their line-item `details` carry a P/S (use a
     fixture that includes a `details` list with a direction to prove the top-level
     filter, not the `details` rows, governs).
  6. Rolling-total-only alert: several sub-threshold purchases whose sum crosses
     `BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD` → `rolling_alert is True`,
     `new_alerts == []`.
  7. Dedupe: same `operationId` polled twice across two `run_balance_sheet_watch`
     calls → second call produces zero new alerts for that op even if still
     above-threshold (same re-poll-overlap behavior as Repo Watch).
  8. One leg's fetch returns `None` (mock raises or returns 500) → `ok is True` (other
     leg succeeded), the failed leg's flag is `False`, report/notify reflect the
     degraded state.
  9. Both legs fail → `ok is False`, `notify` chooses the failed-run header.
  10. `notify()` header selection for all four states (mock the WhatsApp/toast sends,
      assert on the header string passed in).
- **PATTERN**: `test_openinsider.py` (HTTP mocking), `test_price_check.py` (table
  assertion style), `conftest.py`'s `db_conn` fixture (use it, don't hand-roll a
  connection).
- **VALIDATE**: `uv run --directory investments/my-trader python -m pytest mytrader/tests/test_balance_sheet_watch.py -v`

### UPDATE `scripts/systemd/` (generated + hand-written files)

- **CREATE** (hand-written) `second-brain-mytrader-repowatch.service` — mirror
  `second-brain-mytrader-pricecheck.service`, `ExecStart=.../python -m mytrader.main
  scan-repo-watch`, log `repo_watch_runs.log`.
- **CREATE** (hand-written) `second-brain-mytrader-balancesheetwatch.service` — same
  shape, `ExecStart=.../python -m mytrader.main scan-balance-sheet-watch`, log
  `balance_sheet_watch_runs.log`.
- **CREATE** (generated — run the CLI command, commit the output)
  `second-brain-mytrader-repowatch.timer` and
  `second-brain-mytrader-balancesheetwatch.timer`.
- **VALIDATE**: `Get-Content` (or `cat`) all four new files and visually confirm
  against the pricecheck pair's shape before committing.

### UPDATE `scripts/deploy.ps1`

- **ADD**: `"second-brain-mytrader-balancesheetwatch.timer"` to the managed-timers
  array, next to the existing `"second-brain-mytrader-repowatch.timer"` entry
  (line ~36).
- **VALIDATE**: `powershell -NoProfile -Command "& { . { param() } ; Select-String -Path scripts/deploy.ps1 -Pattern 'balancesheetwatch' }"` (confirm the new line is present)

### UPDATE `investments/TOOLS.md`

- **ADD**: a Daily Read row for `balance-sheet-watch-report.md` (copy the Repo Watch
  row's phrasing style) and an Automated-table row (copy Repo Watch's row, line 64,
  substituting the new thresholds/cadence/output path).
- **UPDATE**: Repo Watch's own Automated-table row — its systemd link can now point at
  a real committed file instead of implicitly assuming one exists.
- **VALIDATE**: manual read-through — confirm both new rows render correctly as a
  markdown table.

### CREATE `investments/my-trader/DEPLOY-balance-sheet-watch.md`

- **IMPLEMENT**: One pasteable `&&`-chained SSH block (per
  [[feedback_manual_command_chaining]]): `ssh`, `cd` + `git pull`, `uv sync`, `sudo cp`
  all four new unit files to `/etc/systemd/system/`, `daemon-reload`, `enable --now`
  both new timers, then one `scan-repo-watch` and one `scan-balance-sheet-watch` run
  each as the first real poll (mirrors `volume-earnings-scanner/DEPLOY.md`'s shape).
- **VALIDATE**: n/a (manual doc) — Shaun runs this himself per CLAUDE.md's advisor-mode
  rule; do not execute `sudo` commands autonomously.

---

## TESTING STRATEGY

### Unit Tests
All new logic (fetch/extract/run/render/notify/render_liquidity_timers) gets direct
pytest coverage using `conftest.py`'s `db_conn` fixture and `requests.get` monkeypatch
mocking — no real network calls in the suite, matching every other scanner module in
this codebase.

### Integration Tests
None needed beyond the unit suite — this codebase has no separate integration-test
tier for scanner modules (confirmed: `repo_watch.py`, `price_check.py` etc. are
unit-tested only, no live-API integration tests anywhere in `mytrader/tests/`).

### Edge Cases
- Both API legs return non-200 / raise on the same run.
- An operation with `operationDirection` missing entirely (Dollar Roll / Coupon Swap).
- MBS operation with neither `totalAcceptedCurrFace` nor `totalAmtAcceptedPar` present
  (extractor must return `0.0`, not raise).
- Same `operationId` appearing across Treasury and MBS leg responses (shouldn't
  happen per the API's ID-prefix convention `OR ...`, but the PRIMARY KEY dedupe
  makes a theoretical collision harmless — no special-case needed, just don't break
  if one occurs).
- `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` changed to a non-divisor-of-24 value (e.g. 5)
  — the `OnCalendar=*-*-* 0/{N}:00:00` syntax still parses under systemd even though it
  won't tile evenly across a day; not this plan's job to validate systemd syntax
  beyond matching the existing `pricecheck` file's proven shape, but worth a one-line
  comment in `render_liquidity_timers.py` saying this isn't validated, so a future
  change to an odd number doesn't silently produce a weird schedule without a human
  noticing.

---

## VALIDATION COMMANDS

### Level 1: Syntax & Style
```powershell
uv run --directory investments/my-trader ruff check mytrader/balance_sheet_watch.py mytrader/render_liquidity_timers.py mytrader/db.py mytrader/config.py mytrader/main.py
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
.\scripts\invoke_investments.ps1 -Package my-trader -Command "scan-balance-sheet-watch"
.\scripts\invoke_investments.ps1 -Package my-trader -Command "balance-sheet-watch-status"
.\scripts\invoke_investments.ps1 -Package my-trader -Command "scan-repo-watch"
```
Confirm `investments/my-trader/balance-sheet-watch-report.md` is written and reads
sensibly, and that a real WhatsApp message arrives for both `scan-*` runs (every-run
notification is the whole point — a silent run on first manual test is a bug, not a
quiet success).

### Level 5: Additional Validation
Run `scan-balance-sheet-watch` against the real live NY Fed APIs (not mocked) at least
once before deploying, to catch any live response-shape drift since this session's
research (2026-12-20) before it reaches the VPS unattended.

---

## ACCEPTANCE CRITERIA

- [ ] `balance_sheet_watch.py` polls both Treasury and MBS endpoints and correctly
      filters Outright-only, purchase-vs-sale, for alerting
- [ ] Dollar Roll / Coupon Swap operations are logged but never alert-eligible
- [ ] Single-op ($6B) and rolling-7-day ($20B purchases) thresholds both independently
      trigger an alert
- [ ] WhatsApp fires exactly once per run in all four states (alert / clean / one-leg
      failed / both-legs failed)
- [ ] `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` change + `render-liquidity-timers` rerun
      regenerates both `.timer` files correctly
- [ ] `second-brain-mytrader-repowatch.timer`/`.service` exist in the repo for the
      first time, closing the pre-existing deploy gap
- [ ] All validation commands pass with zero errors, zero regressions in the existing
      `my-trader` suite
- [ ] `TOOLS.md` and `deploy.ps1` updated
- [ ] `DEPLOY-balance-sheet-watch.md` written, not executed autonomously

## COMPLETION CHECKLIST

- [ ] All tasks completed in order
- [ ] Each task's validation command passed immediately after that task
- [ ] Full `my-trader` test suite passes
- [ ] No ruff errors
- [ ] Manual `invoke_investments.ps1` smoke test performed (local dry test against
      real NY Fed APIs, not the VPS — do not deploy without Shaun's go-ahead)
- [ ] Acceptance criteria all met
- [ ] Shaun has reviewed the generated `.timer` files and the DEPLOY doc before any
      `sudo` command is run on the VPS

---

## NOTES

**Naming decision (this session):** "Balance Sheet Watch", not the handoff's working
title "QE Watch" or the module-name-derived "SOMA Watch" — Shaun explicitly rejected
an acronym-based name ("I never remember what they mean") and asked for something that
differentiates clearly from Repo Watch, since both currently read as "QE" to him.
"Balance Sheet Watch" is the plain-English term financial media already uses for
exactly this concept (outright purchases that grow the Fed's actual holdings), and it
contrasts cleanly with "Repo" (temporary plumbing) without requiring him to remember
what an acronym stands for. This decision touches every file/symbol name in this plan
— module, config prefix, DB table, CLI command names, systemd unit names, report
filename all use `balance_sheet_watch` / `Balance Sheet Watch` rather than `soma_watch`
/ `QE Watch` as the original handoff draft had them.

**Deferred (explicitly out of scope, per the original handoff):** no change to Repo
Watch's own alerting logic; no weekly H.4.1 full balance-sheet tracker; no TGA
(Treasury General Account) tracking — that's the separate
[[project_liquidity_watch_handoffs]] "Liquidity Watch" handoff
(`investments/tga-reserves-watch-handoff.md`), not this one, and remains unbuilt,
awaiting its own `/plan-feature` run.

**Threshold tuning expectation:** like every other newly-launched scanner in this
codebase (cash-value-scan, AI-Resistant Moat Scanner), expect to revisit
`BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD` and
`BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD` after the first 1-2 weeks of real
production data — they're reasoned starting points from a single day's live sample,
not a backtested calibration.
