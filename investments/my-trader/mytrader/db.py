"""holdings / watchlist / alert_history schema + CRUD, built on briefs-finance's shared DB connection."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_watchlist_return_columns(conn: sqlite3.Connection) -> None:
    """Additive migration for the dividend-yield/10Y-return enrichment columns and
    the watch_note flag — ALTER TABLE ADD COLUMN rather than a CREATE TABLE change,
    so it's safe to run against a watchlist table that already has real rows."""
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(watchlist)")}
    with conn:
        if "dividend_yield_pct" not in cols:
            conn.execute("ALTER TABLE watchlist ADD COLUMN dividend_yield_pct REAL")
        if "ten_year_return_pct" not in cols:
            conn.execute("ALTER TABLE watchlist ADD COLUMN ten_year_return_pct REAL")
        if "return_data_updated_at" not in cols:
            conn.execute("ALTER TABLE watchlist ADD COLUMN return_data_updated_at TEXT")
        if "watch_note" not in cols:
            # NULL = not flagged; a non-empty string = "keep an eye on this", and the
            # string is the reason, surfaced at the top of watchlist.md.
            conn.execute("ALTER TABLE watchlist ADD COLUMN watch_note TEXT")
        if "watch_group" not in cols:
            # NULL = the flagged row renders in the default "Keep an eye on" block;
            # a non-empty string names a themed sub-block rendered below it in the
            # same table style (e.g. "Alternative Energy Transport"). Only meaningful
            # alongside a non-null watch_note.
            conn.execute("ALTER TABLE watchlist ADD COLUMN watch_group TEXT")
        if "crash_discount_rank" not in cols:
            # 0-10 (10 = must-buy), meaningful only for Bucket 4 rows -- sorts the
            # "Crash Discount Buys" table in watchlist.md. NULL = not yet ranked.
            conn.execute("ALTER TABLE watchlist ADD COLUMN crash_discount_rank INTEGER")


