import pandas as pd

# Unidades nativas en FRED (¡no coinciden!):
#   WALCL (balance total Fed)       -> millones de USD
#   WTREGEN (TGA)                   -> millones de USD
#   RRPONTSYD (Overnight Rev. Repo) -> miles de millones (billions) de USD
# Restarlas en crudo (como se hacía antes) contaba el RRP 1000x de menos.
# Normalizamos TODO a miles de millones (billions) para una escala homogénea y legible.

_MILLIONS_TO_BILLIONS = 1 / 1000


def compute_net_liquidity(
    walcl: pd.DataFrame,
    tga: pd.DataFrame,
    rrp: pd.DataFrame,
) -> pd.DataFrame:
    """Net Liquidity = WALCL - TGA - RRP, en miles de millones (billions) USD.

    Convierte WALCL y TGA de millones a billions; RRP ya viene en billions.
    """
    walcl_w = (walcl["value"] * _MILLIONS_TO_BILLIONS).resample("W-WED").last()
    tga_w = (tga["value"] * _MILLIONS_TO_BILLIONS).resample("W-WED").last()
    rrp_w = rrp["value"].resample("W-WED").last().ffill()  # ya en billions

    combined = pd.DataFrame({"walcl": walcl_w, "tga": tga_w, "rrp": rrp_w}).dropna()

    combined["net_liquidity"] = combined["walcl"] - combined["tga"] - combined["rrp"]
    combined["pct_change_1w"] = combined["net_liquidity"].pct_change(1) * 100
    combined["pct_change_4w"] = combined["net_liquidity"].pct_change(4) * 100

    return combined[["net_liquidity", "pct_change_1w", "pct_change_4w"]]
