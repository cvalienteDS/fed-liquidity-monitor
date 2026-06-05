import pandas as pd
import numpy as np
import pytest

from liquidity_monitor.analysis.net_liquidity import compute_net_liquidity


def make_series(values: list[float], freq: str = "W-WED") -> pd.DataFrame:
    index = pd.date_range("2020-01-01", periods=len(values), freq=freq)
    return pd.DataFrame({"value": values}, index=index)


def test_net_liquidity_formula():
    walcl = make_series([8000, 8100, 8200, 8300, 8400, 8500])
    tga = make_series([500, 520, 540, 560, 580, 600])
    rrp = make_series([200, 210, 220, 230, 240, 250])

    result = compute_net_liquidity(walcl, tga, rrp)

    expected = (walcl["value"] - tga["value"] - rrp["value"]).rename("net_liquidity")
    expected.index.freq = None

    pd.testing.assert_series_equal(
        result["net_liquidity"],
        expected,
        check_names=True,
        check_freq=False,
    )


def test_pct_change_1w():
    walcl = make_series([8000, 8100, 8200, 8300, 8400, 8500])
    tga = make_series([500, 500, 500, 500, 500, 500])
    rrp = make_series([200, 200, 200, 200, 200, 200])

    result = compute_net_liquidity(walcl, tga, rrp)

    net = result["net_liquidity"]
    expected_1w = (net.pct_change(1) * 100).rename("pct_change_1w")
    pd.testing.assert_series_equal(result["pct_change_1w"], expected_1w)


def test_pct_change_4w():
    walcl = make_series([8000, 8100, 8200, 8300, 8400, 8500])
    tga = make_series([500, 500, 500, 500, 500, 500])
    rrp = make_series([200, 200, 200, 200, 200, 200])

    result = compute_net_liquidity(walcl, tga, rrp)

    net = result["net_liquidity"]
    expected_4w = (net.pct_change(4) * 100).rename("pct_change_4w")
    pd.testing.assert_series_equal(result["pct_change_4w"], expected_4w)


def test_rrp_daily_gets_resampled():
    walcl_idx = pd.date_range("2020-01-01", periods=6, freq="W-WED")
    walcl = pd.DataFrame({"value": [8000.0] * 6}, index=walcl_idx)
    tga = pd.DataFrame({"value": [500.0] * 6}, index=walcl_idx)

    daily_idx = pd.date_range("2020-01-01", periods=42, freq="D")
    rrp = pd.DataFrame({"value": [200.0] * 42}, index=daily_idx)

    result = compute_net_liquidity(walcl, tga, rrp)

    assert not result.empty
    assert (result["net_liquidity"] == 7300.0).all()
