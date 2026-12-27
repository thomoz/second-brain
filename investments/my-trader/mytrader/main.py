"""Unified CLI for my-trader."""

from __future__ import annotations

import argparse


def _open_conn():
    from scripts.db import get_connection, init_db

    from .config import DB_PATH
    from .db import init_mytrader_tables

    init_db(DB_PATH)
    conn = get_connection(DB_PATH)
    init_mytrader_tables(conn)
    return conn


def _print_assessment(result: dict) -> None:
    print(f"\n=== {result['ticker']} ===")
    if result.get("mlp"):
        print(f"MLP — skipped: {result['mlp_name']} is structured as a Master Limited Partnership.")
        return
    if result["excluded"]:
        print(f"EXCLUDED: {result['exclusion_reason']}")
        return
    if result["exclusion_reason"]:
        print(f"REVIEW: {result['exclusion_reason']}")
    if not result["data_available"]:
        print("No market data available.")
    for check in result["checks"]:
        print(f"  [{check.verdict:<7}] {check.name:<14} {check.detail}")
    if result["briefs_finance_score"] is not None:
        score = result["briefs_finance_score"]
        provisional = " (provisional)" if score["provisional"] else ""
        print(f"\nBriefs Finance score: {score['score']}/100{provisional}")
    else:
        print("\nBriefs Finance score: no history for this ticker")

    principles = next((c for c in result["checks"] if c.name == "principles_fit"), None)
    if principles is not None and principles.data.get("results"):
        macro_as_of = principles.data.get("macro_snapshot_as_of")
        macro_note = f" (macro regime as of {macro_as_of})" if macro_as_of else " (no cached macro snapshot — run Monitor at least once)"
        print(f"\nPrinciples fit (Find's own read, graded against all 9 frameworks{macro_note}):")
        for p in sorted(principles.data["results"], key=lambda r: r["score"], reverse=True):
            print(f"  {p['principle']:<10}: {p['score']:>3}/100 — {p['reasoning']}")
        filing_types = principles.data.get("filing_types_used") or []
        if filing_types:
            print(f"  (includes SEC filing read: {', '.join(filing_types)})")
        asx_types = principles.data.get("asx_announcement_types_used") or []
        if asx_types:
            print(f"  (includes ASX announcement read: {', '.join(asx_types)})")


def cmd_find(args) -> None:
    from .find import lookup_ticker

    conn = _open_conn()
    result = lookup_ticker(args.ticker, conn)
    conn.close()
    _print_assessment(result)


def cmd_watchlist_add(args) -> None:
    from .find import add_to_watchlist

    conn = _open_conn()
    add_to_watchlist(args.ticker, args.name, args.asset_type, args.bucket, args.notes, conn)
    conn.close()
    print(f"Added {args.ticker} to watchlist (bucket {args.bucket}).")


def cmd_watchlist_remove(args) -> None:
    from .db import delete_watchlist_row
    from .snapshot import regenerate_all
    from .tickers import normalize

    conn = _open_conn()
    ticker = normalize(args.ticker)
    count = delete_watchlist_row(conn, ticker, args.bucket)
    if count:
        regenerate_all(conn)
    conn.close()
    print(f"Removed {count} watchlist row(s) for {ticker}.")


def cmd_watchlist_move_bucket(args) -> None:
    from .db import (
        delete_watchlist_row, get_all_watchlist, get_watchlist_row, set_watch_group,
        set_watch_note, update_watchlist_return_data, upsert_watchlist_row,
    )
    from .snapshot import regenerate_all
    from .tickers import normalize

    conn = _open_conn()
    ticker = normalize(args.ticker)

    if args.from_bucket is not None:
        row = get_watchlist_row(conn, ticker, args.from_bucket)
    else:
        matches = [w for w in get_all_watchlist(conn) if w["ticker"] == ticker]
        if len(matches) > 1:
            buckets = ", ".join(m["bucket"] for m in matches)
            conn.close()
            print(f"{ticker} exists in multiple buckets ({buckets}) — specify --from-bucket.")
            return
        row = matches[0] if matches else None

    if row is None:
        conn.close()
        print(f"No watchlist row found for {ticker}.")
        return

    delete_watchlist_row(conn, ticker, row["bucket"])
    upsert_watchlist_row(
        conn, ticker=ticker, name=row["name"], asset_type=row["asset_type"],
        bucket=args.to_bucket, status=row["status"], notes=row["notes"],
        source=row["source"], last_expense_ratio=row["last_expense_ratio"],
    )
    if row["dividend_yield_pct"] is not None or row["ten_year_return_pct"] is not None:
        update_watchlist_return_data(
            conn, ticker, args.to_bucket, row["dividend_yield_pct"], row["ten_year_return_pct"],
        )
    if row["watch_note"]:  # carry the keep-an-eye-on flag across the move
        set_watch_note(conn, ticker, row["watch_note"])
        if row["watch_group"]:  # ...and its named sub-block, if any
            set_watch_group(conn, ticker, row["watch_group"])
    regenerate_all(conn)
    conn.close()
    print(f"Moved {ticker} from bucket {row['bucket']} to {args.to_bucket}.")


