"""Fase 2 — Backtest y validacion de hipotesis.

Ejecutar:
    .venv/bin/python scripts/02_backtest_hipotesis.py

Genera graficos en data/figures/ y evalua los 4 criterios de validacion.
"""

# %% imports
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

from liquidity_monitor.analysis.net_liquidity import compute_net_liquidity
from liquidity_monitor.analysis.signals import generate_signals
from liquidity_monitor.backtest.engine import run_backtest
from liquidity_monitor.backtest.metrics import summary, sharpe, max_drawdown
from liquidity_monitor.data.fred_client import download_series
from liquidity_monitor.data.prices_client import download_prices

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# %% constantes
IBERIA_RED = "#A8151C"
IBERIA_YELLOW = "#F9CD03"
IBERIA_ORANGE = "#E97B0D"
IBERIA_RED2 = "#DA162A"
IBERIA_AMBER = "#F6AF03"
BACKTEST_START = "2010-01-01"

# %% carga datos FRED
walcl = download_series("WALCL")
tga = download_series("WTREGEN")
rrp = download_series("RRPONTSYD")
print("FRED series cargadas desde cache")

# %% carga precios
prices_spy = download_prices("SPY")
prices_bil = download_prices("BIL")
print(f"SPY: {len(prices_spy)} obs | BIL: {len(prices_bil)} obs")

# %% net liquidity
net_liq = compute_net_liquidity(walcl=walcl, tga=tga, rrp=rrp)
print(f"Net Liquidity: {len(net_liq)} semanas, {net_liq.index.min().date()} -> {net_liq.index.max().date()}")

# %% señal lag=1 y lag=2
sig_lag1 = generate_signals(net_liq, threshold_pct=0.0, lag_weeks=1)
sig_lag2 = generate_signals(net_liq, threshold_pct=0.0, lag_weeks=2)

print(f"\nSeñal lag=1: {(sig_lag1=='SPY').sum()} semanas SPY, {(sig_lag1=='BIL').sum()} semanas BIL")
print(f"Señal lag=2: {(sig_lag2=='SPY').sum()} semanas SPY, {(sig_lag2=='BIL').sum()} semanas BIL")

# %% backtest
spy_bt = prices_spy[prices_spy.index >= BACKTEST_START]
bil_bt = prices_bil[prices_bil.index >= BACKTEST_START]
sig_lag1_bt = sig_lag1[sig_lag1.index >= BACKTEST_START]
sig_lag2_bt = sig_lag2[sig_lag2.index >= BACKTEST_START]

bt_lag1 = run_backtest(sig_lag1_bt, spy_bt, bil_bt, cost_bps=1.0)
bt_lag2 = run_backtest(sig_lag2_bt, spy_bt, bil_bt, cost_bps=1.0)

metrics_lag1 = summary(bt_lag1)
metrics_lag2 = summary(bt_lag2)

# %% tabla metricas
print("\n" + "=" * 65)
print(f"{'Metrica':<22} {'Estrategia(lag1)':>16} {'Estrategia(lag2)':>16} {'SPY B&H':>9}")
print("=" * 65)
rows = [
    ("CAGR", "strat_cagr", "spy_cagr"),
    ("Sharpe", "strat_sharpe", "spy_sharpe"),
    ("Sortino", "strat_sortino", "spy_sortino"),
    ("Max Drawdown", "strat_max_dd", "spy_max_dd"),
    ("Hit Rate", "strat_hit_rate", "spy_hit_rate"),
]
for label, strat_key, spy_key in rows:
    v1 = metrics_lag1[strat_key]
    v2 = metrics_lag2[strat_key]
    vs = metrics_lag1[spy_key]
    if "cagr" in strat_key or "max_dd" in strat_key or "hit" in strat_key:
        print(f"{label:<22} {v1:>15.2%} {v2:>15.2%} {vs:>8.2%}")
    else:
        print(f"{label:<22} {v1:>15.4f} {v2:>15.4f} {vs:>8.4f}")

print(f"\n{'60/40 Sharpe':<22} {metrics_lag1['6040_sharpe']:>15.4f}")
print(f"{'60/40 Max DD':<22} {metrics_lag1['6040_max_dd']:>15.2%}")

# %% correlacion rolling net liq vs SPY
spy_weekly = prices_spy["close"].resample("W-WED").last().pct_change()
net_liq_pct = net_liq["pct_change_1w"]
combined_corr = pd.DataFrame({"spy_ret": spy_weekly, "net_liq_pct": net_liq_pct}).dropna()
rolling_corr = combined_corr["spy_ret"].rolling(26).corr(combined_corr["net_liq_pct"])
pct_above_05 = (rolling_corr > 0.5).sum() / rolling_corr.dropna().shape[0]
print(f"\nCorrelacion rolling 26w > 0.5: {pct_above_05:.1%} del historico")

# %% lag optimo (cross-correlation)
lags = range(-8, 9)
xcorrs = []
for lag in lags:
    shifted = combined_corr["net_liq_pct"].shift(lag)
    corr = combined_corr["spy_ret"].corr(shifted)
    xcorrs.append(corr)
best_lag = list(lags)[np.argmax(xcorrs)]
best_corr = max(xcorrs)
print(f"Cross-correlation: lag optimo = {best_lag} semanas, corr = {best_corr:.4f}")

# %% evaluacion 4 criterios
strat_sharpe = metrics_lag1["strat_sharpe"]
spy_sharpe_val = metrics_lag1["spy_sharpe"]
strat_dd = abs(metrics_lag1["strat_max_dd"])
spy_dd = abs(metrics_lag1["spy_max_dd"])

