from __future__ import annotations

from mytrader import balance_sheet_watch as bsw
from mytrader import config, db


class _FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload


def _treasury_payload(*auctions):
    return {"treasury": {"auctions": list(auctions)}}


def _ambs_payload(*auctions):
    return {"ambs": {"auctions": list(auctions)}}


def _mock_both(monkeypatch, treasury_ops=None, ambs_ops=None, treasury_fails=False, ambs_fails=False):
    def _get(url, timeout=30):
        if url == config.BALANCE_SHEET_WATCH_TSY_API_URL:
            if treasury_fails:
                return _FakeResponse({}, status_code=500)
            return _FakeResponse(_treasury_payload(*(treasury_ops or [])))
        if url == config.BALANCE_SHEET_WATCH_AMBS_API_URL:
            if ambs_fails:
                return _FakeResponse({}, status_code=500)
            return _FakeResponse(_ambs_payload(*(ambs_ops or [])))
        raise AssertionError(f"unexpected URL {url}")

    monkeypatch.setattr("requests.get", _get)


def _tsy_purchase(operation_id="OR 1", amount="7000000000", date="2026-12-17"):
    return {
        "operationId": operation_id,
        "operationType": "Outright Bill Purchase",
        "operationDate": date,
        "settlementDate": "2026-12-18",
        "operationDirection": "P",
        "totalParAmtAccepted": amount,
    }


def _tsy_sale(operation_id="OR 2", amount="3000000000", date="2026-12-17"):
    return {
        "operationId": operation_id,
        "operationType": "Outright Bill Sale",
        "operationDate": date,
        "settlementDate": "2026-12-18",
        "operationDirection": "S",
        "totalParAmtAccepted": amount,
    }


def _ambs_specified_pool_sale(operation_id="OR 3", amount="69753180.5", date="2026-12-02"):
    return {
        "operationId": operation_id,
        "operationType": "Outright Specified Pool Sale",
        "operationDate": date,
        "settlementDate": "2026-12-10",
        "operationDirection": "S",
        "totalAcceptedCurrFace": amount,
    }


def _ambs_tba_purchase(operation_id="OR 4", amount="7500000000", date="2026-12-02"):
    return {
        "operationId": operation_id,
        "operationType": "Outright TBA Purchase",
        "operationDate": date,
        "settlementDate": "2026-12-10",
        "operationDirection": "P",
        "totalAmtAcceptedPar": amount,
    }


def _dollar_roll(operation_id="OR 5", date="2026-12-02"):
    return {
        "operationId": operation_id,
        "operationType": "Dollar Roll",
        "operationDate": date,
        "settlementDate": "2026-12-10",
        "details": [{"amount": "1000000000", "direction": "P"}],
    }


def _coupon_swap(operation_id="OR 6", date="2026-12-02"):
    return {
        "operationId": operation_id,
        "operationType": "Coupon Swap",
        "operationDate": date,
        "settlementDate": "2026-12-10",
        "details": [{"amount": "1000000000", "direction": "S"}],
    }


def test_treasury_outright_purchase_above_threshold_fires_single_op_alert(db_conn, monkeypatch):
    _mock_both(monkeypatch, treasury_ops=[_tsy_purchase(amount="7000000000")])
    result = bsw.run_balance_sheet_watch(db_conn)
    assert result["ok"] is True
    assert len(result["new_alerts"]) == 1
    assert result["new_alerts"][0]["amount"] == 7_000_000_000.0


def test_treasury_sale_logged_and_counted_in_rolling_sales_never_alerts(db_conn, monkeypatch):
    _mock_both(monkeypatch, treasury_ops=[_tsy_sale(amount="3000000000")])
    result = bsw.run_balance_sheet_watch(db_conn)
    assert result["new_alerts"] == []
    assert result["rolling"]["sales"] == 3_000_000_000.0
    assert result["rolling"]["purchases"] == 0.0


def test_ambs_specified_pool_sale_uses_curr_face_field(db_conn, monkeypatch):
    _mock_both(monkeypatch, ambs_ops=[_ambs_specified_pool_sale(amount="69753180.5")])
    result = bsw.run_balance_sheet_watch(db_conn)
    rows = db.get_recent_balance_sheet_watch_operations(db_conn)
    assert len(rows) == 1
    assert rows[0]["amount_accepted"] == 69753180.5
    assert result["rolling"]["sales"] == 69753180.5


def test_ambs_tba_purchase_uses_amt_accepted_par_field_and_can_alert(db_conn, monkeypatch):
    _mock_both(monkeypatch, ambs_ops=[_ambs_tba_purchase(amount="7500000000")])
    result = bsw.run_balance_sheet_watch(db_conn)
    assert len(result["new_alerts"]) == 1
    assert result["new_alerts"][0]["amount"] == 7_500_000_000.0