def init_mytrader_tables(conn: sqlite3.Connection) -> None:
    with conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS holdings (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker              TEXT NOT NULL,
                name                TEXT,
                asset_type          TEXT NOT NULL,
                bucket              TEXT NOT NULL,
                qty                 REAL NOT NULL,
                avg_price           REAL NOT NULL,
                currency            TEXT,
                last_expense_ratio  REAL,
                last_checked_at     TEXT,
                added_at            TEXT NOT NULL,
                updated_at          TEXT NOT NULL,
                UNIQUE(ticker, bucket)
            );
            CREATE TABLE IF NOT EXISTS watchlist (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker              TEXT NOT NULL,
                name                TEXT,
                asset_type          TEXT NOT NULL,
                bucket              TEXT NOT NULL,
                status              TEXT NOT NULL DEFAULT 'raw',
                notes               TEXT,
                source              TEXT NOT NULL DEFAULT 'manual',
                last_expense_ratio  REAL,
                last_checked_at     TEXT,
                added_at            TEXT NOT NULL,
                updated_at          TEXT NOT NULL,
                UNIQUE(ticker, bucket)
            );
            CREATE TABLE IF NOT EXISTS alert_history (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker          TEXT NOT NULL,
                source_table    TEXT NOT NULL,
                check_name      TEXT NOT NULL,
                severity        TEXT NOT NULL,
                message         TEXT NOT NULL,
                created_at      TEXT NOT NULL,
                acknowledged    INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS sync_state (
                key             TEXT PRIMARY KEY,
                value           TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS pending_candidates (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker          TEXT NOT NULL UNIQUE,
                company_name    TEXT,
                buy_thesis      TEXT,
                source          TEXT NOT NULL DEFAULT 'briefs_finance_ingest',
                synced_at       TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS macro_snapshot_cache (
                name            TEXT PRIMARY KEY,
                verdict         TEXT NOT NULL,
                detail          TEXT NOT NULL,
                computed_at     TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sec_cik_map (
                ticker          TEXT PRIMARY KEY,
                cik             TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sec_filing_cache (
                ticker              TEXT NOT NULL,
                filing_type         TEXT NOT NULL,
                accession_number    TEXT NOT NULL,
                summary             TEXT NOT NULL,
                fetched_at          TEXT NOT NULL,
                PRIMARY KEY (ticker, filing_type)
            );
            CREATE TABLE IF NOT EXISTS asx_announcement_cache (
                ticker              TEXT NOT NULL,
                announcement_type   TEXT NOT NULL,
                announcement_id     TEXT NOT NULL,
                summary             TEXT NOT NULL,
                fetched_at          TEXT NOT NULL,
                PRIMARY KEY (ticker, announcement_type)
            );
            CREATE TABLE IF NOT EXISTS news_events_cache (
                ticker              TEXT PRIMARY KEY,
                verdict             TEXT NOT NULL,
                detail              TEXT NOT NULL,
                fetched_at          TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS holdings_price_history (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker          TEXT NOT NULL,
                bucket          TEXT NOT NULL,
                date            TEXT NOT NULL,
                price           REAL NOT NULL,
                qty             REAL NOT NULL,
                mkt_value       REAL NOT NULL,
                recorded_at     TEXT NOT NULL,
                UNIQUE(ticker, bucket, date)
            );
            CREATE TABLE IF NOT EXISTS gold_backtest_results (
                id                      INTEGER PRIMARY KEY AUTOINCREMENT,
                signal                  TEXT NOT NULL,
                direction               TEXT NOT NULL,
                horizon_unit            TEXT NOT NULL,  -- 'day' or 'month'
                horizon_value           INTEGER NOT NULL,
                n                       INTEGER NOT NULL,
                mean_return_pct         REAL,
                median_return_pct       REAL,
                win_rate_pct            REAL,
                best_return_pct         REAL,
                worst_return_pct        REAL,
                baseline_n              INTEGER NOT NULL,
                baseline_mean_pct       REAL,
                baseline_median_pct     REAL,
                baseline_win_rate_pct   REAL,
                computed_at             TEXT NOT NULL,
                UNIQUE(signal, direction, horizon_unit, horizon_value)
            );
            CREATE TABLE IF NOT EXISTS earnings_estimate_history (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker              TEXT NOT NULL,
                date                TEXT NOT NULL,
                eps_estimate_avg    REAL,
                revenue_estimate_avg REAL,
                revisions_up_30d    INTEGER,
                revisions_down_30d  INTEGER,
                recorded_at         TEXT NOT NULL,
                UNIQUE(ticker, date)
            );
            CREATE TABLE IF NOT EXISTS earnings_watch_8k_seen (
                ticker              TEXT NOT NULL,
                accession_number    TEXT NOT NULL,
                items               TEXT NOT NULL,
                filing_date         TEXT NOT NULL,
                summary             TEXT,
                first_seen_at       TEXT NOT NULL,
                PRIMARY KEY (ticker, accession_number)
            );
            CREATE TABLE IF NOT EXISTS earnings_guidance_cache (
                ticker              TEXT PRIMARY KEY,
                verdict             TEXT NOT NULL,
                detail              TEXT NOT NULL,
                fetched_at          TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS price_checks (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker          TEXT NOT NULL UNIQUE,
                name            TEXT,
                target_price    REAL NOT NULL,
                last_side       TEXT,
                last_price      REAL,
                last_checked_at TEXT,
                added_at        TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS repo_watch_operations (
                operation_id      TEXT PRIMARY KEY,
                operation_date    TEXT NOT NULL,
                term              TEXT,
                amount_accepted   REAL NOT NULL,
                first_seen_at     TEXT NOT NULL
            );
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
            CREATE TABLE IF NOT EXISTS liquidity_watch_observations (
                source              TEXT NOT NULL,
                as_of_date          TEXT NOT NULL,
                value_usd           REAL NOT NULL,
                delta_vs_prior_usd  REAL,
                fetched_at          TEXT NOT NULL,
                PRIMARY KEY (source, as_of_date)
            );
        """)
    _ensure_watchlist_return_columns(conn)


def get_holding_row(conn: sqlite3.Connection, ticker: str, bucket: str | None = None) -> sqlite3.Row | None:
    if bucket is not None:
        return conn.execute(
            "SELECT * FROM holdings WHERE ticker = ? AND bucket = ?", (ticker, bucket)
        ).fetchone()
    return conn.execute(
        "SELECT * FROM holdings WHERE ticker = ? ORDER BY updated_at DESC LIMIT 1", (ticker,)
    ).fetchone()


def get_watchlist_row(conn: sqlite3.Connection, ticker: str, bucket: str | None = None) -> sqlite3.Row | None:
    if bucket is not None:
        return conn.execute(
            "SELECT * FROM watchlist WHERE ticker = ? AND bucket = ?", (ticker, bucket)
        ).fetchone()
    return conn.execute(
        "SELECT * FROM watchlist WHERE ticker = ? ORDER BY updated_at DESC LIMIT 1", (ticker,)
    ).fetchone()


def get_all_holdings(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM holdings ORDER BY ticker, bucket").fetchall()


def get_all_watchlist(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM watchlist ORDER BY ticker, bucket").fetchall()


def upsert_holding(
    conn: sqlite3.Connection,
    *,
    ticker: str,
    name: str | None,
    asset_type: str,
    bucket: str,
    qty: float,
    avg_price: float,
    currency: str | None = None,
    last_expense_ratio: float | None = None,
) -> None:
    """Insert or update a holding by (ticker, bucket) natural key."""
    existing = get_holding_row(conn, ticker, bucket)
    now = _now()
    with conn:
        if existing:
            conn.execute(
                """UPDATE holdings SET name = ?, asset_type = ?, qty = ?, avg_price = ?,
                   currency = ?, last_expense_ratio = ?, updated_at = ?
                   WHERE ticker = ? AND bucket = ?""",
                (name, asset_type, qty, avg_price, currency, last_expense_ratio, now, ticker, bucket),
            )
        else:
            conn.execute(
                """INSERT INTO holdings
                   (ticker, name, asset_type, bucket, qty, avg_price, currency,
                    last_expense_ratio, added_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (ticker, name, asset_type, bucket, qty, avg_price, currency,
                 last_expense_ratio, now, now),
            )


def delete_holding_if_zero(conn: sqlite3.Connection, ticker: str, bucket: str, epsilon: float = 1e-6) -> None:
    row = get_holding_row(conn, ticker, bucket)
    if row is not None and abs(row["qty"]) < epsilon:
        with conn:
            conn.execute("DELETE FROM holdings WHERE ticker = ? AND bucket = ?", (ticker, bucket))


def upsert_watchlist_row(
    conn: sqlite3.Connection,
    *,
    ticker: str,
    name: str | None,
    asset_type: str,
    bucket: str,
    status: str = "raw",
    notes: str | None = None,
    source: str = "manual",
    last_expense_ratio: float | None = None,
) -> None:
    """Insert or update a watchlist row by (ticker, bucket) natural key."""
    existing = get_watchlist_row(conn, ticker, bucket)
    now = _now()
    with conn:
        if existing:
            conn.execute(
                """UPDATE watchlist SET name = ?, asset_type = ?, status = ?, notes = ?,
                   source = ?, last_expense_ratio = ?, updated_at = ?
                   WHERE ticker = ? AND bucket = ?""",
                (name, asset_type, status, notes, source, last_expense_ratio, now, ticker, bucket),
            )
        else:
            conn.execute(
                """INSERT INTO watchlist
                   (ticker, name, asset_type, bucket, status, notes, source,
                    last_expense_ratio, added_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (ticker, name, asset_type, bucket, status, notes, source,
                 last_expense_ratio, now, now),
            )


def get_pending_candidate(conn: sqlite3.Connection, ticker: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM pending_candidates WHERE ticker = ?", (ticker,)
    ).fetchone()


def get_all_pending_candidates(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM pending_candidates ORDER BY ticker").fetchall()


def insert_pending_candidate(
    conn: sqlite3.Connection, *, ticker: str, company_name: str | None,
    buy_thesis: str | None, source: str = "briefs_finance_ingest",
) -> None:
    with conn:
        conn.execute(
            """INSERT OR IGNORE INTO pending_candidates
               (ticker, company_name, buy_thesis, source, synced_at)
               VALUES (?, ?, ?, ?, ?)""",
            (ticker, company_name, buy_thesis, source, _now()),
        )


def delete_pending_candidate(conn: sqlite3.Connection, ticker: str) -> int:
    with conn:
        cur = conn.execute("DELETE FROM pending_candidates WHERE ticker = ?", (ticker,))
        return cur.rowcount




def delete_watchlist_row(conn: sqlite3.Connection, ticker: str, bucket: str | None = None) -> int:
    """Delete a watchlist row by ticker (and bucket, if given). bucket=None deletes
    every row for that ticker across all buckets. Returns the number of rows deleted."""
    with conn:
        if bucket is not None:
            cur = conn.execute(
                "DELETE FROM watchlist WHERE ticker = ? AND bucket = ?", (ticker, bucket)
            )
        else:
            cur = conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
        return cur.rowcount


def update_watchlist_return_data(
    conn: sqlite3.Connection, ticker: str, bucket: str,
    dividend_yield_pct: float | None, ten_year_return_pct: float | None,
) -> None:
    with conn:
        conn.execute(
            """UPDATE watchlist SET dividend_yield_pct = ?, ten_year_return_pct = ?,
               return_data_updated_at = ? WHERE ticker = ? AND bucket = ?""",
            (dividend_yield_pct, ten_year_return_pct, _now(), ticker, bucket),
        )


def set_watch_note(conn: sqlite3.Connection, ticker: str, note: str | None) -> int:
    """Flag (note set) or unflag (note=None) a ticker for the "keep an eye on"
    section at the top of watchlist.md. Applies to every bucket the ticker sits in
    -- the flag is conceptually per-company, not per-bucket. Returns rows touched."""
    with conn:
        cur = conn.execute(
            "UPDATE watchlist SET watch_note = ?, updated_at = ? WHERE ticker = ?",
            (note or None, _now(), ticker),
        )
        return cur.rowcount


def set_crash_discount_rank(
    conn: sqlite3.Connection, ticker: str, bucket: str, rank: int | None,
) -> int:
    """Set (or clear, rank=None) a Bucket 4 row's 0-10 must-buy rank. Scoped to a
    single (ticker, bucket) row -- unlike watch_note, rank is bucket-4-specific, not
    a per-company flag. Returns rows touched."""
    with conn:
        cur = conn.execute(
            "UPDATE watchlist SET crash_discount_rank = ?, updated_at = ? "
            "WHERE ticker = ? AND bucket = ?",
            (rank, _now(), ticker, bucket),
        )
        return cur.rowcount


def set_watch_group(conn: sqlite3.Connection, ticker: str, group: str | None) -> int:
    """Move a flagged ticker into (group set) or out of (group=None) a named
    keep-an-eye-on sub-block. Applies to every bucket the ticker sits in, same scope
    as set_watch_note. Returns rows touched."""
    with conn:
        cur = conn.execute(
            "UPDATE watchlist SET watch_group = ?, updated_at = ? WHERE ticker = ?",
            (group or None, _now(), ticker),
        )
        return cur.rowcount


def get_watched(conn: sqlite3.Connection, group: str | None = None) -> list[sqlite3.Row]:
    """One row per flagged ticker (buckets joined if it's in several). group=None
    (default) returns the default "Keep an eye on" block's rows (watch_group IS
    NULL/empty); pass a group name to get that named sub-block's rows instead."""
    if group is None:
        return conn.execute(
            """SELECT ticker, GROUP_CONCAT(bucket, ', ') AS buckets, watch_note
               FROM watchlist
               WHERE watch_note IS NOT NULL AND watch_note != ''
                 AND (watch_group IS NULL OR watch_group = '')
               GROUP BY ticker, watch_note ORDER BY ticker"""
        ).fetchall()
    return conn.execute(
        """SELECT ticker, GROUP_CONCAT(bucket, ', ') AS buckets, watch_note
           FROM watchlist
           WHERE watch_note IS NOT NULL AND watch_note != '' AND watch_group = ?
           GROUP BY ticker, watch_note ORDER BY ticker""",
        (group,),
    ).fetchall()


def get_watch_groups(conn: sqlite3.Connection) -> list[str]:
    """Distinct named keep-an-eye-on sub-groups currently in use, alphabetical."""
    rows = conn.execute(
        """SELECT DISTINCT watch_group FROM watchlist
           WHERE watch_note IS NOT NULL AND watch_note != ''
             AND watch_group IS NOT NULL AND watch_group != ''
           ORDER BY watch_group"""
    ).fetchall()
    return [r["watch_group"] for r in rows]


def get_open_alert(
    conn: sqlite3.Connection, ticker: str, source_table: str, check_name: str
) -> sqlite3.Row | None:
    """Most recent unacknowledged alert for this (ticker, source_table, check_name),
    or None. Dedup key deliberately excludes `message` — a check's message text can
    drift run-to-run (e.g. a PE ratio nudging) without that being a new material
    event; only a flag->ok->flag transition should raise a fresh alert."""
    return conn.execute(
        """SELECT * FROM alert_history
           WHERE ticker = ? AND source_table = ? AND check_name = ? AND acknowledged = 0
           ORDER BY created_at DESC LIMIT 1""",
        (ticker, source_table, check_name),
    ).fetchone()


def insert_alert(
    conn: sqlite3.Connection, *, ticker: str, source_table: str,
    check_name: str, severity: str, message: str,
) -> None:
    now = _now()
    with conn:
        conn.execute(
            """INSERT INTO alert_history
               (ticker, source_table, check_name, severity, message, created_at, acknowledged)
               VALUES (?, ?, ?, ?, ?, ?, 0)""",
            (ticker, source_table, check_name, severity, message, now),
        )


def acknowledge_alert(conn: sqlite3.Connection, alert_id: int) -> None:
    with conn:
        conn.execute("UPDATE alert_history SET acknowledged = 1 WHERE id = ?", (alert_id,))


def get_open_alerts(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM alert_history WHERE acknowledged = 0 ORDER BY created_at DESC"
    ).fetchall()


def get_sync_watermark(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM sync_state WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def set_sync_watermark(conn: sqlite3.Connection, key: str, value: str) -> None:
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO sync_state (key, value) VALUES (?, ?)",
            (key, value),
        )


def upsert_macro_snapshot(conn: sqlite3.Connection, checks: list) -> None:
    """Persist the latest macro-indicator snapshot (all 9, regardless of verdict) so
    checks/principles_fit.py can read a cheap, cached regime read on every Find call
    instead of re-fetching MOVE/FRED/ABS/ONS live each time — those signals are
    inherently slow-moving (CPI is monthly/quarterly, credit spreads/yield curve are
    daily), so Monitor's once-a-day refresh is fresh enough. Always overwrites — only
    the latest snapshot matters, no history needed here (Monitor's own alert_history
    already tracks flagged changes over time)."""
    now = _now()
    with conn:
        for c in checks:
            conn.execute(
                """INSERT OR REPLACE INTO macro_snapshot_cache (name, verdict, detail, computed_at)
                   VALUES (?, ?, ?, ?)""",
                (c.name, c.verdict, c.detail, now),
            )


def get_macro_snapshot(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM macro_snapshot_cache ORDER BY name").fetchall()


def upsert_cik_map_bulk(conn: sqlite3.Connection, ticker_to_cik: dict[str, str]) -> None:
    """Full resync, not incremental -- company tickers get delisted/renamed, so a
    stale row must be able to disappear on refresh, not just accumulate."""
    with conn:
        conn.execute("DELETE FROM sec_cik_map")
        conn.executemany(
            "INSERT INTO sec_cik_map (ticker, cik) VALUES (?, ?)",
            list(ticker_to_cik.items()),
        )


def get_cik_for_ticker(conn: sqlite3.Connection, ticker: str) -> str | None:
    row = conn.execute("SELECT cik FROM sec_cik_map WHERE ticker = ?", (ticker,)).fetchone()
    return row["cik"] if row else None


def get_ticker_for_cik(conn: sqlite3.Connection, cik: str) -> str | None:
    """Reverse of get_cik_for_ticker -- issuer CIK -> ticker, for the
    superinvestor-filings scanner (added 2026-09-07). sec_cik_map.cik is stored as the
    plain int-string from company_tickers.json, so a zero-padded input is normalised
    with str(int(cik)) first. Dual-class tickers share one CIK -- the first row is
    fine for an alert headline."""
    row = conn.execute(
        "SELECT ticker FROM sec_cik_map WHERE cik = ? LIMIT 1", (str(int(cik)),)
    ).fetchone()
    return row["ticker"] if row else None


def get_cached_filing_summary(
    conn: sqlite3.Connection, ticker: str, filing_type: str
) -> sqlite3.Row | None:
    return conn.execute(
        """SELECT * FROM sec_filing_cache WHERE ticker = ? AND filing_type = ?""",
        (ticker, filing_type),
    ).fetchone()


def upsert_filing_summary_cache(
    conn: sqlite3.Connection, *, ticker: str, filing_type: str,
    accession_number: str, summary: str,
) -> None:
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO sec_filing_cache
               (ticker, filing_type, accession_number, summary, fetched_at)
               VALUES (?, ?, ?, ?, ?)""",
            (ticker, filing_type, accession_number, summary, _now()),
        )


def get_cached_asx_summary(
    conn: sqlite3.Connection, ticker: str, announcement_type: str
) -> sqlite3.Row | None:
    return conn.execute(
        """SELECT * FROM asx_announcement_cache WHERE ticker = ? AND announcement_type = ?""",
        (ticker, announcement_type),
    ).fetchone()


def upsert_asx_summary_cache(
    conn: sqlite3.Connection, *, ticker: str, announcement_type: str,
    announcement_id: str, summary: str,
) -> None:
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO asx_announcement_cache
               (ticker, announcement_type, announcement_id, summary, fetched_at)
               VALUES (?, ?, ?, ?, ?)""",
            (ticker, announcement_type, announcement_id, summary, _now()),
        )


def get_cached_news_events(conn: sqlite3.Connection, ticker: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM news_events_cache WHERE ticker = ?", (ticker,)
    ).fetchone()


def upsert_news_events_cache(
    conn: sqlite3.Connection, *, ticker: str, verdict: str, detail: str,
) -> None:
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO news_events_cache (ticker, verdict, detail, fetched_at)
               VALUES (?, ?, ?, ?)""",
            (ticker, verdict, detail, _now()),
        )


def upsert_gold_backtest_results(conn: sqlite3.Connection, results: dict) -> None:
    now = _now()
    with conn:
        for (signal, direction, horizon_unit, horizon_value), stats in results.items():
            b = stats["baseline"]
            conn.execute(
                """INSERT OR REPLACE INTO gold_backtest_results
                   (signal, direction, horizon_unit, horizon_value, n, mean_return_pct,
                    median_return_pct, win_rate_pct, best_return_pct, worst_return_pct,
                    baseline_n, baseline_mean_pct, baseline_median_pct,
                    baseline_win_rate_pct, computed_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (signal, direction, horizon_unit, horizon_value, stats["n"], stats["mean"],
                 stats["median"], stats["win_rate"], stats["best"], stats["worst"],
                 b["n"], b["mean"], b["median"], b["win_rate"], now),
            )


def get_gold_backtest_results(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM gold_backtest_results ORDER BY signal, direction, horizon_unit, horizon_value"
    ).fetchall()


def record_price_snapshot(
    conn: sqlite3.Connection, *, ticker: str, bucket: str, date: str,
    price: float, qty: float, mkt_value: float,
) -> None:
    """One row per (ticker, bucket, date) -- INSERT OR REPLACE so re-running Monitor
    (or any other snapshot.regenerate_all() caller) multiple times in the same day
    just overwrites with the latest price rather than accumulating duplicates."""
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO holdings_price_history
               (ticker, bucket, date, price, qty, mkt_value, recorded_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (ticker, bucket, date, price, qty, mkt_value, _now()),
        )


def get_price_history(
    conn: sqlite3.Connection, ticker: str, bucket: str | None = None
) -> list[sqlite3.Row]:
    if bucket is not None:
        return conn.execute(
            """SELECT * FROM holdings_price_history WHERE ticker = ? AND bucket = ?
               ORDER BY date""",
            (ticker, bucket),
        ).fetchall()
    return conn.execute(
        "SELECT * FROM holdings_price_history WHERE ticker = ? ORDER BY date", (ticker,)
    ).fetchall()


def get_portfolio_value_history(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Total portfolio market value per day, summed across every ticker/bucket that
    had a recorded snapshot that day -- an equity curve, not a single holding's."""
    return conn.execute(
        """SELECT date, SUM(mkt_value) AS total_mkt_value
           FROM holdings_price_history GROUP BY date ORDER BY date"""
    ).fetchall()


def record_estimate_snapshot(
    conn: sqlite3.Connection, *, ticker: str, date: str,
    eps_estimate_avg: float | None, revenue_estimate_avg: float | None,
    revisions_up_30d: int | None, revisions_down_30d: int | None,
) -> None:
    """One row per (ticker, date) -- INSERT OR REPLACE so re-running the daily
    Earnings Watch job multiple times same-day just overwrites with the latest
    reading, mirroring record_price_snapshot's exact idiom."""
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO earnings_estimate_history
               (ticker, date, eps_estimate_avg, revenue_estimate_avg,
                revisions_up_30d, revisions_down_30d, recorded_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (ticker, date, eps_estimate_avg, revenue_estimate_avg,
             revisions_up_30d, revisions_down_30d, _now()),
        )


def get_estimate_history(
    conn: sqlite3.Connection, ticker: str, since: str | None = None
) -> list[sqlite3.Row]:
    if since is not None:
        return conn.execute(
            """SELECT * FROM earnings_estimate_history WHERE ticker = ? AND date >= ?
               ORDER BY date""",
            (ticker, since),
        ).fetchall()
    return conn.execute(
        "SELECT * FROM earnings_estimate_history WHERE ticker = ? ORDER BY date", (ticker,)
    ).fetchall()


def get_cached_earnings_8k(
    conn: sqlite3.Connection, ticker: str, accession_number: str
) -> sqlite3.Row | None:
    return conn.execute(
        """SELECT * FROM earnings_watch_8k_seen WHERE ticker = ? AND accession_number = ?""",
        (ticker, accession_number),
    ).fetchone()


def upsert_earnings_8k_seen(
    conn: sqlite3.Connection, *, ticker: str, accession_number: str,
    items: str, filing_date: str, summary: str | None,
) -> None:
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO earnings_watch_8k_seen
               (ticker, accession_number, items, filing_date, summary, first_seen_at)
               VALUES (?, ?, ?, ?, ?, COALESCE(
                   (SELECT first_seen_at FROM earnings_watch_8k_seen
                    WHERE ticker = ? AND accession_number = ?), ?))""",
            (ticker, accession_number, items, filing_date, summary,
             ticker, accession_number, _now()),
        )


def get_cached_earnings_guidance(conn: sqlite3.Connection, ticker: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM earnings_guidance_cache WHERE ticker = ?", (ticker,)
    ).fetchone()


def upsert_earnings_guidance_cache(
    conn: sqlite3.Connection, *, ticker: str, verdict: str, detail: str,
) -> None:
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO earnings_guidance_cache (ticker, verdict, detail, fetched_at)
               VALUES (?, ?, ?, ?)""",
            (ticker, verdict, detail, _now()),
        )


def touch_checked(
    conn: sqlite3.Connection, table: str, ticker: str, bucket: str,
    last_expense_ratio: float | None,
) -> None:
    """Update last_checked_at (and last_expense_ratio if the check produced one) for
    a holdings/watchlist row. `table` must be "holdings" or "watchlist" — always a
    hardcoded literal from monitor.py's own call sites, never external input."""
    assert table in ("holdings", "watchlist"), f"invalid table: {table!r}"
    now = _now()
    with conn:
        if last_expense_ratio is not None:
            conn.execute(
                f"UPDATE {table} SET last_checked_at = ?, last_expense_ratio = ? "
                f"WHERE ticker = ? AND bucket = ?",
                (now, last_expense_ratio, ticker, bucket),
            )
        else:
            conn.execute(
                f"UPDATE {table} SET last_checked_at = ? WHERE ticker = ? AND bucket = ?",
                (now, ticker, bucket),
            )


# --- Price Check (ad-hoc 4-hourly crossed-a-level watch) --------------------
# Deliberately separate from watchlist/holdings -- Shaun's own "set a price and
# ping me when it's crossed" list, not tied to bucket/status semantics. This
# table is purely derived sync state from the hand-edited price-check-list.md
# (see price_check.sync_price_checks_from_list) -- never written to directly
# except by that sync. One row per ticker; a target_price change re-baselines
# last_side (see price_check.py's module docstring for why).


def get_price_check(conn: sqlite3.Connection, ticker: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM price_checks WHERE ticker = ?", (ticker,)).fetchone()


def get_all_price_checks(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM price_checks ORDER BY ticker").fetchall()


def upsert_price_check(
    conn: sqlite3.Connection, *, ticker: str, name: str | None, target_price: float,
) -> None:
    """Resets last_side/last_price to NULL on every call (including an update to
    an existing ticker's target_price) -- see price_check.py's module docstring
    for why re-baselining is required whenever the target itself changes."""
    with conn:
        conn.execute(
            """INSERT INTO price_checks (ticker, name, target_price, last_side, last_price, last_checked_at, added_at)
               VALUES (?, ?, ?, NULL, NULL, NULL, ?)
               ON CONFLICT(ticker) DO UPDATE SET
                   name = excluded.name, target_price = excluded.target_price,
                   last_side = NULL, last_price = NULL, last_checked_at = NULL""",
            (ticker, name, target_price, _now()),
        )


def delete_price_check(conn: sqlite3.Connection, ticker: str) -> int:
    with conn:
        cur = conn.execute("DELETE FROM price_checks WHERE ticker = ?", (ticker,))
        return cur.rowcount


def update_price_check_side(conn: sqlite3.Connection, ticker: str, *, side: str, price: float) -> None:
    with conn:
        conn.execute(
            "UPDATE price_checks SET last_side = ?, last_price = ?, last_checked_at = ? WHERE ticker = ?",
            (side, price, _now(), ticker),
        )


def update_price_check_name(conn: sqlite3.Connection, ticker: str, name: str | None) -> None:
    """Updates only the display name -- deliberately does NOT touch
    last_side/last_price, unlike upsert_price_check's full re-baseline. A
    name-only edit in price-check-list.md (the ticker/target_price are
    unchanged) must not wipe an already-established crossing baseline."""
    with conn:
        conn.execute("UPDATE price_checks SET name = ? WHERE ticker = ?", (name, ticker))


# ---------------------------------------------------------------------------
# Repo Watch (mytrader/repo_watch.py) -- accumulates every Repo-type (liquidity-
# adding) operation this tool has ever polled from the NY Fed's public API,
# not just alert-worthy ones. INSERT OR IGNORE by operation_id keyed dedupe
# (the API's "last N" window overlaps every 6-hourly poll) doubles as the
# source for the trailing rolling-total shown in both the report and the
# WhatsApp alert. No backfill of pre-build history, same convention as every
# other scanner in this codebase.


def has_seen_repo_operation(conn: sqlite3.Connection, operation_id: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM repo_watch_operations WHERE operation_id = ?", (operation_id,)
    ).fetchone() is not None


def insert_repo_watch_operation(
    conn: sqlite3.Connection, *, operation_id: str, operation_date: str, term: str | None, amount_accepted: float,
) -> None:
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO repo_watch_operations "
            "(operation_id, operation_date, term, amount_accepted, first_seen_at) VALUES (?, ?, ?, ?, ?)",
            (operation_id, operation_date, term, amount_accepted, _now()),
        )


def get_recent_repo_watch_operations(conn: sqlite3.Connection, limit: int = 15) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM repo_watch_operations ORDER BY operation_date DESC, operation_id DESC LIMIT ?", (limit,)
    ).fetchall()


def get_repo_watch_rolling_total(conn: sqlite3.Connection, window_days: int) -> float:
    """Sums amount_accepted over the N most recent TRADING days actually
    present in the table -- not N calendar days back from today. Repo
    operations only happen on business days, so a calendar-day cutoff reads
    $0 every Monday/Tuesday right after a weekend even when Friday had a
    huge injection; using the data's own most-recent distinct dates avoids
    that."""
    row = conn.execute(
        """SELECT COALESCE(SUM(amount_accepted), 0) AS total FROM repo_watch_operations
           WHERE operation_date >= (
               SELECT MIN(operation_date) FROM (
                   SELECT DISTINCT operation_date FROM repo_watch_operations
                   ORDER BY operation_date DESC LIMIT ?
               )
           )""",
        (window_days,),
    ).fetchone()
    return float(row["total"])


# ---------------------------------------------------------------------------
# Balance Sheet Watch (mytrader/balance_sheet_watch.py) -- accumulates every
# operation (Treasury + Agency MBS, any operationType) this tool has ever
# polled from the NY Fed's two public SOMA APIs, not just alert-worthy
# Outright-purchase ones -- Dollar Roll / Coupon Swap operations are logged
# here too, for completeness, but operation_direction is nullable because
# those operation types carry no top-level direction at all (per the handoff).
# INSERT OR IGNORE by operation_id keyed dedupe (the API's "last N" window
# overlaps every 6-hourly poll) doubles as the source for the trailing
# rolling purchase/sale totals shown in both the report and the WhatsApp
# alert -- always filtered to operation_type LIKE 'Outright%' so a NULL
# operation_direction (Dollar Roll / Coupon Swap) never matches either the
# purchases or sales bucket. That's correct, not a bug: those operation types
# simply never count toward either total.


def has_seen_balance_sheet_operation(conn: sqlite3.Connection, operation_id: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM balance_sheet_watch_operations WHERE operation_id = ?", (operation_id,)
    ).fetchone() is not None


def insert_balance_sheet_watch_operation(
    conn: sqlite3.Connection,
    *,
    operation_id: str,
    security_type: str,
    operation_type: str,
    operation_direction: str | None,
    operation_date: str,
    settlement_date: str | None,
    amount_accepted: float,
) -> None:
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO balance_sheet_watch_operations "
            "(operation_id, security_type, operation_type, operation_direction, operation_date, "
            "settlement_date, amount_accepted, first_seen_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                operation_id, security_type, operation_type, operation_direction, operation_date,
                settlement_date, amount_accepted, _now(),
            ),
        )


def get_recent_balance_sheet_watch_operations(conn: sqlite3.Connection, limit: int = 15) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM balance_sheet_watch_operations ORDER BY operation_date DESC, operation_id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def get_balance_sheet_watch_rolling_totals(conn: sqlite3.Connection, window_days: int) -> dict[str, float]:
    """Sums outright purchase/sale amounts over the N most recent TRADING days
    actually present in the table -- not N calendar days back from today, same
    weekend-gap reasoning as get_repo_watch_rolling_total. Dollar Roll / Coupon
    Swap rows (operation_direction IS NULL) never match either bucket."""
    purchases_row = conn.execute(
        """SELECT COALESCE(SUM(amount_accepted), 0) AS total FROM balance_sheet_watch_operations
           WHERE operation_type LIKE 'Outright%' AND operation_direction = 'P'
           AND operation_date >= (
               SELECT MIN(operation_date) FROM (
                   SELECT DISTINCT operation_date FROM balance_sheet_watch_operations
                   ORDER BY operation_date DESC LIMIT ?
               )
           )""",
        (window_days,),
    ).fetchone()
    sales_row = conn.execute(
        """SELECT COALESCE(SUM(amount_accepted), 0) AS total FROM balance_sheet_watch_operations
           WHERE operation_type LIKE 'Outright%' AND operation_direction = 'S'
           AND operation_date >= (
               SELECT MIN(operation_date) FROM (
                   SELECT DISTINCT operation_date FROM balance_sheet_watch_operations
                   ORDER BY operation_date DESC LIMIT ?
               )
           )""",
        (window_days,),
    ).fetchone()
    return {"purchases": float(purchases_row["total"]), "sales": float(sales_row["total"])}


# ---------------------------------------------------------------------------
# Liquidity Watch (mytrader/liquidity_watch.py) -- tracks two independent
# sources (TGA closing balance, weekly reserve balance) with a composite
# (source, as_of_date) key instead of a single operation_id, since neither
# source exposes a per-event ID. Each source only ever has one "latest"
# observation per poll, so dedupe + delta-vs-prior both key off this pair
# rather than a rolling-window SUM() like Repo Watch/Balance Sheet Watch.


def has_seen_liquidity_observation(conn: sqlite3.Connection, source: str, as_of_date: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM liquidity_watch_observations WHERE source = ? AND as_of_date = ?",
        (source, as_of_date),
    ).fetchone() is not None


def get_latest_liquidity_observation(conn: sqlite3.Connection, source: str) -> sqlite3.Row | None:
    """The single most-recent-prior observation to diff a new one against --
    must be read BEFORE inserting the new observation for the same source in
    the same run, or the "prior" row will be the one just inserted and every
    delta will read as 0.0."""
    return conn.execute(
        "SELECT * FROM liquidity_watch_observations WHERE source = ? ORDER BY as_of_date DESC LIMIT 1",
        (source,),
    ).fetchone()


def insert_liquidity_watch_observation(
    conn: sqlite3.Connection,
    *,
    source: str,
    as_of_date: str,
    value_usd: float,
    delta_vs_prior_usd: float | None,
) -> None:
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO liquidity_watch_observations "
            "(source, as_of_date, value_usd, delta_vs_prior_usd, fetched_at) VALUES (?, ?, ?, ?, ?)",
            (source, as_of_date, value_usd, delta_vs_prior_usd, _now()),
        )


def get_recent_liquidity_watch_observations(
    conn: sqlite3.Connection, source: str, limit: int = 15
) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM liquidity_watch_observations WHERE source = ? ORDER BY as_of_date DESC LIMIT ?",
        (source, limit),
    ).fetchall()