def cmd_refresh_watchlist_data(args) -> None:
    from .return_data import refresh_watchlist_return_data
    from .snapshot import regenerate_all

    conn = _open_conn()
    updated = refresh_watchlist_return_data(conn)
    regenerate_all(conn)
    conn.close()
    print(f"Refreshed dividend/10Y return data for {updated} watchlist row(s) with data found.")


def cmd_watchlist_watch(args) -> None:
    from .db import set_watch_group, set_watch_note
    from .snapshot import regenerate_all
    from .tickers import normalize

    conn = _open_conn()
    ticker = normalize(args.ticker)
    count = set_watch_note(conn, ticker, args.note)
    if count and args.group:
        set_watch_group(conn, ticker, args.group)
    if count:
        regenerate_all(conn)
    conn.close()
    if count:
        block = f"'{args.group}'" if args.group else "'Keep an eye on'"
        print(f"Flagged {ticker} ({count} row(s)) — shows in the {block} block at the top of watchlist.md.")
    else:
        print(f"No watchlist row found for {ticker}. Add it first with watchlist-add.")


def cmd_watchlist_rank(args) -> None:
    from . import config
    from .db import set_crash_discount_rank
    from .snapshot import regenerate_all
    from .tickers import normalize

    if not 0 <= args.rank <= 10:
        print("Rank must be between 0 and 10.")
        return

    conn = _open_conn()
    ticker = normalize(args.ticker)
    count = set_crash_discount_rank(conn, ticker, config.CRASH_DISCOUNT_BUCKET, args.rank)
    if count:
        regenerate_all(conn)
    conn.close()
    if count:
        print(f"Ranked {ticker} {args.rank}/10 in Bucket 4 (Crash Discount Buys).")
    else:
        print(f"No Bucket 4 watchlist row found for {ticker}. Add it first with watchlist-add --bucket 4.")


def cmd_watchlist_unwatch(args) -> None:
    from .db import set_watch_group, set_watch_note
    from .snapshot import regenerate_all
    from .tickers import normalize

    conn = _open_conn()
    ticker = normalize(args.ticker)
    count = set_watch_note(conn, ticker, None)
    if count:
        set_watch_group(conn, ticker, None)
        regenerate_all(conn)
    conn.close()
    print(f"Cleared the keep-an-eye-on flag for {ticker} ({count} row(s)).")


def cmd_holding_buy(args) -> None:
    from .holdings_ops import add_or_update_holding

    conn = _open_conn()
    add_or_update_holding(args.ticker, args.bucket, args.qty, args.price, "buy", conn)
    conn.close()
    print(f"Bought {args.qty} {args.ticker} @ {args.price} (bucket {args.bucket}).")


def cmd_holding_sell(args) -> None:
    from .holdings_ops import add_or_update_holding

    conn = _open_conn()
    add_or_update_holding(args.ticker, args.bucket, args.qty, args.price, "sell", conn)
    conn.close()
    print(f"Sold {args.qty} {args.ticker} @ {args.price} (bucket {args.bucket}).")


def cmd_snapshot(args) -> None:
    from .snapshot import regenerate_all

    conn = _open_conn()
    regenerate_all(conn)
    conn.close()
    print("Regenerated holdings.md, watchlist.md, and synced-candidates-pending-review.md.")


def cmd_seed(args) -> None:
    from .seed import seed_confirmed_holdings

    conn = _open_conn()
    seed_confirmed_holdings(conn)
    conn.close()
    print("Seeded confirmed holdings/watchlist into the shared DB.")


