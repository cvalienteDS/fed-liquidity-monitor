import pandas as pd
import numpy as np
import pytest

from liquidity_monitor.analysis.signals import generate_signals


def make_net_liq(pct_4w_values: list[float], freq: str = "W-WED") -> pd.DataFrame:
    index = pd.date_range("2020-01-01", periods=len(pct_4w_values), freq=freq)
    return pd.DataFrame({"pct_change_4w": pct_4w_values}, index=index)


def test_signal_values_spy_bil():
    """Positive pct_change_4w → SPY, negative → BIL (after lag)."""
    df = make_net_liq([1.0, -1.0, 1.0, -1.0, 1.0, -1.0])
    sig = generate_signals(df, threshold_pct=0.0, lag_weeks=1)
    # After lag=1, signal at index i reflects pct_change_4w at i-1
    # index 0: lag fills BIL (no prior data)
    assert sig.iloc[0] == "BIL"
    # index 1: pct_change_4w[0]=1.0 > 0 → SPY
    assert sig.iloc[1] == "SPY"
    # index 2: pct_change_4w[1]=-1.0 <= 0 → BIL
    assert sig.iloc[2] == "BIL"
    # index 3: pct_change_4w[2]=1.0 > 0 → SPY
    assert sig.iloc[3] == "SPY"


def test_look_ahead_bias_lag1():
    """Signal at week N uses only data available before week N (lag=1)."""
    df = make_net_liq([1.0, -1.0, 2.0, -2.0, 3.0, -3.0, 4.0, -4.0])
    sig = generate_signals(df, lag_weeks=1)
    raw = df["pct_change_4w"]
    # For each date at position i, the signal must correspond to pct_change_4w[i-1]
    for i in range(1, len(sig)):
        expected = "SPY" if raw.iloc[i - 1] > 0 else "BIL"
        assert sig.iloc[i] == expected, f"Position {i}: expected {expected}, got {sig.iloc[i]}"


def test_look_ahead_bias_lag2():
    """Signal at week N uses only data available 2 weeks before (lag=2)."""
    values = [2.0, -1.0, 3.0, -2.0, 1.5, -0.5, 4.0, -3.0, 2.5, -1.5]
    df = make_net_liq(values)
    sig = generate_signals(df, lag_weeks=2)
    raw = df["pct_change_4w"]
    # First 2 entries should be BIL (no data shifted from lag)
    assert sig.iloc[0] == "BIL"
    assert sig.iloc[1] == "BIL"
    for i in range(2, len(sig)):
        expected = "SPY" if raw.iloc[i - 2] > 0 else "BIL"
        assert sig.iloc[i] == expected, f"Position {i}: expected {expected}, got {sig.iloc[i]}"


def test_threshold_pct():
    """Only values strictly above threshold_pct trigger SPY."""
    df = make_net_liq([0.0, 0.5, 1.0, -0.5, 2.0, 0.0])
    sig = generate_signals(df, threshold_pct=1.0, lag_weeks=1)
    raw = df["pct_change_4w"]
    for i in range(1, len(sig)):
        expected = "SPY" if raw.iloc[i - 1] > 1.0 else "BIL"
        assert sig.iloc[i] == expected


def test_signal_index_matches_input():
    """Output index must match input index."""
    df = make_net_liq([1.0, -1.0, 2.0, -2.0, 3.0])
    sig = generate_signals(df)
    pd.testing.assert_index_equal(sig.index, df.index)
