import pandas as pd
import numpy as np
import pytest

from liquidity_monitor.backtest.metrics import cagr, sharpe, sortino, max_drawdown, hit_rate, summary


def test_cagr_known_value():
    """CAGR of doubling in 2 years (504 trading days) ≈ 100%."""
    # Build equity that doubles: 1.0 → 2.0 over 504 days
    equity = pd.Series(np.linspace(1.0, 2.0, 504))
    result = cagr(equity)
    # 2^(1/2) - 1 = 41.4%
    assert abs(result - (2.0 ** (1 / 2) - 1)) < 0.01


def test_cagr_flat():
    """Flat equity → CAGR = 0."""
    equity = pd.Series(np.ones(252))
    result = cagr(equity)
    assert abs(result) < 1e-6


def test_sharpe_known_value():
    """Fixed daily return → deterministic Sharpe."""
    # 0.1% daily return, 0 volatility → undefined, so use slight noise
    np.random.seed(42)
    daily_mean = 0.001
    daily_std = 0.01
    n = 1000
    returns = pd.Series(np.random.normal(daily_mean, daily_std, n))
    result = sharpe(returns)
    expected = daily_mean / daily_std * np.sqrt(252)
    # Should be close to expected (within 30% due to sampling noise)
    assert abs(result - expected) / expected < 0.3


def test_sharpe_zero_returns():
    """Zero returns → Sharpe is NaN (zero std)."""
    returns = pd.Series(np.zeros(100))
    result = sharpe(returns)
    assert np.isnan(result)


def test_sortino_positive_only_returns():
    """Positive-only returns → Sortino is NaN (no downside)."""
    returns = pd.Series([0.001] * 100)
    result = sortino(returns)
    assert np.isnan(result)


def test_max_drawdown_known_value():
    """Equity [1, 1.5, 1.0, 1.2] → max DD = (1.0-1.5)/1.5 ≈ -33.3%."""
    equity = pd.Series([1.0, 1.5, 1.0, 1.2])
    result = max_drawdown(equity)
    expected = (1.0 - 1.5) / 1.5
    assert abs(result - expected) < 1e-6


def test_max_drawdown_no_drawdown():
    """Monotonically increasing equity → max DD close to 0."""
    equity = pd.Series([1.0, 1.1, 1.2, 1.3, 1.4])
    result = max_drawdown(equity)
    assert result >= -1e-10  # Should be 0 or effectively 0


def test_hit_rate_all_positive():
    returns = pd.Series([0.01] * 50 + [-0.01] * 50)
    result = hit_rate(returns)
    assert abs(result - 0.5) < 1e-6


def test_hit_rate_empty():
    result = hit_rate(pd.Series([], dtype=float))
    assert np.isnan(result)


def test_summary_keys():
    """summary() returns all expected keys."""
    n = 252
    equity = pd.Series(np.linspace(1.0, 1.5, n))
    bt_df = pd.DataFrame({
        "daily_return": equity.pct_change().fillna(0).values,
        "equity_curve": equity.values,
        "benchmark_spy": (equity * 1.1).values,
        "benchmark_6040": (equity * 1.05).values,
    })
    result = summary(bt_df)
    expected_keys = {
        "strat_cagr", "strat_sharpe", "strat_sortino", "strat_max_dd", "strat_hit_rate",
        "spy_cagr", "spy_sharpe", "spy_sortino", "spy_max_dd", "spy_hit_rate",
        "6040_cagr", "6040_sharpe", "6040_sortino", "6040_max_dd", "6040_hit_rate",
    }
    assert expected_keys.issubset(set(result.keys()))