def cmd_sync_candidates(args) -> None:
    from .candidate_sync import sync_new_candidates
    from .snapshot import regenerate_all

    conn = _open_conn()
    added = sync_new_candidates(conn)
    if added:
        regenerate_all(conn)
    conn.close()
    print(
        f"Synced {len(added)} new candidate(s) from Briefs Finance into "
        f"synced-candidates-pending-review.md — review and promote-candidate the ones you want."
    )


def cmd_promote_candidate(args) -> None:
    from .db import delete_pending_candidate, get_pending_candidate, upsert_watchlist_row
    from .snapshot import regenerate_all
    from .tickers import normalize

    conn = _open_conn()
    ticker = normalize(args.ticker)
    pending = get_pending_candidate(conn, ticker)
    if pending is None:
        conn.close()
        print(f"No pending candidate found for {ticker}.")
        return

    upsert_watchlist_row(
        conn, ticker=ticker, name=pending["company_name"], asset_type=args.asset_type,
        bucket=args.bucket, status=args.status, notes=pending["buy_thesis"] or "",
        source=pending["source"],
    )
    delete_pending_candidate(conn, ticker)
    regenerate_all(conn)
    conn.close()
    print(f"Promoted {ticker} to watchlist (bucket {args.bucket}, status {args.status}).")


def cmd_dismiss_candidate(args) -> None:
    from .db import delete_pending_candidate
    from .snapshot import regenerate_all
    from .tickers import normalize

    conn = _open_conn()
    ticker = normalize(args.ticker)
    count = delete_pending_candidate(conn, ticker)
    if count:
        regenerate_all(conn)
    conn.close()
    print(f"Dismissed {count} pending candidate(s) for {ticker}.")


def cmd_sync_ibkr(args) -> None:
    import subprocess

    from .ibkr_remote_write import push_positions_remote
    from .ibkr_sync import fetch_account_summary, fetch_positions

    try:
        positions = fetch_positions()
    except Exception as e:
        print(
            f"Could not connect to IB Gateway: {e}\n"
            "Make sure IB Gateway is open and logged in — see "
            "investments/my-trader/ibkr-setup-guide.md for setup and troubleshooting."
        )
        return

    summary = fetch_account_summary()
    # positions/summary are fetched locally (IB Gateway only runs here); the diff
    # against tracked holdings and any resulting write happen on the VPS, the single
    # source of truth for investments.db (see .agent/plans/investments-db-ssh-single-source.md).
    push_positions_remote(positions, summary, apply=args.apply)

    if args.apply:
        # ibkr_remote_apply.py (VPS-side) already committed + pushed holdings.md/
        # watchlist.md by the time the SSH call above returns -- see its own
        # docstring -- so this pull is deterministic, not a race against
        # second-brain-vaultsync.timer's 2-minute cycle.
        print("\nPulling latest holdings.md/watchlist.md from the VPS...")
        result = subprocess.run(["git", "pull", "--no-rebase"], capture_output=True, text=True)
        if result.returncode == 0:
            print((result.stdout or "").strip() or "Already up to date.")
        else:
            print(
                "git pull failed — pull manually to see the updated holdings.md:\n"
                + ((result.stderr or "").strip() or "(no error output)")
            )


def cmd_gold_backtest(args) -> None:
    from .db import upsert_gold_backtest_results
    from .gold_backtest import print_stats, run_backtest

    conn = _open_conn()
    results = run_backtest()
    upsert_gold_backtest_results(conn, results)
    conn.close()
    print_stats(results)


def cmd_cash_value_scan(args) -> None:
    from .cash_value_scan import run_scan, write_report
    from .config import CASH_VALUE_RATIO_THRESHOLD

    conn = _open_conn()  # read-only use -- tag held/watchlist rows only
    result = run_scan(conn)
    conn.close()
    write_report(result)
    if result.get("stale"):
        print(
            "Cash-value scan: Finviz fetch FAILED — kept the previous "
            "cash-value-report.md with a STALE banner."
        )
        return
    if result.get("degraded"):
        print(
            f"Cash-value scan: Yahoo Finance RATE-LIMITED this run "
            f"({result['asx_usable']}/{result['asx_scanned']} ASX names returned data) "
            f"— kept the previous cash-value-report.md with a DEGRADED banner. "
            f"Re-run in an hour or so."
        )
        return
    asx_note = " (ASX universe unavailable)" if result.get("asx_unavailable") else ""
    print(
        f"Cash-value scan complete: {result['qualifying_count']} name(s) at "
        f">={CASH_VALUE_RATIO_THRESHOLD * 100:.0f}% net cash / market cap{asx_note}. "
        f"See investments/my-trader/cash-value-report.md"
    )


