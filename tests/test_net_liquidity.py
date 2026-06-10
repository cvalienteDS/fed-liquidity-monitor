import pandas as pd
import numpy as np
import pytest

from liquidity_monitor.analysis.net_liquidity import compute_net_liquidity


def make_series(values: list[float], freq: str = "W-WED") -> pd.DataFrame:
    index = pd.date_range("2020-01-01", periods=len(values), freq=freq)
    return pd.DataFrame({"value": values}, index=index)


# Contrato de unidades FRED: WALCL y TGA en MILLONES; RRP en MILES DE MILLONES (billions).
# La salida net_liquidity está en billions.


def test_net_liquidity_formula_normaliza_unidades():
    walcl = make_series([8_000_000, 8_100_000, 8_200_000, 8_300_000, 8_400_000, 8_500_000])  # millones
    tga = make_series([500_000, 520_000, 540_000, 560_000, 580_000, 600_000])  # millones
    rrp = make_series([200, 210, 220, 230, 240, 250])  # billions

    result = compute_net_liquidity(walcl, tga, rrp)

    # Esperado en billions: WALCL/1000 - TGA/1000 - RRP
    expected = (walcl["value"] / 1000 - tga["value"] / 1000 - rrp["value"]).rename("net_liquidity")
    expected.index.freq = None

    pd.testing.assert_series_equal(
        result["net_liquidity"],
        expected,
        check_names=True,
        check_freq=False,
    )
    # Primer valor: 8000 - 500 - 200 = 7300 billions
    assert result["net_liquidity"].iloc[0] == pytest.approx(7300.0)


def test_rrp_pesa_lo_que_debe():
    """Antes el bug hacía que RRP contara 1000x de menos. Aquí se comprueba el peso real."""
    walcl = make_series([8_000_000] * 6)  # 8000 billions
    tga = make_series([500_000] * 6)  # 500 billions
    rrp_bajo = make_series([0] * 6)  # billions
    rrp_alto = make_series([2300] * 6)  # billions (nivel 2021-22)

    nl_bajo = compute_net_liquidity(walcl, tga, rrp_bajo)["net_liquidity"].iloc[0]
    nl_alto = compute_net_liquidity(walcl, tga, rrp_alto)["net_liquidity"].iloc[0]

    assert nl_bajo == pytest.approx(7500.0)  # 8000 - 500 - 0
    assert nl_alto == pytest.approx(5200.0)  # 8000 - 500 - 2300
    assert nl_bajo - nl_alto == pytest.approx(2300.0)  # el RRP resta su valor completo


def test_pct_change_1w():
    walcl = make_series([8_000_000, 8_100_000, 8_200_000, 8_300_000, 8_400_000, 8_500_000])
    tga = make_series([500_000] * 6)
    rrp = make_series([200] * 6)

    result = compute_net_liquidity(walcl, tga, rrp)

    net = result["net_liquidity"]
    expected_1w = (net.pct_change(1) * 100).rename("pct_change_1w")
    pd.testing.assert_series_equal(result["pct_change_1w"], expected_1w)


def test_pct_change_4w():
    walcl = make_series([8_000_000, 8_100_000, 8_200_000, 8_300_000, 8_400_000, 8_500_000])
    tga = make_series([500_000] * 6)
    rrp = make_series([200] * 6)

    result = compute_net_liquidity(walcl, tga, rrp)

    net = result["net_liquidity"]
    expected_4w = (net.pct_change(4) * 100).rename("pct_change_4w")
    pd.testing.assert_series_equal(result["pct_change_4w"], expected_4w)


def test_rrp_daily_gets_resampled():
    walcl_idx = pd.date_range("2020-01-01", periods=6, freq="W-WED")
    walcl = pd.DataFrame({"value": [8_000_000.0] * 6}, index=walcl_idx)  # millones -> 8000 billions
    tga = pd.DataFrame({"value": [500_000.0] * 6}, index=walcl_idx)  # millones -> 500 billions

    daily_idx = pd.date_range("2020-01-01", periods=42, freq="D")
    rrp = pd.DataFrame({"value": [200.0] * 42}, index=daily_idx)  # billions

    result = compute_net_liquidity(walcl, tga, rrp)

    assert not result.empty
    assert (result["net_liquidity"] == 7300.0).all()  # 8000 - 500 - 200
