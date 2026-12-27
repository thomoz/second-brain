"""Liquidity Watch -- polls two independent public sources every 6 hours
(second-brain-mytrader-liquiditywatch.timer) that neither Repo Watch nor
Balance Sheet Watch cover: the Treasury General Account (TGA) daily closing
balance and the Fed's weekly H.4.1 bank reserve balance. A draining TGA
injects liquidity similarly to QE even with zero Fed balance-sheet growth;
reserves are the confirming read on whether the system overall is gaining or
losing liquidity. See config.py's Liquidity Watch block for the full context
(live-confirmed API/XML series details, thresholds, reasoning) behind this
tool, and repo_watch.py/balance_sheet_watch.py for the companion tools this
distinguishes from.

Unlike those two tools, WhatsApp fires only when a source has genuinely new
data to report -- TGA updates once a day, reserves once a week, so an
every-6-hour poll would otherwise ping about numbers that haven't changed.
The one exception: both sources failing to fetch always notifies, same
"a dead run isn't mistaken for a quiet one" principle repo_watch.py's own
notify docstring states.

Dedupe + delta-vs-prior both read from liquidity_watch_observations (db.py),
keyed by (source, as_of_date) since neither source exposes a per-event ID.
Alert direction is asymmetric between the two sources: TGA only alerts on a
drawdown (a falling balance -- liquidity-adding, matching Repo Watch's
injections-only scoping); reserves alerts on the absolute week-over-week
change in either direction (both a rise and a fall are a meaningful
confirming signal).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from . import config, db

SYDNEY_TZ = ZoneInfo("Australia/Sydney")


def _today_sydney() -> str:
    """Own private copy, not a cross-import from monitor.py -- matches this
    codebase's established convention (see balance_sheet_watch.py's identical
    copy) of each scheduled-job module owning its own date-label helper."""
    return datetime.now(SYDNEY_TZ).date().isoformat()


def fetch_tga_closing_balance() -> list[dict[str, Any]] | None:
    """Fetch the most recent Treasury General Account closing balances from
    the Treasury Fiscal Data API. Returns None on any failure -- never
    raises, same requests + try/except-returns-None style as
    repo_watch.fetch_recent_repo_operations. Response shape is
    {"data": [...]}, each entry carrying record_date/open_today_bal --
    live-confirmed, not assumed."""
    import requests

    try:
        r = requests.get(
            config.TGA_API_URL,
            params={
                "filter": "account_type:eq:Treasury General Account (TGA) Closing Balance",
                "sort": "-record_date",
                "page[size]": "10",
            },
            timeout=30,
        )
        if r.status_code != 200:
            return None
        data = r.json()
    except Exception:
        return None

    return data.get("data", [])


def fetch_reserve_balance() -> dict[str, Any] | None:
    """Fetch the latest weekly bank reserve balance from the Fed's H.4.1 XML
    release. Returns None on any failure -- never raises. Downloads the
    ~8.7MB FRB_h41_xml.zip, stream-parses H41_data.xml via iterparse, and
    stops as soon as the target series (SERIES_NAME="RESH4R_XAW_N.WW",
    COMPONENT="RBFRB", SERIESTYPE="A" -- see config.py's Liquidity Watch
    block for how this was live-confirmed) is fully read, rather than parsing
    the remaining ~73% of the ~1.68M-line file. Returns a single
    {"as_of_date": ..., "value_usd": ...} observation (the latest Obs inside
    that series), not a list -- there's only ever one "current" reserves
    figure per poll."""
    import io
    import xml.etree.ElementTree as ET
    import zipfile

    import requests

    try:
        r = requests.get(config.FED_H41_XML_URL, timeout=60)
        if r.status_code != 200:
            return None

        with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
            with zf.open("H41_data.xml") as f:
                in_target_series = False
                latest: dict[str, Any] | None = None
                for event, elem in ET.iterparse(f, events=("start", "end")):
                    tag = elem.tag.rsplit("}", 1)[-1]
                    if event == "start" and tag == "Series":
                        in_target_series = (
                            elem.get("SERIES_NAME") == "RESH4R_XAW_N.WW"
                            and elem.get("COMPONENT") == "RBFRB"
                            and elem.get("SERIESTYPE") == "A"
                        )
                    elif event == "end":
                        if in_target_series and tag == "Obs":
                            latest = {
                                "as_of_date": elem.get("TIME_PERIOD"),
                                "value_usd": float(elem.get("OBS_VALUE")) * 1_000_000,
                            }
                        if tag == "Series":
                            was_target = in_target_series
                            in_target_series = False
                            elem.clear()
                            if was_target:
                                break
                            continue
                        elem.clear()
    except Exception:
        return None

    return latest


def run_liquidity_watch(conn: sqlite3.Connection) -> dict[str, Any]:
    """Fetches both sources independently, inserts at most one new row per
    source (dedupe-safe on (source, as_of_date)), and applies the asymmetric
    alert rules -- TGA drawdown-only, reserves either-direction. Returns a
    result dict including should_notify, computed here so the gating logic
    lives in one tested place rather than duplicated in main.py."""
    tga_rows = fetch_tga_closing_balance()
    reserves_obs = fetch_reserve_balance()
    tga_ok = tga_rows is not None
    reserves_ok = reserves_obs is not None

    new_tga = False
    tga_alert = False
    tga_observation: dict[str, Any] | None = None
    if tga_rows:
        row = tga_rows[0]
        as_of_date = row.get("record_date", "")
        value_usd = float(row.get("open_today_bal") or 0) * 1_000_000
        if not db.has_seen_liquidity_observation(conn, "tga", as_of_date):
            prior = db.get_latest_liquidity_observation(conn, "tga")
            delta = value_usd - float(prior["value_usd"]) if prior is not None else None
            db.insert_liquidity_watch_observation(
                conn, source="tga", as_of_date=as_of_date, value_usd=value_usd, delta_vs_prior_usd=delta,
            )
            new_tga = True
            tga_observation = {"as_of_date": as_of_date, "value_usd": value_usd, "delta_vs_prior_usd": delta}
            if delta is not None and delta < 0 and abs(delta) >= config.TGA_DAILY_DRAWDOWN_ALERT_USD:
                tga_alert = True

    new_reserves = False
    reserves_alert = False
    reserves_observation: dict[str, Any] | None = None
    if reserves_obs:
        as_of_date = reserves_obs["as_of_date"]
        value_usd = reserves_obs["value_usd"]
        if not db.has_seen_liquidity_observation(conn, "reserves", as_of_date):
            prior = db.get_latest_liquidity_observation(conn, "reserves")
            delta = value_usd - float(prior["value_usd"]) if prior is not None else None
            db.insert_liquidity_watch_observation(
                conn, source="reserves", as_of_date=as_of_date, value_usd=value_usd, delta_vs_prior_usd=delta,
            )
            new_reserves = True
            reserves_observation = {"as_of_date": as_of_date, "value_usd": value_usd, "delta_vs_prior_usd": delta}
            if delta is not None and abs(delta) >= config.RESERVES_WEEKLY_CHANGE_ALERT_USD:
                reserves_alert = True

    ok = tga_ok or reserves_ok
    should_notify = new_tga or new_reserves or not ok

    return {
        "ok": ok,
        "tga_ok": tga_ok,
        "reserves_ok": reserves_ok,
        "new_tga": new_tga,
        "new_reserves": new_reserves,
        "tga_alert": tga_alert,
        "reserves_alert": reserves_alert,
        "tga_observation": tga_observation,
        "reserves_observation": reserves_observation,
        "should_notify": should_notify,
    }


_SOURCE_LABELS = {"tga": "TGA", "reserves": "Reserves"}


def render_liquidity_watch_report(conn: sqlite3.Connection, result: dict[str, Any]) -> str:
    tga_rows = db.get_recent_liquidity_watch_observations(conn, "tga", limit=15)
    reserves_rows = db.get_recent_liquidity_watch_observations(conn, "reserves", limit=15)

    lines = [
        "# Liquidity Watch",
        "",
        "What this is: tracks two public sources neither Repo Watch nor "
        "Balance Sheet Watch cover -- the Treasury General Account (TGA) "
        "daily closing balance and the Fed's weekly H.4.1 bank reserve "
        "balance. A draining TGA injects liquidity similarly to QE even with "
        "zero Fed balance-sheet growth; reserves are the confirming read on "
        "whether the system overall is gaining or losing liquidity. WhatsApp "
        "fires only when a source has genuinely new data to report (TGA "
        "daily, reserves weekly), not every 6-hourly poll, or when both "
        "sources fail to fetch. Advisor notes only; no trade action is ever "
        "suggested here (see SOUL.md).",
        "",
        f"## Run: {_today_sydney()}",
        "",
    ]

    if result["tga_observation"]:
        obs = result["tga_observation"]
        direction = "draining" if (obs["delta_vs_prior_usd"] or 0) < 0 else "building"
        delta_str = (
            f"${obs['delta_vs_prior_usd'] / 1e9:+,.2f}B ({direction})"
            if obs["delta_vs_prior_usd"] is not None
            else "first observation, no prior to compare"
        )
        lines.append(f"Latest TGA closing balance ({obs['as_of_date']}): ${obs['value_usd'] / 1e9:,.2f}B -- {delta_str}")
    elif tga_rows:
        latest = tga_rows[0]
        lines.append(f"Latest TGA closing balance ({latest['as_of_date']}): ${latest['value_usd'] / 1e9:,.2f}B (no new data this run)")

    if result["reserves_observation"]:
        obs = result["reserves_observation"]
        delta_str = (
            f"${obs['delta_vs_prior_usd'] / 1e9:+,.2f}B"
            if obs["delta_vs_prior_usd"] is not None
            else "first observation, no prior to compare"
        )
        lines.append(f"Latest reserve balance (week of {obs['as_of_date']}): ${obs['value_usd'] / 1e9:,.2f}B -- {delta_str}")
    elif reserves_rows:
        latest = reserves_rows[0]
        lines.append(f"Latest reserve balance (week of {latest['as_of_date']}): ${latest['value_usd'] / 1e9:,.2f}B (no new data this run)")

    lines += ["", "### TGA Closing Balance (recent)", "", "| Date | Balance | Delta vs. Prior |", "|------|---------|------------------|"]
    if not tga_rows:
        lines.append("| — | — | no TGA observations tracked yet |")
    for r in tga_rows:
        delta = f"${r['delta_vs_prior_usd'] / 1e9:+,.2f}B" if r["delta_vs_prior_usd"] is not None else "—"
        lines.append(f"| {r['as_of_date']} | ${r['value_usd'] / 1e9:,.2f}B | {delta} |")

    lines += ["", "### Reserve Balance (recent)", "", "| Week | Balance | Delta vs. Prior |", "|------|---------|------------------|"]
    if not reserves_rows:
        lines.append("| — | — | no reserve observations tracked yet |")
    for r in reserves_rows:
        delta = f"${r['delta_vs_prior_usd'] / 1e9:+,.2f}B" if r["delta_vs_prior_usd"] is not None else "—"
        lines.append(f"| {r['as_of_date']} | ${r['value_usd'] / 1e9:,.2f}B | {delta} |")

    lines += ["", "### New Alerts This Run"]
    alerts = []
    if result["tga_alert"] and result["tga_observation"]:
        alerts.append(f"- **TGA drawdown** ({result['tga_observation']['as_of_date']}) -- ${abs(result['tga_observation']['delta_vs_prior_usd']) / 1e9:,.2f}B drained")
    if result["reserves_alert"] and result["reserves_observation"]:
        alerts.append(f"- **Reserves move** (week of {result['reserves_observation']['as_of_date']}) -- ${result['reserves_observation']['delta_vs_prior_usd'] / 1e9:+,.2f}B")
    if alerts:
        lines += alerts
    else:
        lines.append("No new alert-worthy moves this run.")

    if not result["tga_ok"]:
        lines.append("")
        lines.append("TGA data unavailable this run -- see heartbeat logs.")
    if not result["reserves_ok"]:
        lines.append("")
        lines.append("Reserves data unavailable this run -- see heartbeat logs.")

    lines += ["", f"Last auto-generated: {_today_sydney()}."]
    return "\n".join(lines) + "\n"


def write_report(conn: sqlite3.Connection, result: dict[str, Any]) -> None:
    config.LIQUIDITY_WATCH_REPORT_PATH.write_text(render_liquidity_watch_report(conn, result), encoding="utf-8")


def notify(result: dict[str, Any]) -> None:
    """Only called by cmd_scan_liquidity_watch when result["should_notify"]
    is True -- the gating lives in run_liquidity_watch's return value, this
    function is a pure "given this already-decided-to-notify result, build
    and send the right message" step. Three states: both sources failed; a
    TGA or reserves alert fired; new data arrived but neither crossed its
    threshold. A degraded leg (one source failed while the other had new
    data) is called out in any of these bodies, same style as Balance Sheet
    Watch's degraded_note."""
    import sys
    from pathlib import Path

    _scripts_dir = Path(__file__).resolve().parent.parent.parent.parent / ".claude" / "scripts"
    sys.path.insert(0, str(_scripts_dir))
    from notifications import send_toast_notification, send_whatsapp_notification

    degraded_note = None
    if result["ok"] and not (result["tga_ok"] and result["reserves_ok"]):
        leg = "TGA" if not result["tga_ok"] else "Reserves"
        degraded_note = f"({leg} leg unavailable this run)"

    if not result["ok"]:
        header = "⚠️ Liquidity Watch — check failed"
        body = f"{header}\n\nCouldn't fetch either source this run -- will retry next poll."
    elif result["tga_alert"] or result["reserves_alert"]:
        header = "🚨 Liquidity Watch — large move detected"
        lines = [header]
        if degraded_note:
            lines.append(degraded_note)
        lines.append("")
        if result["tga_alert"]:
            obs = result["tga_observation"]
            lines.append(f"TGA drawdown: ${abs(obs['delta_vs_prior_usd']) / 1e9:,.2f}B drained ({obs['as_of_date']})")
        if result["reserves_alert"]:
            obs = result["reserves_observation"]
            lines.append(f"Reserves move: ${obs['delta_vs_prior_usd'] / 1e9:+,.2f}B (week of {obs['as_of_date']})")
        body = "\n".join(lines)
    else:
        header = "✅ Liquidity Watch — new data, no alert"
        lines = [header]
        if degraded_note:
            lines.append(degraded_note)
        lines.append("")
        if result["tga_observation"]:
            obs = result["tga_observation"]
            delta_str = f"${obs['delta_vs_prior_usd'] / 1e9:+,.2f}B" if obs["delta_vs_prior_usd"] is not None else "first observation"
            lines.append(f"TGA: ${obs['value_usd'] / 1e9:,.2f}B ({delta_str})")
        if result["reserves_observation"]:
            obs = result["reserves_observation"]
            delta_str = f"${obs['delta_vs_prior_usd'] / 1e9:+,.2f}B" if obs["delta_vs_prior_usd"] is not None else "first observation"
            lines.append(f"Reserves: ${obs['value_usd'] / 1e9:,.2f}B ({delta_str})")
        body = "\n".join(lines)

    send_toast_notification("Liquidity Watch", header)
    send_whatsapp_notification(body)