def cmd_scan_earnings_watch(args) -> None:
    from .earnings_watch import maybe_notify, run_earnings_watch, write_report

    conn = _open_conn()
    result = run_earnings_watch(conn)
    conn.close()
    write_report(result)
    maybe_notify(result)
    print(
        f"Earnings watch complete: checked {result['checked_holdings']} holding(s), "
        f"{len(result['new_alerts'])} new alert(s). See investments/my-trader/earnings-watch-report.md"
    )


def cmd_price_check_list(args) -> None:
    """Read-only status view -- price-check-list.md (not this command) is how a
    ticker gets added/removed/changed; run scan-price-check (or wait for the
    4-hourly timer) to pick up an edit."""
    from . import db

    conn = _open_conn()
    rows = db.get_all_price_checks(conn)
    conn.close()
    if not rows:
        print("No price checks tracked. Add a row to investments/my-trader/price-check-list.md.")
        return
    for r in rows:
        side = r["last_side"] or "not yet checked"
        last_price = f", last price {r['last_price']:,.2f}" if r["last_price"] is not None else ""
        print(f"{r['ticker']:<8} target {r['target_price']:>10,.2f}  ({side}{last_price})")


def cmd_scan_price_check(args) -> None:
    from .price_check import maybe_notify, run_price_check, write_report

    conn = _open_conn()
    result = run_price_check(conn)
    conn.close()
    write_report(result)
    maybe_notify(result)
    print(
        f"Price check complete: checked {len(result['checked'])} ticker(s), "
        f"{len(result['crossed'])} crossed. See investments/my-trader/price-check-report.md"
    )


def cmd_repo_watch_status(args) -> None:
    """Read-only status view -- shows every Repo operation this tool has
    tracked so far plus the trailing rolling total; run scan-repo-watch (or
    wait for the 6-hourly timer) to pull fresh operations."""
    from . import config, db

    conn = _open_conn()
    rows = db.get_recent_repo_watch_operations(conn, limit=15)
    rolling_total = db.get_repo_watch_rolling_total(conn, config.REPO_WATCH_ROLLING_WINDOW_DAYS)
    conn.close()
    if not rows:
        print("No Repo operations tracked yet. Run scan-repo-watch or wait for the 6-hourly timer.")
        return
    print(f"Trailing {config.REPO_WATCH_ROLLING_WINDOW_DAYS}-day Repo total: ${rolling_total / 1e9:,.2f}B")
    for r in rows:
        print(f"{r['operation_date']}  {r['term'] or '—':<10} ${r['amount_accepted'] / 1e9:,.2f}B")


def cmd_scan_repo_watch(args) -> None:
    from .repo_watch import notify, run_repo_watch, write_report

    conn = _open_conn()
    result = run_repo_watch(conn)
    write_report(conn, result)
    conn.close()
    notify(result)
    print(
        f"Repo watch complete: {len(result['new_alerts'])} new alert-worthy operation(s). "
        "See investments/my-trader/repo-watch-report.md"
    )


def cmd_balance_sheet_watch_status(args) -> None:
    """Read-only status view -- shows every SOMA operation this tool has
    tracked so far plus the trailing rolling purchase/sale totals; run
    scan-balance-sheet-watch (or wait for the 6-hourly timer) to pull fresh
    operations."""
    from . import config, db

    conn = _open_conn()
    rows = db.get_recent_balance_sheet_watch_operations(conn, limit=15)
    rolling = db.get_balance_sheet_watch_rolling_totals(conn, config.BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS)
    conn.close()
    if not rows:
        print("No Balance Sheet Watch operations tracked yet. Run scan-balance-sheet-watch or wait for the timer.")
        return
    print(
        f"Trailing {config.BALANCE_SHEET_WATCH_ROLLING_WINDOW_DAYS}-day outright totals: "
        f"${rolling['purchases'] / 1e9:,.2f}B purchases, ${rolling['sales'] / 1e9:,.2f}B sales"
    )
    for r in rows:
        print(
            f"{r['operation_date']}  {r['security_type']:<4} {r['operation_type']:<30} "
            f"{r['operation_direction'] or '—':<2} ${r['amount_accepted'] / 1e9:,.2f}B"
        )


