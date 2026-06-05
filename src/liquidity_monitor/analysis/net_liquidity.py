import pandas as pd


def compute_net_liquidity(
    walcl: pd.DataFrame,
    tga: pd.DataFrame,
    rrp: pd.DataFrame,
) -> pd.DataFrame:
    walcl_w = walcl["value"].resample("W-WED").last()
    tga_w = tga["value"].resample("W-WED").last()
    rrp_w = rrp["value"].resample("W-WED").last().ffill()

    combined = pd.DataFrame({"walcl": walcl_w, "tga": tga_w, "rrp": rrp_w}).dropna()

    combined["net_liquidity"] = combined["walcl"] - combined["tga"] - combined["rrp"]
    combined["pct_change_1w"] = combined["net_liquidity"].pct_change(1) * 100
    combined["pct_change_4w"] = combined["net_liquidity"].pct_change(4) * 100

    return combined[["net_liquidity", "pct_change_1w", "pct_change_4w"]]
