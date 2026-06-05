import numpy as np
import pandas as pd


def cagr(equity: pd.Series) -> float:
    """Compound Annual Growth Rate from equity curve (starting at 1.0)."""
    equity = equity.dropna()
    n_years = len(equity) / 252
    if n_years <= 0:
        return float("nan")
    return float((equity.iloc[-1] / equity.iloc[0]) ** (1 / n_years) - 1)


def sharpe(returns: pd.Series, rf: float = 0.0) -> float:
    """Annualised Sharpe ratio (daily returns, 252 trading days)."""
    returns = returns.dropna()
    excess = returns - rf / 252
    std = excess.std()
    if std == 0:
        return float("nan")
    return float(excess.mean() / std * np.sqrt(252))


def sortino(returns: pd.Series, rf: float = 0.0) -> float:
    """Annualised Sortino ratio (downside deviation only)."""
    returns = returns.dropna()
    excess = returns - rf / 252
    downside = excess[excess < 0]
    down_std = downside.std()
    if down_std == 0 or np.isnan(down_std):
        return float("nan")
    return float(excess.mean() / down_std * np.sqrt(252))


def max_drawdown(equity: pd.Series) -> float:
    """Maximum drawdown (negative fraction, e.g. -0.35 = -35%)."""
    equity = equity.dropna()
    rolling_max = equity.cummax()
    dd = (equity - rolling_max) / rolling_max
    return float(dd.min())


def hit_rate(returns: pd.Series) -> float:
    """Fraction of positive return days."""
    returns = returns.dropna()
    if len(returns) == 0:
        return float("nan")
    return float((returns > 0).sum() / len(returns))


def summary(bt_df: pd.DataFrame) -> dict:
    """Return all metrics for strategy and benchmarks.

    Parameters
    ----------
    bt_df : output of run_backtest().

    Returns
    -------
    dict with keys prefixed by 'strat_', 'spy_', '6040_'.
    """
    strat_eq = bt_df["equity_curve"]
    spy_eq = bt_df["benchmark_spy"]
    eq_6040 = bt_df["benchmark_6040"]

    strat_ret = bt_df["daily_return"]
    spy_ret = strat_eq.pct_change().fillna(0)
    ret_6040 = eq_6040.pct_change().fillna(0)

    return {
        "strat_cagr": cagr(strat_eq),
        "strat_sharpe": sharpe(strat_ret),
        "strat_sortino": sortino(strat_ret),
        "strat_max_dd": max_drawdown(strat_eq),
        "strat_hit_rate": hit_rate(strat_ret),
        "spy_cagr": cagr(spy_eq),
        "spy_sharpe": sharpe(spy_eq.pct_change().fillna(0)),
        "spy_sortino": sortino(spy_eq.pct_change().fillna(0)),
        "spy_max_dd": max_drawdown(spy_eq),
        "spy_hit_rate": hit_rate(spy_ret),
        "6040_cagr": cagr(eq_6040),
        "6040_sharpe": sharpe(ret_6040),
        "6040_sortino": sortino(ret_6040),
        "6040_max_dd": max_drawdown(eq_6040),
        "6040_hit_rate": hit_rate(ret_6040),
    }