def cmd_scan_balance_sheet_watch(args) -> None:
    from .balance_sheet_watch import notify, run_balance_sheet_watch, write_report

    conn = _open_conn()
    result = run_balance_sheet_watch(conn)
    write_report(conn, result)
    conn.close()
    notify(result)
    print(
        f"Balance sheet watch complete: {len(result['new_alerts'])} new alert-worthy operation(s). "
        "See investments/my-trader/balance-sheet-watch-report.md"
    )


def cmd_liquidity_watch_status(args) -> None:
    """Read-only status view -- shows recent TGA closing balance and reserve
    balance observations this tool has tracked so far; run
    scan-liquidity-watch (or wait for the 6-hourly timer) to pull fresh
    observations."""
    from . import db

    conn = _open_conn()
    tga_rows = db.get_recent_liquidity_watch_observations(conn, "tga", limit=15)
    reserves_rows = db.get_recent_liquidity_watch_observations(conn, "reserves", limit=15)
    conn.close()
    if not tga_rows and not reserves_rows:
        print("No Liquidity Watch observations tracked yet. Run scan-liquidity-watch or wait for the timer.")
        return
    print("TGA closing balance (recent):")
    for r in tga_rows:
        delta = f"${r['delta_vs_prior_usd'] / 1e9:+,.2f}B" if r["delta_vs_prior_usd"] is not None else "—"
        print(f"  {r['as_of_date']}  ${r['value_usd'] / 1e9:,.2f}B  {delta}")
    print("Reserve balance (recent):")
    for r in reserves_rows:
        delta = f"${r['delta_vs_prior_usd'] / 1e9:+,.2f}B" if r["delta_vs_prior_usd"] is not None else "—"
        print(f"  {r['as_of_date']}  ${r['value_usd'] / 1e9:,.2f}B  {delta}")


def cmd_scan_liquidity_watch(args) -> None:
    from .liquidity_watch import notify, run_liquidity_watch, write_report

    conn = _open_conn()
    result = run_liquidity_watch(conn)
    write_report(conn, result)
    conn.close()
    notified = False
    if result["should_notify"]:
        notify(result)
        notified = True
    print(
        f"Liquidity watch complete: new_tga={result['new_tga']}, new_reserves={result['new_reserves']}, "
        f"WhatsApp sent={notified}. See investments/my-trader/liquidity-watch-report.md"
    )


def cmd_render_liquidity_timers(args) -> None:
    from .render_liquidity_timers import render_liquidity_timers

    written = render_liquidity_timers()
    print(f"Regenerated {len(written)} timer file(s).")


