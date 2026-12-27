from __future__ import annotations

import io
import zipfile

from mytrader import config
from mytrader import liquidity_watch as lw

_XML_HEADER = (
    '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
    '<message:MessageGroup xmlns:message="http://www.SDMX.org/resources/SDMXML/schemas/v1_0/message" '
    'xmlns:common="http://www.SDMX.org/resources/SDMXML/schemas/v1_0/common" '
    'xmlns:frb="http://www.federalreserve.gov/structure/compact/common" '
    'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
    '  <frb:DataSet id="H41" xmlns:kf="http://www.federalreserve.gov/structure/compact/H41_H41">\n'
)
_XML_FOOTER = "  </frb:DataSet>\n</message:MessageGroup>\n"


def _series_block(series_name, component, series_type, obs):
    obs_xml = "".join(
        f'      <frb:Obs OBS_STATUS="A" OBS_VALUE="{v}" TIME_PERIOD="{d}" />\n' for d, v in obs
    )
    return (
        f'    <kf:Series SERIES_NAME="{series_name}" COMPONENT="{component}" SERIESTYPE="{series_type}">\n'
        f"{obs_xml}"
        f"    </kf:Series>\n"
    )


def _make_h41_zip(*, target_obs, include_wrong_series=True):
    """Builds a small synthetic FRB_h41_xml.zip containing the target series
    (RESH4R_XAW_N.WW / RBFRB / A) plus, by default, a deliberately-wrong
    sibling series (same COMPONENT, SERIESTYPE="L") to prove the parser picks
    the right one."""
    xml = _XML_HEADER
    if include_wrong_series:
        xml += _series_block("RESH4R_XAW_N.WW", "RBFRB", "L", [("2026-12-10", "9999999")])
    xml += _series_block("RESH4R_XAW_N.WW", "RBFRB", "A", target_obs)
    xml += _XML_FOOTER

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("H41_data.xml", xml)
    return buf.getvalue()


class _FakeResponse:
    def __init__(self, *, json_payload=None, content=None, status_code=200):
        self._json_payload = json_payload
        self.content = content
        self.status_code = status_code

    def json(self):
        return self._json_payload


def _tga_row(record_date="2026-12-17", open_today_bal="902930"):
    return {"record_date": record_date, "open_today_bal": open_today_bal}


def _mock_tga(monkeypatch, rows=None, fails=False):
    def _get(url, params=None, timeout=30):
        assert url == config.TGA_API_URL
        if fails:
            return _FakeResponse(status_code=500)
        return _FakeResponse(json_payload={"data": rows or []})

    monkeypatch.setattr("requests.get", _get)


def _mock_reserves(monkeypatch, *, target_obs, fails=False, include_wrong_series=True):
    def _get(url, timeout=60):
        assert url == config.FED_H41_XML_URL
        if fails:
            return _FakeResponse(status_code=500)
        return _FakeResponse(content=_make_h41_zip(target_obs=target_obs, include_wrong_series=include_wrong_series))

    monkeypatch.setattr("requests.get", _get)


def _mock_both(monkeypatch, *, tga_rows=None, tga_fails=False, reserves_obs, reserves_fails=False):
    def _get(url, params=None, timeout=30):
        if url == config.TGA_API_URL:
            if tga_fails:
                return _FakeResponse(status_code=500)
            return _FakeResponse(json_payload={"data": tga_rows or []})
        if url == config.FED_H41_XML_URL:
            if reserves_fails:
                return _FakeResponse(status_code=500)
            return _FakeResponse(content=_make_h41_zip(target_obs=reserves_obs))
        raise AssertionError(f"unexpected URL {url}")

    monkeypatch.setattr("requests.get", _get)


# --- fetch_reserve_balance -------------------------------------------------


def test_fetch_reserve_balance_picks_type_a_not_type_l(monkeypatch):
    _mock_reserves(monkeypatch, target_obs=[("2026-12-02", "2908800"), ("2026-12-09", "2995713")])
    result = lw.fetch_reserve_balance()
    assert result == {"as_of_date": "2026-12-09", "value_usd": 2_995_713_000_000.0}


