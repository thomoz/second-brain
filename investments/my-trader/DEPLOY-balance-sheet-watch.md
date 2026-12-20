# Balance Sheet Watch — Deploy

Two systemd timer/service pairs, installed manually (`deploy.ps1` does not copy unit
files): Repo Watch's (never committed before this build) and Balance Sheet Watch's
new pair. Run this after the code is committed, pushed, and `deploy.ps1` has synced
the VPS working tree.

## Install block (one pasteable `&&` chain)

```
ssh secondbrain@137.184.102.104
cd /home/secondbrain/second-brain && git pull && \
  ~/.local/bin/uv sync --directory investments --all-packages --all-extras && \
  sudo cp scripts/systemd/second-brain-mytrader-repowatch.service scripts/systemd/second-brain-mytrader-repowatch.timer scripts/systemd/second-brain-mytrader-balancesheetwatch.service scripts/systemd/second-brain-mytrader-balancesheetwatch.timer /etc/systemd/system/ && \
  sudo systemctl daemon-reload && \
  sudo systemctl enable --now second-brain-mytrader-repowatch.timer && \
  sudo systemctl enable --now second-brain-mytrader-balancesheetwatch.timer && \
  cd investments/my-trader && \
  ../.venv/bin/python -m mytrader.main scan-repo-watch && \
  ../.venv/bin/python -m mytrader.main scan-balance-sheet-watch
```

The final two `scan-*` calls are each tool's first real run on the VPS. Both send a
WhatsApp message regardless of outcome — a silent run is a bug, not a quiet success.

## Verify

```
systemctl list-timers 'second-brain-mytrader-repowatch*' 'second-brain-mytrader-balancesheetwatch*' --no-pager
tail -n 40 /home/secondbrain/second-brain/investments/my-trader/repo_watch_runs.log
tail -n 40 /home/secondbrain/second-brain/investments/my-trader/balance_sheet_watch_runs.log
cat /home/secondbrain/second-brain/investments/my-trader/balance-sheet-watch-report.md
```

## Sanity-check the first real run

- No exceptions in either log; both report files exist even with zero new alerts.
- A WhatsApp message arrived for both tools, not just one.
- If the Balance Sheet Watch body notes a degraded leg (Treasury or MBS unavailable),
  re-run `scan-balance-sheet-watch` once manually before assuming it's a real outage.
- Then watch real production data for 1-2 weeks before revisiting
  `BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD` ($6B) and
  `BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD` ($20B) — same precedent as
  Cash-Value Scan and the AI-Resistant Moat Scanner's post-launch threshold tuning.

## Changing the shared poll cadence later

```
.\scripts\invoke_investments.ps1 -Package my-trader -Command "render-liquidity-timers"
```

after editing `LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS` in `mytrader/config.py`, then
commit both regenerated `.timer` files, push, `deploy.ps1`, and re-run the `sudo cp` +
`daemon-reload` + `enable --now` block above for both timers (systemd needs the
updated unit file re-copied and reloaded, not just the repo file changed).

## Not yet done (explicit follow-ups, not part of this build)

- No TGA (Treasury General Account) tracking — that's the separate "Liquidity Watch"
  handoff (`investments/tga-reserves-watch-handoff.md`), unbuilt, awaiting its own
  `/plan-feature` run.
- No weekly H.4.1 full balance-sheet tracker — discussed as a possible future
  complement, out of scope here.
