from __future__ import annotations

from mytrader import config
from mytrader.render_liquidity_timers import render_liquidity_timers


def test_render_liquidity_timers_writes_both_files_with_configured_interval(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "LIQUIDITY_TOOLS_POLL_INTERVAL_HOURS", 8)
    systemd_dir = tmp_path / "scripts" / "systemd"
    systemd_dir.mkdir(parents=True)
    monkeypatch.setattr(config, "MY_TRADER_DIR", tmp_path / "investments" / "my-trader")

    written = render_liquidity_timers()

    assert len(written) == 3
    repo_timer = systemd_dir / "second-brain-mytrader-repowatch.timer"
    bsw_timer = systemd_dir / "second-brain-mytrader-balancesheetwatch.timer"
    lw_timer = systemd_dir / "second-brain-mytrader-liquiditywatch.timer"
    assert repo_timer.exists()
    assert bsw_timer.exists()
    assert lw_timer.exists()

    repo_content = repo_timer.read_text(encoding="utf-8")
    assert "OnCalendar=*-*-* 0/8:00:00 UTC" in repo_content
    assert "Requires=second-brain-mytrader-repowatch.service" in repo_content
    assert "Persistent=true" in repo_content
    assert "WantedBy=timers.target" in repo_content

    bsw_content = bsw_timer.read_text(encoding="utf-8")
    assert "OnCalendar=*-*-* 0/8:00:00 UTC" in bsw_content
    assert "Requires=second-brain-mytrader-balancesheetwatch.service" in bsw_content

    lw_content = lw_timer.read_text(encoding="utf-8")
    assert "OnCalendar=*-*-* 0/8:00:00 UTC" in lw_content
    assert "Requires=second-brain-mytrader-liquiditywatch.service" in lw_content
