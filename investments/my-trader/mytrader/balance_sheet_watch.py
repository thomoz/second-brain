"""Balance Sheet Watch -- polls the NY Fed's public SOMA Treasury + Agency MBS
"last 10" results APIs every 6 hours
(second-brain-mytrader-balancesheetwatch.timer) and sends exactly one
WhatsApp message every run, regardless of outcome (same every-run behavior
as Repo Watch, Shaun's explicit request 2026-12-20: "Mirror repo
notification -- it helps me to know it's still working") -- "🚨 Fed Balance
Sheet -- QE detected" when a single outright purchase operation clears
BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD or the trailing rolling purchase
total clears BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD, otherwise a
quiet "✅ no QE-relevant purchases above threshold". See config.py's Balance
Sheet Watch block for the full context behind this tool, and
repo_watch.py's own docstring for the companion tool this distinguishes from
(short-term repo plumbing, not actual SOMA holdings changes).

Unlike Repo Watch, there are two independent upstream endpoints here
(Treasury, Agency MBS) -- a fetch "failure" is partial-tolerant: if one leg
fails, the run still proceeds using whatever leg succeeded, with the
degraded leg called out in the report and WhatsApp body.

Dedupe + the rolling-total context both read from
balance_sheet_watch_operations (db.py), which accumulates every operation
(any operationType, both legs) this tool has ever polled -- not just
alert-worthy ones. The APIs' "last 10" windows overlap every 6-hourly poll,
so INSERT OR IGNORE by operation_id is what keeps a re-poll of the same
operation from double-alerting. Only operationType starting with "Outright"
AND operationDirection == "P" counts toward an alert -- Dollar Roll / Coupon
Swap operations are balance-sheet-neutral and are logged but never
alert-eligible.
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
    codebase's established convention (see repo_watch.py's identical copy)
    of each scheduled-job module owning its own date-label helper."""
    return datetime.now(SYDNEY_TZ).date().isoformat()


def fetch_recent_treasury_operations() -> list[dict[str, Any]] | None:
    """Fetch the most recent Treasury SOMA operations from the NY Fed's
    public Markets Data API. Returns None on any failure -- never raises,
    same requests + try/except-returns-None style as
    repo_watch.fetch_recent_repo_operations. Response shape is
    {"treasury": {"auctions": [...]}} -- live-confirmed, not assumed."""
    import requests

    try:
        r = requests.get(config.BALANCE_SHEET_WATCH_TSY_API_URL, timeout=30)
        if r.status_code != 200:
            return None
        data = r.json()
    except Exception:
        return None

    return data.get("treasury", {}).get("auctions", [])


def fetch_recent_ambs_operations() -> list[dict[str, Any]] | None:
    """Fetch the most recent Agency MBS SOMA operations from the NY Fed's
    public Markets Data API. Returns None on any failure -- never raises.
    Response shape is {"ambs": {"auctions": [...]}} -- live-confirmed, not
    assumed."""
    import requests

    try:
        r = requests.get(config.BALANCE_SHEET_WATCH_AMBS_API_URL, timeout=30)
        if r.status_code != 200:
            return None
        data = r.json()
    except Exception:
        return None

    return data.get("ambs", {}).get("auctions", [])


def _extract_amount(op: dict[str, Any], security_type: str) -> float:
    """Treasury ops always carry totalParAmtAccepted. MBS ops differ by
    sub-type -- Specified Pool ops carry totalAcceptedCurrFace, TBA ops carry
    totalAmtAcceptedPar -- try both, default to 0.0 rather than raising if
    neither is present."""
    if security_type == "tsy":
        return float(op.get("totalParAmtAccepted") or 0)
    return float(op.get("totalAcceptedCurrFace") or op.get("totalAmtAcceptedPar") or 0)


