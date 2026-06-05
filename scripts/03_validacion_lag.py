"""Fase 2 — Validacion de lag: cross-correlation entre Net Liquidity y SPY.

Ejecutar:
    .venv/bin/python scripts/03_validacion_lag.py

Guarda data/figures/03_xcorr.png.
"""

# %% imports
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from liquidity_monitor.analysis.net_liquidity import compute_net_liquidity
from liquidity_monitor.data.fred_client import download_series
from liquidity_monitor.data.prices_client import download_prices

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

IBERIA_RED = "#A8151C"
IBERIA_YELLOW = "#F9CD03"
IBERIA_ORANGE = "#E97B0D"

# %% carga datos
walcl = download_series("WALCL")
tga = download_series("WTREGEN")
rrp = download_series("RRPONTSYD")
prices_spy = download_prices("SPY")

net_liq = compute_net_liquidity(walcl=walcl, tga=tga, rrp=rrp)

# %% preparar series semanales
spy_weekly = prices_spy["close"].resample("W-WED").last()
spy_ret_4w = spy_weekly.pct_change(4) * 100
net_4w = net_liq["pct_change_4w"]

df = pd.DataFrame({"net_liq_4w": net_4w, "spy_ret_4w": spy_ret_4w}).dropna()
print(f"Observaciones conjuntas: {len(df)}, desde {df.index.min().date()} hasta {df.index.max().date()}")

# %% cross-correlation function para lags -8 a +8
lags = list(range(-8, 9))
xcorr_values = []
for lag in lags:
    shifted = df["net_liq_4w"].shift(lag)
    corr = df["spy_ret_4w"].corr(shifted)
    xcorr_values.append(corr)
    print(f"Lag {lag:+3d} semanas: corr = {corr:.4f}")

best_idx = int(np.argmax(xcorr_values))
best_lag = lags[best_idx]
best_corr = xcorr_values[best_idx]
print(f"\nLag optimo: {best_lag} semanas (corr = {best_corr:.4f})")
print("Interpretacion: lag positivo → Net Liquidity ADELANTA a SPY en ese numero de semanas")

# %% grafico xcorr
fig, ax = plt.subplots(figsize=(12, 5))
bar_colors = [IBERIA_RED if v < 0 else IBERIA_YELLOW for v in xcorr_values]
bars = ax.bar(lags, xcorr_values, color=bar_colors, edgecolor="white", linewidth=0.5)

# Resaltar el lag optimo
bars[best_idx].set_color(IBERIA_ORANGE)
bars[best_idx].set_edgecolor("black")
bars[best_idx].set_linewidth(1.5)

ax.axhline(0, color="black", linewidth=0.8)
ax.axvline(best_lag, color=IBERIA_ORANGE, linewidth=1.5, linestyle="--", alpha=0.7,
           label=f"Lag optimo = {best_lag}w (corr={best_corr:.3f})")
ax.set_xticks(lags)
ax.set_xticklabels([f"{l:+d}" for l in lags])
ax.set_xlabel("Lag (semanas positivas = Net Liq adelanta a SPY)")
ax.set_ylabel("Correlacion de Pearson")
ax.set_title("Cross-Correlation: pct_change_4w Net Liquidity vs SPY returns 4w", fontsize=13)
ax.legend(fontsize=10)
ax.grid(True, alpha=0.3, axis="y")
ax.set_ylim(-0.5, 0.9)

yellow_patch = plt.Rectangle((0, 0), 1, 1, color=IBERIA_YELLOW, label="Correlacion positiva")
red_patch = plt.Rectangle((0, 0), 1, 1, color=IBERIA_RED, label="Correlacion negativa")
orange_patch = plt.Rectangle((0, 0), 1, 1, color=IBERIA_ORANGE, label=f"Lag optimo ({best_lag:+d}w)")
ax.legend(handles=[yellow_patch, red_patch, orange_patch], fontsize=9, loc="upper left")

plt.tight_layout()
out = OUT_DIR / "03_xcorr.png"
plt.savefig(out, dpi=120, bbox_inches="tight")
plt.close()
print(f"\nGuardado: {out}")
