"""Repo Watch -- polls the NY Fed's public Repo Operations API every 6 hours
(second-brain-mytrader-repowatch.timer) and pings WhatsApp the moment a single
Repo (liquidity-adding) operation clears REPO_WATCH_ALERT_THRESHOLD_USD. See
config.py's Repo Watch block for the full context behind this tool.

Dedupe + the rolling-total context both read from repo_watch_operations
(db.py), which accumulates every Repo-type operation this tool has ever
polled -- not just alert-worthy ones. The API's "last N" window overlaps
every 6-hourly poll, so INSERT OR IGNORE by operation_id is what keeps a
re-poll of the same operation from double-alerting.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from . import config, db

SYDNEY_TZ = ZoneInfo("Australia/Sydney")


def _today_sydney() -> str:
    """Own private copy, not a cross-import from monitor.py -- matches this
    codebase's established convention (see price_check.py's identical copy)
    of each scheduled-job module owning its own date-label helper."""
    return datetime.now(SYDNEY_TZ).date().isoformat()


def fetch_recent_repo_operations() -> list[dict[str, Any]] | None:
    """Fetch the most recent Repo-type (liquidity-adding) operations from the
    NY Fed's public Markets Data API. Returns None on any failure -- never
    raises, same requests + try/except-returns-None style as
    openinsider.fetch_screener_filings. Response shape is
    {"repo": {"operations": [...]}} -- live-confirmed, not assumed."""
    import requests

    try:
        r = requests.get(config.REPO_WATCH_API_URL, timeout=30)
        if r.status_code != 200:
            return None
        data = r.json()
    except Exception:
        return None

    return data.get("repo", {}).get("operations", [])


def run_repo_watch(conn: sqlite3.Connection) -> dict[str, Any]:
    """Polls the API, upserts every Repo-type op into repo_watch_operations
    (dedupe-safe), and returns the ones newly-seen this run AND at/above
    REPO_WATCH_ALERT_THRESHOLD_USD, plus the trailing rolling total."""
    operations = fetch_recent_repo_operations()
    if operations is None:
        return {"ok": False, "new_alerts": [], "rolling_total": 0.0}

    new_alerts: list[dict[str, Any]] = []
    for op in operations:
        if op.get("operationType") != "Repo":
            continue
        operation_id = op.get("operationId")
        if not operation_id:
            continue
        operation_date = op.get("operationDate", "")
        term = op.get("term")
        amount = float(op.get("totalAmtAccepted") or 0)

        if db.has_seen_repo_operation(conn, operation_id):
            continue
        db.insert_repo_watch_operation(
            conn, operation_id=operation_id, operation_date=operation_date, term=term, amount_accepted=amount,
        )
        if amount >= config.REPO_WATCH_ALERT_THRESHOLD_USD:
            new_alerts.append({
                "operation_id": operation_id, "operation_date": operation_date, "term": term, "amount": amount,
            })

    cutoff = (
        datetime.now(SYDNEY_TZ).date() - timedelta(days=config.REPO_WATCH_ROLLING_WINDOW_DAYS - 1)
    ).isoformat()
    rolling_total = db.get_repo_watch_rolling_total(conn, cutoff)

    return {"ok": True, "new_alerts": new_alerts, "rolling_total": rolling_total}


def render_repo_watch_report(conn: sqlite3.Connection, result: dict[str, Any]) -> str:
    rows = db.get_recent_repo_watch_operations(conn, limit=15)
    lines = [
        "# Repo Watch",
        "",
        "What this is: polls the NY Fed's public Repo Operations API every 6 "
        "hours for Repo (liquidity-adding) operations, pinging WhatsApp the "
        "moment a single operation's accepted amount clears "
        f"${config.REPO_WATCH_ALERT_THRESHOLD_USD / 1e9:,.0f}B. Injections only "
        "-- Reverse Repo (draining) operations are out of scope. Advisor notes "
        "only; no trade action is ever suggested here (see SOUL.md).",
        "",
        f"## Run: {_today_sydney()}",
        "",
        f"Trailing {config.REPO_WATCH_ROLLING_WINDOW_DAYS}-day Repo total: "
        f"${result['rolling_total'] / 1e9:,.2f}B",
        "",
        "| Date | Term | Amount Accepted |",
        "|------|------|------------------|",
    ]
    if not rows:
        lines.append("| — | — | no Repo operations tracked yet |")
    for r in rows:
        lines.append(f"| {r['operation_date']} | {r['term'] or '—'} | ${r['amount_accepted'] / 1e9:,.2f}B |")

    lines += ["", "### New Alerts This Run"]
    if result["new_alerts"]:
        for a in result["new_alerts"]:
            lines.append(
                f"- **{a['operation_date']}** ({a['term'] or 'Overnight'}) -- "
                f"${a['amount'] / 1e9:,.2f}B accepted"
            )
    elif not result["ok"]:
        lines.append("Fetch from the NY Fed API failed this run -- see heartbeat logs.")
    else:
        lines.append("No new alert-worthy operations this run.")

    lines += ["", f"Last auto-generated: {_today_sydney()}."]
    return "\n".join(lines) + "\n"


def write_report(conn: sqlite3.Connection, result: dict[str, Any]) -> None:
    config.REPO_WATCH_REPORT_PATH.write_text(render_repo_watch_report(conn, result), encoding="utf-8")


def maybe_notify(result: dict[str, Any]) -> None:
    if not result["new_alerts"]:
        return
    import sys
    from pathlib import Path

    _scripts_dir = Path(__file__).resolve().parent.parent.parent.parent / ".claude" / "scripts"
    sys.path.insert(0, str(_scripts_dir))
    from notifications import send_toast_notification, send_whatsapp_notification

    biggest = max(a["amount"] for a in result["new_alerts"])
    is_large = biggest >= config.REPO_WATCH_LARGE_THRESHOLD_USD
    header = "🚨🚨 FED REPO INJECTION -- LARGE 🚨🚨" if is_large else "⚠️ FED REPO INJECTION -- ELEVATED ⚠️"

    lines = [header, ""]
    for a in result["new_alerts"]:
        lines.append(f"${a['amount'] / 1e9:,.2f}B accepted ({a['term'] or 'Overnight'}) -- {a['operation_date']}")
    lines += [
        "", f"Trailing {config.REPO_WATCH_ROLLING_WINDOW_DAYS}-day total: ${result['rolling_total'] / 1e9:,.2f}B",
    ]

    send_toast_notification("Repo Watch", header)
    send_whatsapp_notification("\n".join(lines))
