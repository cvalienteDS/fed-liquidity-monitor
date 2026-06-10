"""Estado actual de liquidez Fed en una línea JSON, para que otros procesos
(market_pulse, orquestador) lo consuman sin importar el paquete.

Uso:
    .venv/bin/python scripts/liquidity_status.py            # usa cache
    .venv/bin/python scripts/liquidity_status.py --refresh  # fuerza descarga FRED
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from liquidity_monitor.data.fred_client import download_series
from liquidity_monitor.analysis.net_liquidity import compute_net_liquidity
from liquidity_monitor.analysis.signals import generate_signals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    w = download_series("WALCL", force_refresh=args.refresh)
    t = download_series("WTREGEN", force_refresh=args.refresh)
    r = download_series("RRPONTSYD", force_refresh=args.refresh)

    nl = compute_net_liquidity(w, t, r)
    sig = generate_signals(nl)

    last = nl.iloc[-1]
    out = {
        "date": str(nl.index[-1].date()),
        "net_liquidity_busd": round(float(last["net_liquidity"]), 1),
        "chg_1w_pct": round(float(last["pct_change_1w"]), 2),
        "chg_4w_pct": round(float(last["pct_change_4w"]), 2),
        "signal": str(sig.iloc[-1]),  # SPY = expansión / BIL = contracción
        "tga_busd": round(float(t["value"].iloc[-1]) / 1000, 1),
        "rrp_busd": round(float(r["value"].iloc[-1]), 1),
        "regime": "expansión" if sig.iloc[-1] == "SPY" else "contracción",
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
