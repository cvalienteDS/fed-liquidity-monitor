import pandas as pd
import numpy as np
import pytest

from liquidity_monitor.backtest.engine import run_backtest


def make_prices(values: list[float], start: str = "2020-01-02", freq: str = "B") -> pd.DataFrame:
    index = pd.date_range(start, periods=len(values), freq=freq)
    index.name = "date"
    return pd.DataFrame({"close": values}, index=index)


def make_weekly_signals(values: list[str], start: str = "2020-01-01", freq: str = "W-WED") -> pd.Series:
    index = pd.date_range(start, periods=len(values), freq=freq)
    return pd.Series(values, index=index, name="signal")


def test_always_spy_signal_matches_spy_benchmark():
    """When signal is always SPY, equity curve == SPY benchmark (ignoring costs)."""
    n = 52
    spy_prices = [100.0 * (1.001 ** i) for i in range(n)]
    bil_prices = [100.0 * (1.0002 ** i) for i in range(n)]

    prices_spy = make_prices(spy_prices)
    prices_bil = make_prices(bil_prices)

    # Always SPY, no lag needed, weekly signal covering whole period
    signals = make_weekly_signals(["SPY"] * 10, start="2019-12-01")

    bt = run_backtest(signals, prices_spy, prices_bil, cost_bps=0.0)

    # All positions should be SPY
    assert (bt["position"] == "SPY").all()

    # Equity curve should match benchmark_spy (within floating point tolerance)
    np.testing.assert_allclose(
        bt["equity_curve"].values,
        bt["benchmark_spy"].values,
        rtol=1e-6,
    )


def test_always_bil_signal():
    """When signal is always BIL, equity curve should match BIL returns."""
    n = 30
    spy_prices = [100.0 * (1.001 ** i) for i in range(n)]
    bil_prices = [50.0 * (1.0001 ** i) for i in range(n)]

    prices_spy = make_prices(spy_prices)
    prices_bil = make_prices(bil_prices)

    signals = make_weekly_signals(["BIL"] * 10, start="2019-12-01")

    bt = run_backtest(signals, prices_spy, prices_bil, cost_bps=0.0)

    assert (bt["position"] == "BIL").all()

    # Equity = (1 + bil_ret).cumprod
    bil_ret = pd.Series(bil_prices, dtype=float).pct_change().fillna(0)
    expected_eq = (1 + bil_ret).cumprod().values

    np.testing.assert_allclose(
        bt["equity_curve"].values,
        expected_eq,
        rtol=1e-5,
    )


def test_cost_applied_on_rotation():
    """Cost reduces return on rotation days."""
    n = 10
    prices_spy = make_prices([100.0 + i for i in range(n)])
    prices_bil = make_prices([50.0 + 0.01 * i for i in range(n)])

    # Signal alternates SPY/BIL each week → many rotations
    signals = make_weekly_signals(
        ["SPY", "BIL", "SPY", "BIL", "SPY", "BIL"],
        start="2019-12-01",
    )

    bt_no_cost = run_backtest(signals, prices_spy, prices_bil, cost_bps=0.0)
    bt_with_cost = run_backtest(signals, prices_spy, prices_bil, cost_bps=10.0)

    # With cost, final equity should be lower
    assert bt_with_cost["equity_curve"].iloc[-1] <= bt_no_cost["equity_curve"].iloc[-1]


def test_output_columns():
    """Result DataFrame has all required columns."""
    prices_spy = make_prices([100.0 + i for i in range(20)])
    prices_bil = make_prices([50.0 + 0.01 * i for i in range(20)])
    signals = make_weekly_signals(["SPY"] * 5, start="2019-12-01")

    bt = run_backtest(signals, prices_spy, prices_bil)

    required = {"position", "daily_return", "equity_curve", "benchmark_spy", "benchmark_6040"}
    assert required.issubset(set(bt.columns))
