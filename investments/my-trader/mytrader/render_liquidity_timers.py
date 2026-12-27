"""Regenerates the Repo Watch + Balance Sheet Watch + Liquidity Watch systemd
.timer files from one shared config value, config.LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS
-- so Shaun can change all three tools' poll cadence by editing one number
instead of hand-editing multiple systemd .timer files (his explicit
2026-12-20 request). Changing the config value alone does NOT change the
deployed cadence -- this must be re-run, then all regenerated .timer files
committed and redeployed.

NOTE: OnCalendar=*-*-* 0/{N}:00:00 UTC is only validated against N values that
evenly divide 24 (matching the pre-existing pricecheck.timer's proven shape,
N=4). A non-divisor N (e.g. 5) still parses under systemd but won't tile
evenly across a day -- not validated here, so a future change to an odd
number won't silently produce a weird schedule without a human noticing this
comment first.
"""

from __future__ import annotations

from pathlib import Path

from . import config

_TIMERS = [
    ("second-brain-mytrader-repowatch", "my-trader Repo Watch Timer", "second-brain-mytrader-repowatch.service"),
    (
        "second-brain-mytrader-balancesheetwatch",
        "my-trader Balance Sheet Watch Timer",
        "second-brain-mytrader-balancesheetwatch.service",
    ),
    (
        "second-brain-mytrader-liquiditywatch",
        "my-trader Liquidity Watch Timer",
        "second-brain-mytrader-liquiditywatch.service",
    ),
]


def render_liquidity_timers() -> list[Path]:
    systemd_dir = config.MY_TRADER_DIR.parent.parent / "scripts" / "systemd"
    interval = config.LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS
    written: list[Path] = []
    for timer_filename, description, requires_service in _TIMERS:
        content = (
            f"[Unit]\n"
            f"Description={description}\n"
            f"Requires={requires_service}\n"
            f"\n"
            f"[Timer]\n"
            f"OnCalendar=*-*-* 0/{interval}:00:00 UTC\n"
            f"Persistent=true\n"
            f"\n"
            f"[Install]\n"
            f"WantedBy=timers.target\n"
        )
        path = systemd_dir / f"{timer_filename}.timer"
        path.write_text(content, encoding="utf-8")
        written.append(path)
        print(f"Wrote {path} (OnCalendar every {interval}h)")
    return written
