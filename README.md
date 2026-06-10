# FED Liquidity Monitor

Monitor semanal de liquidez de la Reserva Federal que genera una señal de inversión **SPY ↔ BIL** (bolsa vs fondo monetario) según la expansión o contracción de liquidez.

## Hipótesis

> Cuando la FED inyecta liquidez al sistema (imprime dinero, reduce el saldo de la cuenta del Tesoro TGA, o se vacía el Reverse Repo RRP), la bolsa tiende a subir. Cuando la drena, tiende a bajar. Una estrategia que rote entre **bolsa (SPY)** en expansión y **fondo monetario (BIL)** en contracción debería ofrecer **mejor relación rentabilidad/riesgo** que un buy & hold.

Métrica núcleo: `NetLiquidity = WALCL − TGA − RRP`

## Resultados del backtest (2010–2026)

> Cifras recalculadas tras corregir el bug de unidades del RRP (ver más abajo). Estrategia = lag 1 semana.

| Métrica | Estrategia | SPY Buy & Hold | 60/40 SPY/BIL |
|---|---|---|---|
| CAGR | 13.28 % | 14.29 % | — |
| Sharpe | **1.00** | 0.87 | 0.92 |
| Max Drawdown | **−19.1 %** | −33.7 % | −21.2 % |
| Sortino | 0.98 | 1.07 | — |

**Glosario rápido de métricas:**
- **CAGR** — crecimiento anual medio de tu dinero (con interés compuesto). Más alto = ganas más.
- **Sharpe** — rentabilidad por unidad de riesgo/volatilidad. >1 bueno, <1 mediocre. ¿Compensa el sufrimiento?
- **Sortino** — como Sharpe pero solo penaliza las caídas, no los vaivenes al alza.
- **Max Drawdown** — la peor caída de pico a fondo. Menos negativo = menos doloroso.

**Conclusión:** la estrategia gana casi lo mismo que comprar y mantener el SP500 (13,3 % vs 14,3 % anual) pero con **mucho menos dolor en las caídas** (−19 % vs −34 %) y mejor Sharpe (1,00 vs 0,87). Veredicto del validador: **NO-GO** — pasa Sharpe y drawdown, pero falla la correlación predictiva (corr rolling >0.5 solo el 1.5 % del histórico; lag óptimo 4 semanas). Es decir: sirve como **filtro de régimen / riesgo, no como predictor** de la semana siguiente.

> **Fix de unidades (rama `fix/rrp-units`):** WALCL y TGA llegan de FRED en *millones* y RRP en *miles de millones*. La versión previa los restaba en crudo, contando el RRP 1000× de menos y corrompiendo el histórico 2021-23 (cuando el RRP valía ~$2,3 B). Ahora se normaliza todo a miles de millones.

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