def test_fetch_reserve_balance_returns_none_on_failure(monkeypatch):
    _mock_reserves(monkeypatch, target_obs=[("2026-12-09", "2995713")], fails=True)
    assert lw.fetch_reserve_balance() is None


def test_fetch_reserve_balance_returns_none_on_malformed_zip(monkeypatch):
    def _get(url, timeout=60):
        return _FakeResponse(content=b"not a zip file")

    monkeypatch.setattr("requests.get", _get)
    assert lw.fetch_reserve_balance() is None


# --- fetch_tga_closing_balance ---------------------------------------------


def test_fetch_tga_closing_balance_returns_rows(monkeypatch):
    _mock_tga(monkeypatch, rows=[_tga_row()])
    rows = lw.fetch_tga_closing_balance()
    assert rows == [_tga_row()]


def test_fetch_tga_closing_balance_returns_none_on_failure(monkeypatch):
    _mock_tga(monkeypatch, fails=True)
    assert lw.fetch_tga_closing_balance() is None


def test_fetch_tga_closing_balance_returns_empty_list_cleanly(monkeypatch):
    _mock_tga(monkeypatch, rows=[])
    assert lw.fetch_tga_closing_balance() == []


# --- run_liquidity_watch: first observation / deltas -----------------------


def test_first_ever_tga_observation_has_null_delta_and_no_alert(db_conn, monkeypatch):
    _mock_both(monkeypatch, tga_rows=[_tga_row(open_today_bal="900000")], reserves_obs=[("2026-12-16", "2995713")])
    result = lw.run_liquidity_watch(db_conn)
    assert result["new_tga"] is True
    assert result["tga_observation"]["delta_vs_prior_usd"] is None
    assert result["tga_alert"] is False


def test_tga_drawdown_at_or_above_threshold_alerts(db_conn, monkeypatch):
    _mock_both(monkeypatch, tga_rows=[_tga_row(record_date="2026-12-01", open_today_bal="900000")], reserves_obs=[("2026-12-16", "2995713")])
    lw.run_liquidity_watch(db_conn)  # establish baseline

    _mock_both(
        monkeypatch,
        tga_rows=[_tga_row(record_date="2026-12-02", open_today_bal="780000")],  # -$120B
        reserves_obs=[("2026-12-16", "2995713")],
    )
    result = lw.run_liquidity_watch(db_conn)
    assert result["tga_alert"] is True
    assert result["should_notify"] is True


def test_tga_rise_never_alerts_regardless_of_magnitude(db_conn, monkeypatch):
    _mock_both(monkeypatch, tga_rows=[_tga_row(record_date="2026-12-01", open_today_bal="500000")], reserves_obs=[("2026-12-16", "2995713")])
    lw.run_liquidity_watch(db_conn)

    _mock_both(
        monkeypatch,
        tga_rows=[_tga_row(record_date="2026-12-02", open_today_bal="900000")],  # +$400B rise
        reserves_obs=[("2026-12-16", "2995713")],
    )
    result = lw.run_liquidity_watch(db_conn)
    assert result["tga_alert"] is False


def test_reserves_rise_at_or_above_threshold_alerts(db_conn, monkeypatch):
    _mock_both(monkeypatch, tga_rows=[_tga_row()], reserves_obs=[("2026-12-09", "2900000")])
    lw.run_liquidity_watch(db_conn)

    _mock_both(monkeypatch, tga_rows=[_tga_row()], reserves_obs=[("2026-12-16", "2960000")])  # +$60B
    result = lw.run_liquidity_watch(db_conn)
    assert result["reserves_alert"] is True


def test_reserves_fall_at_or_above_threshold_alerts(db_conn, monkeypatch):
    _mock_both(monkeypatch, tga_rows=[_tga_row()], reserves_obs=[("2026-12-09", "2995713")])
    lw.run_liquidity_watch(db_conn)

    _mock_both(monkeypatch, tga_rows=[_tga_row()], reserves_obs=[("2026-12-16", "2935713")])  # -$60B
    result = lw.run_liquidity_watch(db_conn)
    assert result["reserves_alert"] is True


