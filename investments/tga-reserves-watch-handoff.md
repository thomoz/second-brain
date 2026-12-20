# Liquidity Watch (Treasury General Account + Bank Reserves) — Session Handoff

Tool name: **Liquidity Watch** (working name — confirm with Shaun). Module
`investments/my-trader/mytrader/liquidity_watch.py`, same package as
`repo_watch.py` / `soma_watch.py` (reuses `investments.db`, `notifications.py`,
same config pattern).

## Status: NOT BUILT — drafted 2026-12-20, companion to
[[project_soma_qe_watch]] (`investments/soma-qe-watch-handoff.md`). Awaiting
`/plan-feature` before implementation (Shaun's call, per
[[feedback_plan_feature_user_only]]).

## Why this exists

Discussed with Shaun 2026-12-14/20: Repo Watch covers repo plumbing, QE Watch
(the companion handoff) covers actual SOMA Treasury/MBS purchases — but two
other levers move system liquidity without necessarily showing up in either:
a **draining Treasury General Account (TGA)** injects liquidity into markets
similarly to QE even with zero balance-sheet growth, and **bank reserve
levels** (published in the same weekly H.4.1 release as the Fed's balance
sheet) are the actual confirming read on whether all of this is net adding or
draining liquidity. Both were flagged as a "common blind spot" — this tool
closes that gap.

## Data sources — BOTH live-confirmed 2026-12-20

### TGA: Treasury Fiscal Data API (no key required)

`https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance`
(query params need URL-encoding for the `[` `]` in `page[size]`, e.g.
`?sort=-record_date&page%5Bsize%5D=20` or use a client library's param
encoding, not raw brackets).

Response shape (live-confirmed):
```json
{"data": [
  {
    "record_date": "2026-12-17",
    "account_type": "Treasury General Account (TGA) Closing Balance",
    "open_today_bal": "902930",   // <-- despite the field name, THIS carries
                                   //     the day's closing balance, in $ millions
    "close_today_bal": "null",
    ...
  },
  {"record_date": "2026-12-17", "account_type": "Treasury General Account (TGA) Opening Balance", "open_today_bal": "924399", ...},
  {"record_date": "2026-12-17", "account_type": "Total TGA Deposits (Table II)", "open_today_bal": "303895", ...},
  {"record_date": "2026-12-17", "account_type": "Total TGA Withdrawals (Table II) (-)", "open_today_bal": "325364", ...}
]}
```
**Filter to `account_type == "Treasury General Account (TGA) Closing Balance"`**
for the headline daily number (confirm the exact string is stable across the
full history during `/plan-feature` — Fiscal Data's `account_type` strings
have been known to shift slightly over years). Value is in **$ millions**.

**Publication lag live-confirmed**: queried 2026-12-20 (Sunday), newest
`record_date` returned was **2026-12-17** (Thursday) — Friday the 18th's data
wasn't posted yet, consistent with "next business day" publication (Monday
the 21st, since Saturday/Sunday aren't business days). So this is a **daily**
series with roughly a 1-business-day lag, not real-time.

### Bank reserves: Fed's weekly H.4.1 release (XML, no key required)

Live-confirmed 2026-12-20: the current H.4.1 release (dated **2026-12-17**,
Thursday) shows "Reserve balances with Federal Reserve Banks" =
**$2,995,713 million** for the week ended **2026-12-16** (Wednesday) — matches
the standard H.4.1 cadence already documented to Shaun (Thursday 4:30pm ET,
data as of prior Wednesday).

Machine access, confirmed options on the release page:
- **XML download (recommended, no key)**:
  `https://www.federalreserve.gov/releases/h41/data/FRB_h41_xml.zip` — the
  whole release as structured XML, re-published weekly. Parse out the
  "Reserve balances with Federal Reserve Banks" series from Table 1. Confirm
  the exact XML tag/series ID during `/plan-feature` (didn't fetch the zip
  itself in this session, only confirmed the link exists and the figure it
  resolves to).
- **FRED** (series `WRESBAL`, release id 20) — needs a free FRED API key
  (new secret to provision, against project convention of no new secrets
  without a clear need) or the no-key `fredgraph.csv` endpoint, which didn't
  return data in this session's network environment (blocked or
  rate-limited — retest during `/plan-feature`, don't assume it's unusable).
- **Note**: the Fed's own Data Download Program (DDP) preformatted packages
  retire 2027-03-31, with users redirected to FRED — so building against the
  XML zip or FRED now, not DDP, avoids a near-term breakage.

Recommend the **XML zip**, no new secret required — consistent with
[[reference_vps]] conventions and this project's "no secrets without clear
need" posture.

## What the signal actually means (framing for the report + alerts)

- **TGA**: track the **day-over-day change** in the closing balance, not the
  level. A **falling** TGA = cash moving out of Treasury's account and into
  the banking system — liquidity-adding, QE-like effect. A **rising** TGA =
  liquidity draining out of the system (e.g. heavy bond issuance settling).
- **Reserves**: track the **week-over-week change**. Rising reserve balances
  = more liquidity sitting in the banking system; falling = QT biting.
- These two plus QE Watch's SOMA purchases/sales together give the fuller
  "is the system gaining or losing liquidity" picture Shaun was originally
  asking about — no single one of the three is sufit alone.

## Config knobs needed (new block in `mytrader/config.py`)

