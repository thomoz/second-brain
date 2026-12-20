# SOMA QE Watch (NY Fed Treasury + Agency MBS operations) — Session Handoff

Tool name: **QE Watch** (working name — confirm with Shaun). Module
`investments/my-trader/mytrader/soma_watch.py`, same package as `repo_watch.py`
(reuses the shared `investments.db`, `notifications.py`, config pattern — not a
new workspace member, this is small and tightly coupled to Repo Watch).

## Status: NOT BUILT — drafted 2026-12-20 from Shaun's request. Awaiting
`/plan-feature` before implementation (Shaun's call, per
[[feedback_plan_feature_user_only]]).

## Why this exists

Repo Watch (`repo_watch.py`, built 2026-12-07) only polls the NY Fed's `rp/repo`
endpoint — short-term repo plumbing, not actual QE/QT. Shaun asked (2026-12-14
conversation) whether Repo Watch was the only thing tracking "is the government
printing money" — it isn't. The real QE/QT signal is the Fed's **System Open
Market Account (SOMA) outright Treasury and Agency MBS operations** — actual
permanent purchases/sales of securities. This tool closes that gap, polling
the same cadence and in the same style as Repo Watch, specifically filtered to
**QE-relevant purchase operations** (Shaun's explicit ask: "specifically
looking for QE").

## Data sources — BOTH live-confirmed 2026-12-20, not assumed

### Treasury: `https://markets.newyorkfed.org/api/tsy/all/results/details/last/{N}.json`

Response shape:
```
{"treasury": {"auctions": [
  {
    "operationId": "OR 121726 1",
    "auctionStatus": "Results",
    "operationType": "Outright Bill Purchase",
    "operationDate": "2026-12-17",
    "settlementDate": "2026-12-18",
    "operationDirection": "P",            // "P" = purchase (QE), "S" = sale (QT)
    "totalParAmtSubmitted": "33396000000",
    "totalParAmtAccepted": "2800000000",  // <-- the dollar figure to track
    "lastUpdated": "2026-12-17 09:20:38",
    "details": [ ... per-CUSIP breakdown, not needed for the headline number ...]
  }, ...
]}}
```
Live-observed cadence: "Outright Bill Purchase" operations roughly every 2-4
days, `totalParAmtAccepted` in the $1-4B range (release 09:00 ET, close 09:20
ET, results posted immediately after). This is an existing ongoing reserve-
management purchase program, not a dramatic one-off — the tool needs sensible
thresholds tuned to this baseline, not Repo Watch's $15B/$30B (those would
never fire). All operations seen in this window were direction "P"; the field
is confirmed present and would read "S" for an outright sale.

### Agency MBS: `https://markets.newyorkfed.org/api/ambs/all/results/details/last/{N}.json`

Response shape:
```
{"ambs": {"auctions": [
  {
    "operationId": "OR 120226 25",
    "auctionStatus": "Results",
    "operationType": "Outright Specified Pool Sale",  // or "Outright TBA Purchase",
                                                         //    "Dollar Roll", "Coupon Swap"
    "operationDate": "2026-12-02",
    "operationDirection": "S",             // "P" or "S" — present on Outright ops only
    "totalAmtAcceptedPar": "...",           // present on TBA ops
    "totalAcceptedCurrFace": "69753180.5",  // present on Specified Pool ops -- use this as the $ figure
    "settlementDate": "2026-12-10",
    "lastUpdated": "2026-12-02 11:51:00"
  }, ...
]}}
```
**Important filter**: only `operationType` starting with `"Outright"` carries a
top-level `operationDirection` and represents a real net change in SOMA
holdings. `"Dollar Roll"` and `"Coupon Swap"` are balance-sheet-neutral
technical operations (same security swapped for a near-identical one, or
forward-settlement mechanics) — **exclude them from the QE/QT signal
entirely**, they are not purchases or sales in the QE sense even though some
of their `details` rows carry a `P`/`S` at the line-item level. Live-observed
recent MBS activity was mostly **sales** (QT continuing on MBS) with no
outright purchases in the sampled window — the dollar-figure field differs by
operation type (`totalAcceptedCurrFace` for Specified Pool ops,
`totalAmtAcceptedPar` for TBA ops) — confirm both during `/plan-feature`
against a larger sample, don't assume one field covers every sub-type.

## What counts as "QE" for this tool (Shaun's framing: "specifically looking for QE")

- **Treasury**: any `operationType` starting with `"Outright"` AND
  `operationDirection == "P"` → counts toward the QE signal.
- **MBS**: any `operationType` starting with `"Outright"` AND
  `operationDirection == "P"` → counts toward the QE signal. (None observed
  live in this sample, but the TBA Purchase op from 2026-10-07 shows the shape
  when it happens.)
- Sales (`"S"`) on either leg are QT, not QE — track them too (same table, same
  dedupe) for a complete picture and so the report can show net direction, but
  they are **not** what triggers a "QE" alert. Mirrors Repo Watch's
  injections-only alerting choice, applied to the purchase side here.
- Dollar Roll / Coupon Swap: logged for completeness in the raw table, never
  counted toward either QE or QT totals.

## Config knobs needed (new block in `mytrader/config.py`, same section as Repo Watch)

