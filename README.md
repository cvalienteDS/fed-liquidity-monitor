# FED Liquidity Monitor

Monitor semanal de liquidez de la Reserva Federal que genera una señal de inversión **SPY ↔ BIL** (bolsa vs fondo monetario) según la expansión o contracción de liquidez.

## Hipótesis

> Cuando la FED inyecta liquidez al sistema (imprime dinero, reduce el saldo de la cuenta del Tesoro TGA, o se vacía el Reverse Repo RRP), la bolsa tiende a subir. Cuando la drena, tiende a bajar. Una estrategia que rote entre **bolsa (SPY)** en expansión y **fondo monetario (BIL)** en contracción debería ofrecer **mejor relación rentabilidad/riesgo** que un buy & hold.

Métrica núcleo: `NetLiquidity = WALCL − TGA − RRP`

## Resultados del backtest (2010–2026)

| Métrica | Estrategia | SPY Buy & Hold | 60/40 SPY/BIL |
|---|---|---|---|
| CAGR | 11.64 % | 14.29 % | — |
| Sharpe | **0.91** | 0.87 | 0.92 |
| Max Drawdown | **−22.2 %** | −33.7 % | −21.2 % |
| Sortino | 0.86 | 1.07 | — |

**Conclusión:** la estrategia **protege mejor en caídas** (−22 % vs −34 %) con un Sharpe ligeramente superior, pero **renta menos en total** porque a veces sale a BIL y se pierde rebotes. Funciona como **filtro de régimen**, no como predictor de retornos semanales.

### Evolución equity curves

![Equity curves](data/figures/02_equity_curves.png)

### Net Liquidity histórico

![Net Liquidity](data/figures/01_net_liquidity.png)

## Setup

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -e ".[dev]"

cp .env.example .env
# edita .env y añade tu FRED_API_KEY (gratis: https://fred.stlouisfed.org/docs/api/api_key.html)
```

## Ejecutar

```bash
# Fase 1 — descarga + exploración de series FRED
.venv/bin/python scripts/01_exploracion_series.py

# Fase 2 — backtest de la estrategia
.venv/bin/python scripts/02_backtest_hipotesis.py

# Validación del lag óptimo (cross-correlation)
.venv/bin/python scripts/03_validacion_lag.py
```

Los scripts usan formato percent (`# %%`) por lo que también se pueden ejecutar interactivamente en VSCode/Jupyter.

## Tests

```bash
.venv/bin/python -m pytest tests/ -q
```

## Estructura

```
src/liquidity_monitor/
├── data/           # clientes FRED y yfinance con caché parquet
├── analysis/       # net_liquidity, signals, regime
├── backtest/       # engine y métricas
└── dashboard/      # (Fase 3 — pendiente de validación)
```

## Fuentes de datos

- **FRED** (Federal Reserve Economic Data) — series H.4.1 y H.8 vía `fredapi`
- **Yahoo Finance** — precios SPY y BIL vía `yfinance`

## Stack

Python 3.11+, `pandas`, `fredapi`, `yfinance`, `matplotlib`, `pytest`, `streamlit` (planificado).
