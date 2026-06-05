import pandas as pd
import numpy as np


def run_backtest(
    signals: pd.Series,
    prices_spy: pd.DataFrame,
    prices_bil: pd.DataFrame,
    cost_bps: float = 1.0,
) -> pd.DataFrame:
    """Run weekly rebalancing backtest on SPY/BIL signal.

    Rebalancing happens on Thursdays (day after H.4.1 Wednesday publication).
    Signal is aligned to the weekly frequency of the net liquidity series.

    Parameters
    ----------
    signals : weekly pd.Series of 'SPY' or 'BIL' (already lagged).
    prices_spy : DataFrame with 'close' column (daily).
    prices_bil : DataFrame with 'close' column (daily).
    cost_bps : transaction cost in basis points per rotation (default 1.0).

    Returns
    -------
    DataFrame with columns:
        date, position, daily_return, equity_curve, benchmark_spy, benchmark_6040
    """
    cost_factor = cost_bps / 10_000

    spy = prices_spy["close"].copy()
    bil = prices_bil["close"].copy()

    common_start = max(spy.index.min(), bil.index.min())
    spy = spy[spy.index >= common_start]
    bil = bil[bil.index >= common_start]

    all_dates = spy.index.union(bil.index)
    spy = spy.reindex(all_dates).ffill()
    bil = bil.reindex(all_dates).ffill()

    spy_ret = spy.pct_change().fillna(0.0)
    bil_ret = bil.pct_change().fillna(0.0)

    # Shift signal from W-WED to W-THU for trade execution
    sig_thursday = signals.copy()
    sig_thursday.index = sig_thursday.index + pd.Timedelta(days=1)

    # Forward-fill signal to daily grid
    daily_signal = sig_thursday.reindex(all_dates, method="ffill").fillna("BIL")

    # Vectorized return computation
    is_spy = (daily_signal == "SPY").astype(float)
    daily_ret = is_spy * spy_ret + (1 - is_spy) * bil_ret

    # Apply cost on rotation days (position changes)
    position_int = is_spy.astype(int)
    rotated = (position_int.diff().abs() > 0).astype(float)
    rotated.iloc[0] = 0.0
    daily_ret = daily_ret - rotated * cost_factor

    equity_curve = (1 + daily_ret).cumprod()
    benchmark_spy = (1 + spy_ret).cumprod()

    ret_6040 = 0.6 * spy_ret + 0.4 * bil_ret
    benchmark_6040 = (1 + ret_6040).cumprod()

    result = pd.DataFrame(
        {
            "position": daily_signal.values,
            "daily_return": daily_ret.values,
            "equity_curve": equity_curve.values,
            "benchmark_spy": benchmark_spy.values,
            "benchmark_6040": benchmark_6040.values,
        },
        index=all_dates,
    )
    result.index.name = "date"
    return result