def test_same_source_date_polled_twice_produces_no_new_data_no_realert(db_conn, monkeypatch):
    _mock_both(
        monkeypatch,
        tga_rows=[_tga_row(record_date="2026-12-01", open_today_bal="780000")],
        reserves_obs=[("2026-12-16", "2995713")],
    )
    first = lw.run_liquidity_watch(db_conn)
    assert first["new_tga"] is True
    assert first["new_reserves"] is True

    second = lw.run_liquidity_watch(db_conn)
    assert second["new_tga"] is False
    assert second["new_reserves"] is False
    assert second["should_notify"] is False


def test_nothing_new_from_either_source_should_notify_false(db_conn, monkeypatch):
    _mock_both(monkeypatch, tga_rows=[_tga_row()], reserves_obs=[("2026-12-16", "2995713")])
    lw.run_liquidity_watch(db_conn)  # seed both sources

    result = lw.run_liquidity_watch(db_conn)
    assert result["ok"] is True
    assert result["should_notify"] is False


def test_both_sources_fail_should_notify_true_regardless_of_no_new_data(db_conn, monkeypatch):
    _mock_both(monkeypatch, tga_fails=True, reserves_fails=True, reserves_obs=[])
    result = lw.run_liquidity_watch(db_conn)
    assert result["ok"] is False
    assert result["should_notify"] is True


def test_one_source_fails_other_has_new_alert_worthy_data_notifies(db_conn, monkeypatch):
    _mock_both(
        monkeypatch,
        tga_rows=[_tga_row(record_date="2026-12-01", open_today_bal="900000")],
        reserves_obs=[("2026-12-16", "2995713")],
    )
    lw.run_liquidity_watch(db_conn)  # baseline

    _mock_both(
        monkeypatch,
        tga_rows=[_tga_row(record_date="2026-12-02", open_today_bal="780000")],  # -$120B, alert-worthy
        tga_fails=False,
        reserves_obs=[],
        reserves_fails=True,
    )
    result = lw.run_liquidity_watch(db_conn)
    assert result["tga_ok"] is True
    assert result["reserves_ok"] is False
    assert result["tga_alert"] is True
    assert result["should_notify"] is True
    report = lw.render_liquidity_watch_report(db_conn, result)
    assert "Reserves data unavailable this run" in report



# --- notify header selection -------------------------------------------------


def test_notify_header_selection_for_three_states(monkeypatch):
    sent_headers = []

    import sys
    from pathlib import Path

    _scripts_dir = Path(__file__).resolve().parent.parent.parent.parent.parent / ".claude" / "scripts"
    sys.path.insert(0, str(_scripts_dir))
    import notifications

    monkeypatch.setattr(notifications, "send_toast_notification", lambda title, header: sent_headers.append(header))
    monkeypatch.setattr(notifications, "send_whatsapp_notification", lambda body: None)

    failed_result = {
        "ok": False, "tga_ok": False, "reserves_ok": False,
        "new_tga": False, "new_reserves": False, "tga_alert": False, "reserves_alert": False,
        "tga_observation": None, "reserves_observation": None, "should_notify": True,
    }
    lw.notify(failed_result)
    assert "check failed" in sent_headers[-1]

    alert_result = {
        "ok": True, "tga_ok": True, "reserves_ok": True,
        "new_tga": True, "new_reserves": False, "tga_alert": True, "reserves_alert": False,
        "tga_observation": {"as_of_date": "2026-12-02", "value_usd": 780_000_000_000.0, "delta_vs_prior_usd": -120_000_000_000.0},
        "reserves_observation": None, "should_notify": True,
    }
    lw.notify(alert_result)
    assert "large move detected" in sent_headers[-1]

    quiet_result = {
        "ok": True, "tga_ok": True, "reserves_ok": True,
        "new_tga": True, "new_reserves": False, "tga_alert": False, "reserves_alert": False,
        "tga_observation": {"as_of_date": "2026-12-02", "value_usd": 900_000_000_000.0, "delta_vs_prior_usd": -10_000_000_000.0},
        "reserves_observation": None, "should_notify": True,
    }
    lw.notify(quiet_result)
    assert "new data, no alert" in sent_headers[-1]