def run_balance_sheet_watch(conn: sqlite3.Connection) -> dict[str, Any]:
    """Polls both SOMA APIs independently, upserts every operation (any type,
    either leg) into balance_sheet_watch_operations (dedupe-safe), and
    returns the Outright-purchase ones newly-seen this run AND at/above
    BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD, plus the trailing rolling
    purchase/sale totals. A single leg's fetch failure does not blank the
    run -- whatever leg succeeded is still processed."""
    treasury_ops = fetch_recent_treasury_operations()
    ambs_ops = fetch_recent_ambs_operations()
    tsy_ok = treasury_ops is not None
    ambs_ok = ambs_ops is not None

    new_alerts: list[dict[str, Any]] = []
    for security_type, ops in (("tsy", treasury_ops or []), ("ambs", ambs_ops or [])):
        for op in ops:
            operation_id = op.get("operationId")
            if not operation_id:
                continue
            operation_type = op.get("operationType", "")
            operation_direction = op.get("operationDirection")
            operation_date = op.get("operationDate", "")
            settlement_date = op.get("settlementDate")
            amount = _extract_amount(op, security_type)

            already_seen = db.has_seen_balance_sheet_operation(conn, operation_id)
            db.insert_balance_sheet_watch_operation(
                conn,
                operation_id=operation_id,
                security_type=security_type,
                operation_type=operation_type,
                operation_direction=operation_direction,
                operation_date=operation_date,
                settlement_date=settlement_date,
                amount_accepted=amount,
            )
            if already_seen:
                continue
            is_outright_purchase = operation_type.startswith("Outright") and operation_direction == "P"
            if is_outright_purchase and amount >= config.BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD:
                new_alerts.append({
                    "operation_id": operation_id,
                    "security_type": security_type,
                    "operation_type": operation_type,
                    "operation_date": operation_date,
                    "amount": amount,
                })

    rolling = db.get_balance_sheet_watch_rolling_totals(conn, config.BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS)
    rolling_alert = rolling["purchases"] >= config.BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD

    return {
        "ok": tsy_ok or ambs_ok,
        "tsy_ok": tsy_ok,
        "ambs_ok": ambs_ok,
        "new_alerts": new_alerts,
        "rolling": rolling,
        "rolling_alert": rolling_alert,
    }


_SECURITY_LABELS = {"tsy": "Treasury", "ambs": "MBS"}


def render_balance_sheet_watch_report(conn: sqlite3.Connection, result: dict[str, Any]) -> str:
    rows = db.get_recent_balance_sheet_watch_operations(conn, limit=15)
    lines = [
        "# Balance Sheet Watch",
        "",
        "What this is: polls the NY Fed's public SOMA Treasury + Agency MBS "
        "results APIs every 6 hours for OUTRIGHT purchase/sale operations -- "
        "the operations that permanently change the Fed's actual securities "
        "holdings (the real QE/QT signal), as distinct from Repo Watch's "
        "short-term repo plumbing. Dollar Roll / Coupon Swap operations are "
        "balance-sheet-neutral and are logged below but never alert-eligible. "
        "Pings WhatsApp the moment a single outright purchase clears "
        f"${config.BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD / 1e9:,.0f}B, or the "
        f"trailing {config.BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS}-day outright "
        f"purchase total clears ${config.BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD / 1e9:,.0f}B. "
        "Advisor notes only; no trade action is ever suggested here (see SOUL.md).",
        "",
        f"## Run: {_today_sydney()}",
        "",
        f"Trailing {config.BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS}-day outright totals: "
        f"${result['rolling']['purchases'] / 1e9:,.2f}B purchases (QE), "
        f"${result['rolling']['sales'] / 1e9:,.2f}B sales (QT)",
        "",
        "| Date | Security | Type | Direction | Amount |",
        "|------|----------|------|-----------|--------|",
    ]
    if not rows:
        lines.append("| — | — | — | — | no operations tracked yet |")
    for r in rows:
        lines.append(
            f"| {r['operation_date']} | {_SECURITY_LABELS.get(r['security_type'], r['security_type'])} | "
            f"{r['operation_type']} | {r['operation_direction'] or '—'} | "
            f"${r['amount_accepted'] / 1e9:,.2f}B |"
        )

    lines += ["", "### New Alerts This Run"]
    if result["new_alerts"]:
        for a in result["new_alerts"]:
            lines.append(
                f"- **{a['operation_date']}** ({_SECURITY_LABELS.get(a['security_type'], a['security_type'])} "
                f"{a['operation_type']}) -- ${a['amount'] / 1e9:,.2f}B accepted"
            )
    if result["rolling_alert"] and not result["new_alerts"]:
        lines.append(
            f"- Rolling {config.BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS}-day purchase total crossed "
            f"${config.BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD / 1e9:,.0f}B -- "
            f"no single operation exceeded ${config.BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD / 1e9:,.0f}B"
        )
    if not result["new_alerts"] and not result["rolling_alert"]:
        lines.append("No new alert-worthy operations this run.")

    if not result["tsy_ok"]:
        lines.append("")
        lines.append("Treasury leg unavailable this run -- see heartbeat logs.")
    if not result["ambs_ok"]:
        lines.append("")
        lines.append("MBS leg unavailable this run -- see heartbeat logs.")

    lines += ["", f"Last auto-generated: {_today_sydney()}."]
    return "\n".join(lines) + "\n"


