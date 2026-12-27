# Liquidity Watch — Deploy

One new systemd timer/service pair (Repo Watch's and Balance Sheet Watch's are already
live — this doc only installs the new Liquidity Watch pair). Run this after the code is
committed, pushed, and `deploy.ps1` has synced the VPS working tree.

## Install block (one pasteable `&&` chain)

```
ssh secondbrain@137.184.102.104
cd /home/secondbrain/second-brain && git pull && \
  ~/.local/bin/uv sync --directory investments --all-packages --all-extras && \
  sudo cp scripts/systemd/second-brain-mytrader-liquiditywatch.service scripts/systemd/second-brain-mytrader-liquiditywatch.timer /etc/systemd/system/ && \
  sudo systemctl daemon-reload && \
  sudo systemctl enable --now second-brain-mytrader-liquiditywatch.timer && \
  cd investments/my-trader && \
  ../.venv/bin/python -m mytrader.main scan-liquidity-watch
```

The final `scan-liquidity-watch` call is this tool's first real run on the VPS. Unlike
Repo Watch/Balance Sheet Watch, **this first run SHOULD send a WhatsApp message** — both
TGA and reserves will be brand-new observations with no prior to compare against (no
alert, but `should_notify` is true because both sources have new data). A silent first
run is a bug.

## Verify

```
systemctl list-timers 'second-brain-mytrader-liquiditywatch*' --no-pager
tail -n 40 /home/secondbrain/second-brain/investments/my-trader/liquidity_watch_runs.log
cat /home/secondbrain/second-brain/investments/my-trader/liquidity-watch-report.md
```

## Sanity-check the first two real runs

- No exceptions in the log; the report file exists even with zero alerts.
- A WhatsApp message arrived for the first run (new-data-only gate, see above).
- Run `scan-liquidity-watch` a **second** time manually right after. It should produce
  **no WhatsApp message** — same-day TGA figure, same-week reserves figure, nothing new
  to report. That silence is the feature working correctly, not a bug (the core
  behavioral difference from Repo Watch/Balance Sheet Watch, which notify every run).
- If the body notes a degraded leg (TGA or Reserves unavailable), re-run
  `scan-liquidity-watch` once manually before assuming it's a real outage.
- Then watch real production data for 2-4 weeks before revisiting
  `TGA_DAILY_DRAWDOWN_ALERT_USD` ($100B) and `RESERVES_WEEKLY_CHANGE_ALERT_USD` ($50B)
  — same precedent as every other newly-launched scanner in this codebase. In
  particular, watch whether the $100B TGA threshold ever fires at all in the first
  month.

## Changing the shared poll cadence later

```
.\scripts\invoke_investments.ps1 -Package my-trader -Command "render-liquidity-timers"
```

after editing `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` in `mytrader/config.py`, then commit
all three regenerated `.timer` files, push, `deploy.ps1`, and re-run the `sudo cp` +
`daemon-reload` + `enable --now` block for all three timers (systemd needs each updated
unit file re-copied and reloaded, not just the repo file changed).

## Not yet done (explicit follow-ups, not part of this build)

- No debt-ceiling-specific modeling — TGA behaves unusually around debt-limit
  binds/resolutions, a known confound not modeled in v1.
- No TGA sub-components (deposits/withdrawals) — net closing balance only.