| Constant | Starting value (TBD — tune after first live run) | What it does |
|---|---|---|
| `TGA_API_URL` | Fiscal Data operating_cash_balance endpoint above | TGA source |
| `FED_H41_XML_URL` | `.../releases/h41/data/FRB_h41_xml.zip` | Reserves source |
| `LIQUIDITY_WATCH_REPORT_PATH` | `MY_TRADER_DIR / "liquidity-watch-report.md"` | Output |
| `TGA_DAILY_DRAWDOWN_ALERT_USD` | **TBD with Shaun** — historically routine daily TGA swings run low tens of billions; debt-ceiling-resolution-style events have produced $100B+ moves. Start conservative (cash-value-scan/ai-moat-scan precedent: tune after first live run shows the real noise floor). | Single-day drawdown that triggers an alert |
| `RESERVES_WEEKLY_CHANGE_ALERT_USD` | **TBD with Shaun** — normal weeks move low single-digit to ~$20-30B; needs a real distribution check during `/plan-feature`, not a guess. | Week-over-week reserve change that triggers an alert |

## Alert behavior — different from Repo Watch / QE Watch, flag this explicitly

Repo Watch (and the recommended default for QE Watch) sends **one message
every single poll**, regardless of outcome, so Shaun has positive
confirmation the tool fired. That doesn't translate cleanly here: TGA only
updates **once a day** and reserves only **once a week**, but this tool is
being tied to the **same 6-hour poll cadence** as the other two (see below).
Firing an "always notify" message every 6 hours would mean **3 of 4 runs per
day repeat the same unchanged TGA number**, and **27 of 28 runs per week**
repeat the same unchanged reserves number — much noisier than Repo
Watch/QE Watch, where the underlying data can genuinely change within the
same day.

**Recommendation**: notify only when a **new `record_date`** (TGA) or a **new
H.4.1 release week** is actually seen for the first time — i.e., the dedupe
check itself gates notification, not just alert-worthiness. Confirm this
design choice with Shaun in `/plan-feature` rather than assuming it.

## DB shape

New table `liquidity_watch_observations`: `source` ("tga"/"reserves"),
`as_of_date` (TGA: the `record_date`; reserves: the H.4.1 week-ended date),
`value_usd`, `delta_vs_prior_usd`, `fetched_at`. One row per new
`(source, as_of_date)` pair — the dedupe key (mirrors `repo_watch_operations`
/ the planned `soma_watch_operations` keyed-by-natural-id pattern, just with
a date instead of an operation ID since there's no per-event ID here).

## CLI + systemd

- `cmd_scan_liquidity_watch` / `cmd_liquidity_watch_status` in `main.py`,
  same shape as the Repo Watch / QE Watch commands.
- New `second-brain-mytrader-liquiditywatch.timer` + `.service` in
  `scripts/systemd/`, **same `OnCalendar=*-*-* 0/6:00:00 UTC` cadence as Repo
  Watch and QE Watch** per Shaun's explicit ask that all three liquidity
  tools share one tweakable frequency — see next section.
- Report: `investments/my-trader/liquidity-watch-report.md` — add to
  TOOLS.md's Daily Read table once built.

## Shared frequency variable — same mechanism as QE Watch, now covering THREE timers

Shaun's ask in the QE Watch conversation (2026-12-20) was for one variable
that "easily allows us to increase the frequency of **all** of our QE/repo
check tools" — this now means **three** timer files in lockstep: Repo Watch,
QE Watch, and this one. The QE Watch handoff's "Option A vs Option B" design
question applies here too and should be decided **once**, covering all
three:

- **Option A (documented convention)**: one constant,
  `QE_LIQUIDITY_POLL_INTERVAL_HOURS`, in `config.py`; Shaun hand-edits
  `OnCalendar` in all three `.timer` files to match whenever he changes it.
- **Option B (small generator, still recommended)**: one script reads
  `QE_LIQUIDITY_POLL_INTERVAL_HOURS` and writes the matching `OnCalendar`
  line into all **three** `.timer` files before `deploy.ps1` ships them.

**Worth flagging again for this specific tool**: shortening the shared
interval helps Repo Watch and QE Watch (same-day operations can appear any
time) but does **nothing** for this tool below a ~24-hour cadence for TGA or
~1-week for reserves — the underlying sources simply don't update faster than
that. Recommend the generator (Option B) still apply one shared interval for
operational simplicity, but document plainly in the report header that this
tool's own effective refresh rate is capped by its sources, not the poll
cadence.

## Open Questions for Shaun (resolve during `/plan-feature`)

1. XML zip parsing vs FRED API key for reserves — recommend XML zip (no new
   secret); confirm Shaun's OK with that or would rather provision a FRED key.
2. Alert thresholds for TGA daily drawdown and reserves weekly change —
   needs a real historical distribution check, not a guess; start
   conservative and tune after first live run (established precedent).
3. Notify-on-new-data-only (recommended) vs always-notify-every-poll
   (Repo Watch's pattern) — explicit confirmation needed given the noise
   difference explained above.
4. Track TGA sub-components (deposits/withdrawals) or just the net closing
   balance? Recommend net closing balance only for v1 — simpler, matches
   what the "draining TGA" framing actually needs.

## Explicitly deferred

- No change to Repo Watch or QE Watch themselves — purely additive.
- No debt-ceiling-specific modeling (TGA behaves unusually around debt-limit
  binds/resolutions — a known confound, not modeled in v1; could produce a
  false "liquidity injection" read that's really just a one-off TGA rebuild
  after a resolution). Worth a note in the report, not a filter, in v1.

## Validation (once built)

```powershell
uv run --directory investments/my-trader python -m pytest -q

.\scripts\invoke_investments.ps1 -Package my-trader -Command "scan-liquidity-watch"
.\scripts\invoke_investments.ps1 -Package my-trader -Command "liquidity-watch-status"
```

Test fixtures: a TGA closing-balance drop crossing the alert threshold, a TGA
rise (no alert), a reserves week-over-week drop crossing its threshold, a
repeated poll with no new `record_date`/release week (must not re-notify
under the recommended default), and a failed fetch from either source
(must report failure, not silently show stale data as current).