def write_report(conn: sqlite3.Connection, result: dict[str, Any]) -> None:
    config.BALANCE_SHEET_WATCH_REPORT_PATH.write_text(
        render_balance_sheet_watch_report(conn, result), encoding="utf-8"
    )


def notify(result: dict[str, Any]) -> None:
    """Sends exactly one WhatsApp message every run -- mirrors Repo Watch's
    every-run behavior (Shaun's 2026-12-20 request). Four states: both legs
    failed, one leg failed (report on the surviving leg, call out the
    degraded one), a new alert-worthy operation or rolling-total breach, or a
    clean run."""
    import sys
    from pathlib import Path

    _scripts_dir = Path(__file__).resolve().parent.parent.parent.parent / ".claude" / "scripts"
    sys.path.insert(0, str(_scripts_dir))
    from notifications import send_toast_notification, send_whatsapp_notification

    rolling_line = (
        f"Trailing {config.BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS}-day purchase total: "
        f"${result['rolling']['purchases'] / 1e9:,.2f}B"
    )

    degraded_note = None
    if result["ok"] and not (result["tsy_ok"] and result["ambs_ok"]):
        leg = "Treasury" if not result["tsy_ok"] else "MBS"
        degraded_note = f"({leg} leg unavailable this run)"

    if not result["ok"]:
        header = "⚠️ Balance Sheet Watch — check failed"
        body = f"{header}\n\nCouldn't fetch either NY Fed SOMA API this run -- will retry next poll."
    elif result["new_alerts"] or result["rolling_alert"]:
        header = "🚨 Fed Balance Sheet — QE detected"
        lines = [header]
        if degraded_note:
            lines.append(degraded_note)
        lines.append("")
        for a in result["new_alerts"]:
            lines.append(
                f"${a['amount'] / 1e9:,.2f}B accepted ({_SECURITY_LABELS.get(a['security_type'], a['security_type'])} "
                f"{a['operation_type']}) -- {a['operation_date']}"
            )
        if result["rolling_alert"] and not result["new_alerts"]:
            lines.append(
                f"Rolling {config.BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS}-day total crossed "
                f"${config.BALANCE_SHEET_WATCH_ROLLING_ALERT_THRESHOLD_USD / 1e9:,.0f}B -- "
                f"no single operation exceeded ${config.BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD / 1e9:,.0f}B"
            )
        lines += ["", rolling_line]
        body = "\n".join(lines)
    else:
        header = "✅ Balance Sheet Watch — no QE-relevant purchases above threshold"
        body_lines = [header]
        if degraded_note:
            body_lines.append(degraded_note)
        body_lines += ["", rolling_line]
        body = "\n".join(body_lines)

    send_toast_notification("Balance Sheet Watch", header)
    send_whatsapp_notification(body)
