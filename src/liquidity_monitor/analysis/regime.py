import pandas as pd


def detect_rrp_exhausted(
    rrp_df: pd.DataFrame,
    threshold_billions: float = 100,
) -> pd.Series:
    """Detect RRP-exhausted regime (weekly boolean series).

    Parameters
    ----------
    rrp_df : DataFrame with column 'value' (in billions USD), indexed by date.
    threshold_billions : threshold below which RRP is considered exhausted.

    Returns
    -------
    pd.Series[bool] resampled to weekly (W-WED), True when RRP < threshold.
    """
    weekly = rrp_df["value"].resample("W-WED").last().ffill()
    exhausted = weekly < threshold_billions
    exhausted.name = "rrp_exhausted"
    return exhausted
