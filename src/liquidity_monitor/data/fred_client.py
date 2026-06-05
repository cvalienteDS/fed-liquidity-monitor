from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from fredapi import Fred
import os

load_dotenv()

CACHE_DIR = Path(__file__).parents[4] / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _get_fred() -> Fred:
    api_key = os.getenv("FRED_API_KEY")
    if not api_key or api_key == "your_key_here":
        raise ValueError(
            "FRED_API_KEY not set. Edit .env and add your real key "
            "(get one free at https://fred.stlouisfed.org/docs/api/api_key.html)."
        )
    return Fred(api_key=api_key)


def download_series(
    series_id: str,
    start: str = "2003-01-01",
    force_refresh: bool = False,
) -> pd.DataFrame:
    cache_path = CACHE_DIR / f"{series_id}.parquet"

    if cache_path.exists() and not force_refresh:
        return pd.read_parquet(cache_path)

    fred = _get_fred()
    raw = fred.get_series(series_id, observation_start=start)
    df = raw.to_frame(name="value")
    df.index = pd.to_datetime(df.index)
    df.index.name = "date"

    df.to_parquet(cache_path)
    return df