| Constant | Starting value (tune after first live run, cash-value-scan precedent) | What it does |
|---|---|---|
| `SOMA_TSY_API_URL` | `.../api/tsy/all/results/details/last/10.json` | Treasury endpoint |
| `SOMA_AMBS_API_URL` | `.../api/ambs/all/results/details/last/10.json` | MBS endpoint |
| `SOMA_WATCH_REPORT_PATH` | `MY_TRADER_DIR / "qe-watch-report.md"` | Output path |
| `SOMA_QE_ALERT_THRESHOLD_USD` | **TBD with Shaun** — live data shows $1-4B/op as routine; a sensible starting alert floor is probably well below Repo Watch's $15B (maybe $2-5B, since even "routine" bill purchases are near that) — **or** alert on a rolling multi-day total crossing a threshold rather than any single operation, since a string of $2-3B ops is the actual pattern worth flagging, not any one of them. Decide in `/plan-feature`. |
| `SOMA_QE_ROLLING_WINDOW_DAYS` | mirrors `REPO_WATCH_ROLLING_WINDOW_DAYS` (3) or longer, since Treasury ops are smaller/more frequent than repo — maybe 7 | Trailing window shown for context |

## Alert / notify behavior — open question

Repo Watch sends exactly one WhatsApp message every single run regardless of
outcome (Shaun's explicit 2026-12-10 request, so he has positive confirmation
the poll fired). Since this tool is being paired with Repo Watch on the same
schedule, **default recommendation: mirror that behavior** (one message per
6-hour run: QE alert / QT noted / quiet "nothing new" / fetch failed) for
consistency — but confirm with Shaun in `/plan-feature`, since every other
scanner in this codebase is silent-on-nothing-found and this doubles his
WhatsApp volume at the same 4x-daily cadence as Repo Watch.

## DB shape

New table `soma_watch_operations`, same pattern as `repo_watch_operations`:
`operation_id` (PK, dedupe key — the API's "last 10" window overlaps every
poll same as repo), `security_type` ("tsy"/"ambs"), `operation_type`,
`operation_direction` ("P"/"S"), `operation_date`, `amount_accepted`,
`settlement_date`. Both legs share one table (filter by `security_type` in
queries) rather than two tables — matches how Repo Watch keeps repo-only in
one table despite polling one endpoint; here we have two endpoints feeding one
conceptual signal.

## CLI + systemd — mirror Repo Watch exactly

- `cmd_scan_soma_watch` / `cmd_soma_watch_status` in `main.py`, same shape as
  `cmd_scan_repo_watch` / `cmd_repo_watch_status` (lines ~416-444, ~564-571,
  ~621-622 of `mytrader/main.py`).
- New `second-brain-mytrader-somawatch.timer` + `.service` in
  `scripts/systemd/`, modeled on `second-brain-mytrader-pricecheck.timer`
  (`OnCalendar=*-*-* 0/6:00:00 UTC`) — note Repo Watch's own `.timer` file
  isn't committed to the repo yet either (VPS-only manual `sudo` setup still
  pending per existing notes) — **build and deploy both timers together** as
  part of this work, closing that gap at the same time.
- Report: `investments/my-trader/qe-watch-report.md` — add to TOOLS.md's Daily
  Read table once built.

## The shared "tweak the frequency" variable Shaun asked for

Systemd timers are static files — `OnCalendar` isn't read from Python at
runtime, so there's no single in-code variable that can change a deployed
timer's actual cadence by itself. Two ways to give Shaun one real knob, pick
in `/plan-feature`:

- **Option A (documented convention, zero new code)**: one constant,
  `QE_LIQUIDITY_POLL_INTERVAL_HOURS = 6`, added to `config.py` purely as the
  documented source of truth (used in both tools' report headers/docstrings so
  it's visible, not just a comment). To actually speed things up, Shaun still
  hand-edits the `OnCalendar` line in both `second-brain-mytrader-repowatch.timer`
  and `second-brain-mytrader-somawatch.timer` to match, then redeploys. Simple,
  but "tweak one value" is really "tweak one value + two files in lockstep."
- **Option B (small generator, recommended)**: a short script (e.g.
  `scripts/render_liquidity_timers.ps1` or a Python step in `deploy.ps1`) that
  reads `QE_LIQUIDITY_POLL_INTERVAL_HOURS` from `config.py` and writes the
  matching `OnCalendar=*-*-* 0/{N}:00:00 UTC` line into **both** `.timer`
  files before they're scp'd to the VPS. Changing frequency becomes: edit one
  number, run deploy. This is what Shaun actually asked for ("a variable that
  easily allows us to increase the frequency of all of our QE/repo check
  tools") — recommend this over Option A unless it's judged overkill for two
  files.

Either way, note the **substantive constraint**: a shorter interval only
changes how fast you *hear about* an operation already on the public record —
it does not create more operations. Treasury ops post at a fixed ~09:00-09:20
ET window and MBS ops at ~11:30 ET, so going below ~6 hours mostly just moves
same-day discovery earlier in the day; it stops mattering much below roughly a
3-4 hour cadence given the fixed release windows. Worth saying to Shaun
explicitly so expectations on "increase frequency" are calibrated.

## Explicitly deferred

- No change to Repo Watch itself — this is additive, same timer family.
- No weekly H.4.1 balance-sheet tracker (separate, slower-moving confirmation
  signal) — mentioned to Shaun as a possible future complement, not in scope
  here.
- No TGA (Treasury General Account) tracking — a different, Treasury.gov-based
  signal, also discussed as a possible future complement but out of scope.

## Validation (once built)

```powershell
uv run --directory investments/my-trader python -m pytest -q

.\scripts\invoke_investments.ps1 -Package my-trader -Command "scan-soma-watch"
.\scripts\invoke_investments.ps1 -Package my-trader -Command "soma-watch-status"
```

Test fixtures should cover: a Treasury "Outright Bill Purchase" (P), a
hypothetical Treasury "Outright ... Sale" (S) for symmetry, an MBS "Outright
Specified Pool Sale" (S), an MBS "Outright TBA Purchase" (P), and both a
Dollar Roll and a Coupon Swap to confirm they're excluded from QE/QT totals
but still logged.
