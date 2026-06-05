"""Fase 1 — Exploración de series FRED y cálculo de Net Liquidity.

Ejecutar:
    .venv/bin/python scripts/01_exploracion_series.py

Requiere FRED_API_KEY en .env (obtener gratis en https://fred.stlouisfed.org/docs/api/api_key.html).
Compatible con el modo percent de Jupyter/VSCode (celdas `# %%`).
"""

# %% imports
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from liquidity_monitor.analysis.net_liquidity import compute_net_liquidity
from liquidity_monitor.data.fred_client import download_series

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# %% constantes
IBERIA_RED = "#A8151C"
IBERIA_YELLOW = "#F9CD03"
IBERIA_ORANGE = "#E97B0D"
IBERIA_RED2 = "#DA162A"
IBERIA_AMBER = "#F6AF03"

SERIES = {
    "WALCL": "Balance total FED (H.4.1)",
    "WTREGEN": "Treasury General Account (TGA)",
    "RRPONTSYD": "Overnight Reverse Repo (RRP)",
    "TOTLL": "Total Loans and Leases (H.8)",
    "H8B1058NCBCMG": "Credito bancario total (H.8)",
}

# %% descarga
data = {sid: download_series(sid) for sid in SERIES}
print("\n--- Series descargadas ---")
for sid, df in data.items():
    print(
        f"{sid}: {len(df)} obs, "
        f"{df.index.min().date()} -> {df.index.max().date()}, "
        f"NaN={int(df['value'].isna().sum())}"
    )

# %% gaps
print("\n--- Analisis de gaps ---")
for sid, df in data.items():
    diff = df.index.to_series().diff().dropna()
    print(f"{sid}: max_gap={diff.max().days}d, mediana={diff.median().days}d")

# %% plot series
colors = [IBERIA_RED, IBERIA_RED2, IBERIA_ORANGE, IBERIA_YELLOW, IBERIA_AMBER]
fig, axes = plt.subplots(len(SERIES), 1, figsize=(14, 3 * len(SERIES)), sharex=False)
fig.suptitle("Series FRED — Monitor de Liquidez FED", fontsize=14, y=1.005)

for ax, (sid, label), color in zip(axes, SERIES.items(), colors):
    df = data[sid]
    ax.plot(df.index, df["value"], color=color, linewidth=1.2)
    ax.set_title(f"{sid} — {label}", fontsize=10)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(True, alpha=0.3)

plt.tight_layout()
out1 = OUT_DIR / "01_series_fred.png"
plt.savefig(out1, dpi=120, bbox_inches="tight")
print(f"\nGuardado: {out1}")

# %% net liquidity
net_liq = compute_net_liquidity(
    walcl=data["WALCL"],
    tga=data["WTREGEN"],
    rrp=data["RRPONTSYD"],
)
print("\n--- Net Liquidity (ultimas 5) ---")
print(net_liq.tail())

# %% plot net liquidity
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

ax1.plot(net_liq.index, net_liq["net_liquidity"], color=IBERIA_RED, linewidth=1.5, label="Net Liquidity")
ax1.set_title("Net Liquidity (WALCL - TGA - RRP)", fontsize=12)
ax1.set_ylabel("Millones USD")
ax1.legend()
ax1.grid(True, alpha=0.3)

bar_colors = [IBERIA_RED if v < 0 else IBERIA_YELLOW for v in net_liq["pct_change_4w"].fillna(0)]
ax2.bar(net_liq.index, net_liq["pct_change_4w"], color=bar_colors, width=5, label="pct_change_4w")
ax2.set_title("Cambio % a 4 semanas", fontsize=12)
ax2.set_ylabel("%")
ax2.axhline(0, color="black", linewidth=0.8)
ax2.legend()
ax2.grid(True, alpha=0.3)
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

plt.tight_layout()
out2 = OUT_DIR / "01_net_liquidity.png"
plt.savefig(out2, dpi=120, bbox_inches="tight")
print(f"Guardado: {out2}")