def test_dollar_roll_and_coupon_swap_logged_but_excluded_from_totals_and_alerts(db_conn, monkeypatch):
    _mock_both(monkeypatch, ambs_ops=[_dollar_roll(), _coupon_swap()])
    result = bsw.run_balance_sheet_watch(db_conn)
    rows = db.get_recent_balance_sheet_watch_operations(db_conn)
    assert len(rows) == 2
    assert result["new_alerts"] == []
    assert result["rolling"]["purchases"] == 0.0
    assert result["rolling"]["sales"] == 0.0
    assert result["rolling_alert"] is False


def test_rolling_total_only_alert_fires_without_any_single_new_alert(db_conn, monkeypatch):
    sub_threshold_ops = [
        _tsy_purchase(operation_id=f"OR {i}", amount="4000000000", date=f"2026-12-{10 + i}")
        for i in range(6)
    ]
    _mock_both(monkeypatch, treasury_ops=sub_threshold_ops)
    result = bsw.run_balance_sheet_watch(db_conn)
    assert result["new_alerts"] == []
    assert result["rolling"]["purchases"] == 24_000_000_000.0
    assert result["rolling_alert"] is True


def test_dedupe_second_poll_of_same_operation_produces_no_new_alert(db_conn, monkeypatch):
    _mock_both(monkeypatch, treasury_ops=[_tsy_purchase(operation_id="OR 99", amount="9000000000")])
    first = bsw.run_balance_sheet_watch(db_conn)
    assert len(first["new_alerts"]) == 1

    second = bsw.run_balance_sheet_watch(db_conn)
    assert second["new_alerts"] == []
    rows = db.get_recent_balance_sheet_watch_operations(db_conn)
    assert len(rows) == 1


def test_one_leg_fetch_failure_still_succeeds_using_the_other_leg(db_conn, monkeypatch):
    _mock_both(monkeypatch, treasury_ops=[_tsy_purchase(amount="7000000000")], ambs_fails=True)
    result = bsw.run_balance_sheet_watch(db_conn)
    assert result["ok"] is True
    assert result["tsy_ok"] is True
    assert result["ambs_ok"] is False
    assert len(result["new_alerts"]) == 1
    report = bsw.render_balance_sheet_watch_report(db_conn, result)
    assert "MBS leg unavailable this run" in report


def test_both_legs_failing_marks_run_not_ok(db_conn, monkeypatch):
    _mock_both(monkeypatch, treasury_fails=True, ambs_fails=True)
    result = bsw.run_balance_sheet_watch(db_conn)
    assert result["ok"] is False
    assert result["tsy_ok"] is False
    assert result["ambs_ok"] is False


def test_notify_header_selection_for_all_four_states(db_conn, monkeypatch):
    sent_headers = []

    import sys
    from pathlib import Path

    _scripts_dir = Path(__file__).resolve().parent.parent.parent.parent.parent / ".claude" / "scripts"
    sys.path.insert(0, str(_scripts_dir))
    import notifications

    monkeypatch.setattr(notifications, "send_toast_notification", lambda title, header: sent_headers.append(header))
    monkeypatch.setattr(notifications, "send_whatsapp_notification", lambda body: None)

    failed_result = {"ok": False, "tsy_ok": False, "ambs_ok": False, "new_alerts": [], "rolling": {"purchases": 0.0, "sales": 0.0}, "rolling_alert": False}
    bsw.notify(failed_result)
    assert "check failed" in sent_headers[-1]

    alert_result = {
        "ok": True, "tsy_ok": True, "ambs_ok": True,
        "new_alerts": [{"operation_id": "OR 1", "security_type": "tsy", "operation_type": "Outright Bill Purchase", "operation_date": "2026-12-17", "amount": 7_000_000_000.0}],
        "rolling": {"purchases": 7_000_000_000.0, "sales": 0.0}, "rolling_alert": False,
    }
    bsw.notify(alert_result)
    assert "QE detected" in sent_headers[-1]

    clean_result = {"ok": True, "tsy_ok": True, "ambs_ok": True, "new_alerts": [], "rolling": {"purchases": 1_000_000_000.0, "sales": 0.0}, "rolling_alert": False}
    bsw.notify(clean_result)
    assert "no QE-relevant purchases" in sent_headers[-1]

    degraded_result = {"ok": True, "tsy_ok": True, "ambs_ok": False, "new_alerts": [], "rolling": {"purchases": 0.0, "sales": 0.0}, "rolling_alert": False}
    bsw.notify(degraded_result)
    assert "no QE-relevant purchases" in sent_headers[-1]