c1 = strat_sharpe > spy_sharpe_val
c2 = strat_dd < 0.7 * spy_dd
c3 = pct_above_05 >= 0.6
c4 = best_lag in (1, 2)

print("\n" + "=" * 55)
print("CRITERIOS DE VALIDACION DE HIPOTESIS")
print("=" * 55)
print(f"{'1. Sharpe estrategia > SPY:':<40} {'✓' if c1 else '✗'} ({strat_sharpe:.4f} vs {spy_sharpe_val:.4f})")
print(f"{'2. Max DD < 0.7 * SPY DD:':<40} {'✓' if c2 else '✗'} ({strat_dd:.2%} vs 0.7*{spy_dd:.2%}={0.7*spy_dd:.2%})")
print(f"{'3. Corr rolling >0.5 en >=60% historico:':<40} {'✓' if c3 else '✗'} ({pct_above_05:.1%})")
print(f"{'4. Lag optimo 1 o 2 semanas:':<40} {'✓' if c4 else '✗'} (lag={best_lag}w, corr={best_corr:.4f})")
print("=" * 55)
all_pass = c1 and c2 and c3 and c4
print(f"VEREDICTO: {'GO - Fase 3 aprobada' if all_pass else 'NO-GO - Hipotesis no validada'}")
print("=" * 55)

# %% figura 1: equity curves
fig, ax = plt.subplots(figsize=(14, 6))
ax.plot(bt_lag1.index, bt_lag1["equity_curve"], color=IBERIA_RED, linewidth=1.8, label="Estrategia (lag=1)")
ax.plot(bt_lag1.index, bt_lag1["benchmark_spy"], color="#333333", linewidth=1.4, label="SPY Buy & Hold", linestyle="--")
ax.plot(bt_lag1.index, bt_lag1["benchmark_6040"], color=IBERIA_ORANGE, linewidth=1.4, label="60/40 SPY/BIL", linestyle=":")
ax.set_title("Curvas de Equity — Estrategia vs Benchmarks (desde 2010)", fontsize=13)
ax.set_ylabel("Equity (base 1.0)")
ax.set_xlabel("")
ax.legend(fontsize=10)
ax.grid(True, alpha=0.3)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
plt.tight_layout()
out1 = OUT_DIR / "02_equity_curves.png"
plt.savefig(out1, dpi=120, bbox_inches="tight")
plt.close()
print(f"\nGuardado: {out1}")

# %% figura 2: drawdown
strat_dd_series = bt_lag1["equity_curve"] / bt_lag1["equity_curve"].cummax() - 1
spy_dd_series = bt_lag1["benchmark_spy"] / bt_lag1["benchmark_spy"].cummax() - 1

fig, ax = plt.subplots(figsize=(14, 5))
ax.fill_between(bt_lag1.index, strat_dd_series, 0, alpha=0.6, color=IBERIA_RED, label="Estrategia")
ax.fill_between(bt_lag1.index, spy_dd_series, 0, alpha=0.3, color="#333333", label="SPY")
ax.set_title("Drawdown — Estrategia vs SPY", fontsize=13)
ax.set_ylabel("Drawdown")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
ax.legend(fontsize=10)
ax.grid(True, alpha=0.3)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
plt.tight_layout()
out2 = OUT_DIR / "02_drawdown.png"
plt.savefig(out2, dpi=120, bbox_inches="tight")
plt.close()
print(f"Guardado: {out2}")

# %% figura 3: signal overlay sobre SPY
spy_daily = prices_spy[prices_spy.index >= BACKTEST_START]["close"]
# Resample signal to daily for shading
sig_daily = sig_lag1_bt.copy()
sig_daily.index = sig_daily.index + pd.Timedelta(days=1)
sig_daily_full = sig_daily.reindex(spy_daily.index, method="ffill").fillna("BIL")

fig, ax = plt.subplots(figsize=(14, 6))
ax.plot(spy_daily.index, spy_daily.values, color="#333333", linewidth=1.2, label="SPY Close")

# Add colored bands for signal
prev_date = spy_daily.index[0]
prev_sig = sig_daily_full.iloc[0]
for i in range(1, len(spy_daily)):
    date = spy_daily.index[i]
    sig = sig_daily_full.iloc[i]
    if sig != prev_sig or i == len(spy_daily) - 1:
        color = IBERIA_YELLOW if prev_sig == "SPY" else IBERIA_RED
        ax.axvspan(prev_date, date, alpha=0.15, color=color, linewidth=0)
        prev_date = date
        prev_sig = sig

spy_patch = mpatches.Patch(color=IBERIA_YELLOW, alpha=0.4, label="Señal SPY")
bil_patch = mpatches.Patch(color=IBERIA_RED, alpha=0.4, label="Señal BIL")
spy_line = plt.Line2D([0], [0], color="#333333", linewidth=1.2, label="SPY Close")
ax.legend(handles=[spy_line, spy_patch, bil_patch], fontsize=10)
ax.set_title("SPY con Señal de Posicion (verde=SPY, rojo=BIL)", fontsize=13)
ax.set_ylabel("Precio SPY (USD)")
ax.grid(True, alpha=0.3)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
plt.tight_layout()
out3 = OUT_DIR / "02_signal_overlay.png"
plt.savefig(out3, dpi=120, bbox_inches="tight")
plt.close()
print(f"Guardado: {out3}")
