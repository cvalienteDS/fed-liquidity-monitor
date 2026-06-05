import pandas as pd


def generate_signals(
    net_liq_df: pd.DataFrame,
    threshold_pct: float = 0.0,
    lag_weeks: int = 1,
) -> pd.Series:
    """Generate weekly SPY/BIL signal from net liquidity pct_change_4w.

    Rule: pct_change_4w > threshold_pct → 'SPY', else → 'BIL'.
    Signal is shifted by lag_weeks to avoid look-ahead bias.
    The signal at week N is only available at week N+lag_weeks.

    Parameters
    ----------
    net_liq_df : DataFrame with column 'pct_change_4w' indexed by date.
    threshold_pct : minimum % change to enter SPY (default 0.0).
    lag_weeks : number of weeks to shift signal forward (default 1).

    Returns
    -------
    pd.Series of 'SPY' or 'BIL', same index as net_liq_df.
    """
    raw = net_liq_df["pct_change_4w"]
    raw_signal = pd.Series(
        data=["SPY" if v > threshold_pct else "BIL" for v in raw],
        index=net_liq_df.index,
        name="signal",
    )
    shifted = raw_signal.shift(lag_weeks)
    shifted = shifted.fillna("BIL")
    return shifted