def cmd_monitor(args) -> None:
    from .monitor import maybe_notify, run_monitor, write_report

    conn = _open_conn()
    result = run_monitor(conn)
    conn.close()
    write_report(result)
    maybe_notify(result)
    print(
        f"Monitor complete: {len(result['new_alerts'])} new alert(s), "
        f"{len(result['open_alerts'])} open. See investments/my-trader/my-trader-report.md"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="my-trader — personal investing Find tool")
    subparsers = parser.add_subparsers(dest="command")

    p_find = subparsers.add_parser("find", help="Ephemeral assessment of a ticker")
    p_find.add_argument("--ticker", required=True)

    p_watch = subparsers.add_parser("watchlist-add", help="Add a ticker to the watchlist")
    p_watch.add_argument("--ticker", required=True)
    p_watch.add_argument("--name", required=True)
    p_watch.add_argument("--asset-type", dest="asset_type", required=True)
    p_watch.add_argument("--bucket", required=True)
    p_watch.add_argument("--notes", default="")

    p_watch_remove = subparsers.add_parser("watchlist-remove", help="Remove a ticker from the watchlist")
    p_watch_remove.add_argument("--ticker", required=True)
    p_watch_remove.add_argument("--bucket", default=None, help="Omit to remove from every bucket")

    p_watch_move = subparsers.add_parser("watchlist-move-bucket", help="Move a watchlist ticker to a different bucket")
    p_watch_move.add_argument("--ticker", required=True)
    p_watch_move.add_argument("--to-bucket", dest="to_bucket", required=True)
    p_watch_move.add_argument(
        "--from-bucket", dest="from_bucket", default=None,
        help="Omit if the ticker exists in exactly one bucket",
    )

    p_watch_flag = subparsers.add_parser(
        "watchlist-watch",
        help="Flag a watchlist ticker for the 'Keep an eye on' block at the top of watchlist.md",
    )
    p_watch_flag.add_argument("--ticker", required=True)
    p_watch_flag.add_argument("--note", required=True, help="Short reason, shown in the block")
    p_watch_flag.add_argument(
        "--group", default=None,
        help="Optional named sub-block below the default 'Keep an eye on' block "
             "(e.g. a theme name like 'Alternative Energy Transport')",
    )

    p_watch_unflag = subparsers.add_parser(
        "watchlist-unwatch", help="Clear the keep-an-eye-on flag from a watchlist ticker",
    )
    p_watch_unflag.add_argument("--ticker", required=True)

    p_watch_rank = subparsers.add_parser(
        "watchlist-rank",
        help="Set a Bucket 4 (Crash Discount Buys) ticker's 0-10 must-buy rank",
    )
    p_watch_rank.add_argument("--ticker", required=True)
    p_watch_rank.add_argument("--rank", type=int, required=True, help="0-10, 10 = must-buy")

    subparsers.add_parser(
        "refresh-watchlist-data",
        help="Fetch dividend yield + 10Y return for every watchlist row via yfinance",
    )

    p_buy = subparsers.add_parser("holding-buy", help="Record a buy against a holding")
    p_buy.add_argument("--ticker", required=True)
    p_buy.add_argument("--bucket", required=True)
    p_buy.add_argument("--qty", type=float, required=True)
    p_buy.add_argument("--price", type=float, required=True)

    p_sell = subparsers.add_parser("holding-sell", help="Record a sell against a holding")
    p_sell.add_argument("--ticker", required=True)
    p_sell.add_argument("--bucket", required=True)
    p_sell.add_argument("--qty", type=float, required=True)
    p_sell.add_argument("--price", type=float, required=True)

    subparsers.add_parser("snapshot", help="Regenerate holdings.md / watchlist.md from the DB")
    subparsers.add_parser("seed", help="One-time migration of Confirmed So Far rows into the DB")
    subparsers.add_parser("monitor", help="Scheduled re-check of all holdings + vetted watchlist")
    subparsers.add_parser(
        "sync-candidates",
        help="Pull new Briefs Finance recommendations into synced-candidates-pending-review.md",
    )
    subparsers.add_parser(
        "gold-backtest",
        help="Force a fresh backtest of gold's macro signals + technical indicators (slow, on-demand)",
    )
    subparsers.add_parser(
        "cash-value-scan",
        help="Screen US + ASX for companies with net cash >= 0.8x market cap and "
             "positive cash flow (writes cash-value-report.md)",
    )
    subparsers.add_parser(
        "scan-earnings-watch",
        help="Daily early-warning check on holdings for signs of deteriorating "
             "earnings -- estimate-revision trend, earnings-relevant SEC 8-Ks, "
             "guidance search (writes earnings-watch-report.md)",
    )

    subparsers.add_parser(
        "price-check-list", help="List current price checks and their status (read-only -- "
                                  "edit price-check-list.md to add/remove/change a ticker)",
    )
    subparsers.add_parser(
        "scan-price-check",
        help="Sync price-check-list.md, then check every tracked ticker's price "
             "against its target, pinging WhatsApp on any crossing "
             "(writes price-check-report.md)",
    )

    subparsers.add_parser(
        "repo-watch-status",
        help="List tracked NY Fed Repo operations + trailing rolling total (read-only)",
    )
    subparsers.add_parser(
        "scan-repo-watch",
        help="Poll the NY Fed Repo Operations API, pinging WhatsApp on any new "
             "Repo (liquidity-adding) operation at/above REPO_WATCH_ALERT_THRESHOLD_USD "
             "(writes repo-watch-report.md)",
    )

    subparsers.add_parser(
        "balance-sheet-watch-status",
        help="List tracked NY Fed SOMA Treasury/MBS outright operations + trailing rolling "
             "purchase/sale totals (read-only)",
    )
    subparsers.add_parser(
        "scan-balance-sheet-watch",
        help="Poll the NY Fed SOMA Treasury + Agency MBS APIs, pinging WhatsApp on any new "
             "outright purchase at/above BALANCE_SHEET_WATCH_ALERT_THRESHOLD_USD or a rolling "
             "total breach (writes balance-sheet-watch-report.md)",
    )
    subparsers.add_parser(
        "liquidity-watch-status",
        help="List tracked TGA closing balance + reserve balance observations (read-only)",
    )
    subparsers.add_parser(
        "scan-liquidity-watch",
        help="Poll the Treasury Fiscal Data API (TGA) + Fed H.4.1 XML (reserves), pinging "
             "WhatsApp only when a source has new data at/above its alert threshold, new data "
             "with no threshold breach, or when both sources fail to fetch "
             "(writes liquidity-watch-report.md)",
    )
    subparsers.add_parser(
        "render-liquidity-timers",
        help="Regenerate all three (Repo Watch + Balance Sheet Watch + Liquidity Watch) systemd "
             ".timer files from config.LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS",
    )

    p_promote = subparsers.add_parser(
        "promote-candidate", help="Move a pending synced candidate into the real watchlist",
    )
    p_promote.add_argument("--ticker", required=True)
    p_promote.add_argument("--bucket", default="unassigned")
    p_promote.add_argument("--asset-type", dest="asset_type", default="stock")
    p_promote.add_argument("--status", default="raw", choices=["raw", "discussed"])

    p_dismiss = subparsers.add_parser(
        "dismiss-candidate", help="Discard a pending synced candidate without adding it to the watchlist",
    )
    p_dismiss.add_argument("--ticker", required=True)

    p_sync_ibkr = subparsers.add_parser(
        "sync-ibkr",
        help="Connect to a local IB Gateway and diff real positions against tracked holdings "
             "(read-only, on-demand, local-only — see ibkr-setup-guide.md)",
    )
    p_sync_ibkr.add_argument(
        "--apply", action="store_true",
        help="Commit qty/avg-price corrections for matched tickers, add new IBKR "
             "positions straight to holdings (bucket 'unassigned' until you re-bucket "
             "them yourself), and remove holdings IBKR no longer reports (fully sold) "
             "(default: dry run, prints the diff only)",
    )

    args = parser.parse_args()

    dispatch = {
        "find": cmd_find,
        "watchlist-add": cmd_watchlist_add,
        "watchlist-remove": cmd_watchlist_remove,
        "watchlist-move-bucket": cmd_watchlist_move_bucket,
        "watchlist-watch": cmd_watchlist_watch,
        "watchlist-unwatch": cmd_watchlist_unwatch,
        "watchlist-rank": cmd_watchlist_rank,
        "holding-buy": cmd_holding_buy,
        "holding-sell": cmd_holding_sell,
        "snapshot": cmd_snapshot,
        "seed": cmd_seed,
        "monitor": cmd_monitor,
        "sync-candidates": cmd_sync_candidates,
        "gold-backtest": cmd_gold_backtest,
        "cash-value-scan": cmd_cash_value_scan,
        "scan-earnings-watch": cmd_scan_earnings_watch,
        "price-check-list": cmd_price_check_list,
        "scan-price-check": cmd_scan_price_check,
        "repo-watch-status": cmd_repo_watch_status,
        "scan-repo-watch": cmd_scan_repo_watch,
        "balance-sheet-watch-status": cmd_balance_sheet_watch_status,
        "scan-balance-sheet-watch": cmd_scan_balance_sheet_watch,
        "liquidity-watch-status": cmd_liquidity_watch_status,
        "scan-liquidity-watch": cmd_scan_liquidity_watch,
        "render-liquidity-timers": cmd_render_liquidity_timers,
        "promote-candidate": cmd_promote_candidate,
        "dismiss-candidate": cmd_dismiss_candidate,
        "refresh-watchlist-data": cmd_refresh_watchlist_data,
        "sync-ibkr": cmd_sync_ibkr,
    }

    if args.command in dispatch:
        dispatch[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
