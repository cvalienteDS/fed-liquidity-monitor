from pathlib import Path

import pandas as pd
import yfinance as yf

CACHE_DIR = Path(__file__).parents[4] / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def download_prices(
    ticker: str,
    start: str = "2007-05-01",
    force_refresh: bool = False,
) -> pd.DataFrame:
    cache_path = CACHE_DIR / f"{ticker}.parquet"

    if cache_path.exists() and not force_refresh:
        return pd.read_parquet(cache_path)

    raw = yf.download(ticker, start=start, auto_adjust=True, progress=False)
    # Flatten MultiIndex columns (yfinance >= 0.2.x returns MultiIndex)
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    df = raw[["Close"]].rename(columns={"Close": "close"})
    df.index = pd.to_datetime(df.index)
    df.index.name = "date"

    df.to_parquet(cache_path)
    return df
