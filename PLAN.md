# Plan: Monitor de Liquidez FED para decisión SPY vs. BIL

## Contexto

El objetivo es construir un sistema que descargue semanalmente los informes de la FED (H.4.1 y H.8), calcule la **Liquidez Neta** (`WALCL - TGA - RRP`) y genere una señal accionable: estar invertido en **SPY** durante expansión de liquidez, o refugiarse en **BIL** (fondo monetario / T-Bills) durante contracción.

La hipótesis se apoya en evidencia conocida:
- Correlación 0.81 entre Net Liquidity y S&P 500 en 2020-2022.
- Lag de 1-2 semanas entre cambio de liquidez y movimiento del mercado → ventaja predictiva.
- Durante QT 2022-2026, el vaciado del RRP (~$2.3T) compensó la reducción del balance, manteniendo el mercado.
- Riesgo actual: RRP cercano a cero → el peso analítico debe rotar hacia TGA.

Flujo en 3 fases: **(1)** descarga + análisis histórico, **(2)** backtest y validación de hipótesis, **(3)** dashboard Streamlit si la hipótesis se valida.

## Stack

- **Python 3.11+** con `uv` o `venv`
- `fredapi` — series oficiales FED (requiere API key gratuita en https://fred.stlouisfed.org/docs/api/api_key.html)
- `yfinance` — precios SPY/BIL
- `pandas`, `numpy` — análisis
- `matplotlib` / `plotly` — gráficos (usar colores corporativos Iberia: `#A8151C`, `#F9CD03`, `#E97B0D`)
- `streamlit` — dashboard final (fase 3)
- `pytest` — tests del motor de señales

## Series FRED a descargar

| Código FRED | Descripción | Frecuencia |
|---|---|---|
| `WALCL` | Balance total FED (H.4.1) | Semanal (miércoles) |
| `WTREGEN` | Treasury General Account (TGA) | Semanal |
| `RRPONTSYD` | Overnight Reverse Repo (RRP) | Diaria → resamplear a semanal |
| `H8B1058NCBCMG` o equivalente H.8 | Crédito bancario total | Semanal |
| `TOTLL` | Total Loans and Leases (H.8) | Semanal |

**Fórmula principal:** `NetLiquidity = WALCL - WTREGEN - RRPONTSYD`

## Estructura del proyecto

```
liquidity_monitor/
├── pyproject.toml
├── .env.example                    # FRED_API_KEY=...
├── README.md
├── src/liquidity_monitor/
│   ├── data/
│   │   ├── fred_client.py         # wrapper fredapi con caché local parquet
│   │   ├── prices_client.py       # yfinance SPY, BIL
│   │   └── cache/                 # parquet semanal
│   ├── analysis/
│   │   ├── net_liquidity.py       # cálculo + variantes (con/sin H.8)
│   │   ├── signals.py             # generación de señal expansión/contracción
│   │   └── regime.py              # detector "RRP agotado" → cambio de pesos
│   ├── backtest/
│   │   ├── engine.py              # rotación SPY/BIL con lag configurable
│   │   ├── metrics.py             # Sharpe, max DD, CAGR, hit-rate
│   │   └── report.py              # gráficos comparativos
│   └── dashboard/
│       └── app.py                 # Streamlit (fase 3)
├── notebooks/
│   ├── 01_exploracion_series.ipynb
│   ├── 02_backtest_hipotesis.ipynb
│   └── 03_validacion_lag.ipynb
└── tests/
```

## Fase 1 — Descarga y exploración

1. Crear rama `feat/liquidity-monitor-init` (git conventional commits).
2. Inicializar repo, `pyproject.toml`, `.env` con `FRED_API_KEY`.
3. `fred_client.py`: función `download_series(series_id, start='2003-01-01')` que descarga y persiste en `data/cache/{series_id}.parquet`. Reutilizable e idempotente.
4. `prices_client.py`: descargar SPY y BIL desde 2007 (BIL inicia 2007-05) en parquet.
5. Notebook `01_exploracion_series.ipynb`: visualizar las 5 series, comprobar gaps/NaN, alinear a miércoles (día de publicación H.4.1).
6. `net_liquidity.py`: calcular `NetLiquidity` y su `pct_change` semanal y a 4 semanas. Exponer también variante extendida con señal H.8 (crédito bancario como confirmador).

## Fase 2 — Backtest y validación

**Reglas de señal (a parametrizar):**
- **Expansión**: `NetLiquidity` sube N semanas consecutivas o cambio 4w > umbral X% → posición **SPY**.
- **Contracción**: cambio 4w < -X% → posición **BIL**.
- **Lag configurable**: aplicar señal con desfase de 1 o 2 semanas (validar cuál maximiza Sharpe).
- **Régimen RRP agotado**: si `RRPONTSYD < $100B`, cambiar la fórmula y dar más peso a `ΔTGA` invertido (TGA sube → liquidez drena).

**Backtest (`backtest/engine.py`):**
- Periodo: 2010-01 a hoy (cubre QE post-GFC, COVID, QT 2022-2026).
- Rebalanceo semanal los jueves (día después de publicación).
- Costes: 1bp por rotación.
- Comparar contra **buy & hold SPY** y **60/40 SPY/BIL fijo**.

**Métricas (`backtest/metrics.py`):** CAGR, Sharpe, Sortino, Max Drawdown, % tiempo en mercado, hit-rate de señales, correlación rolling 26w `NetLiquidity` vs SPY.

**Criterios de validación de hipótesis** (deben cumplirse todos):
1. Sharpe estrategia > Sharpe buy & hold SPY.
2. Max Drawdown estrategia < 0.7 × Max Drawdown SPY.
3. Correlación rolling NetLiquidity↔SPY > 0.5 en al menos 60% del histórico.
4. Lag óptimo (1 o 2 semanas) confirmado estadísticamente.

Notebook `03_validacion_lag.ipynb`: cross-correlation function para confirmar el lag empíricamente.

## Fase 3 — Dashboard (solo si hipótesis validada)

`dashboard/app.py` (Streamlit):
- KPI superior: **señal actual** (SPY / BIL) + nivel Net Liquidity vs media 26w.
- Gráfico 1: Net Liquidity + componentes (WALCL, TGA, RRP) — colores corporativos Iberia.
- Gráfico 2: SPY overlay con señal histórica (bandas verde/rojo según régimen).
- Gráfico 3: Equity curve de la estrategia vs buy & hold.
- Alerta visual: badge cuando `RRP < $100B` indicando cambio de régimen.
- Botón "Refrescar datos" → llama a `fred_client.download_series` para todas las series.
- Programable con cron semanal jueves para refresh automático.

## Verificación end-to-end

1. **Datos**: tras Fase 1, verificar que `data/cache/` contiene 5 parquets con últimas fechas dentro de los últimos 7 días.
2. **Cálculo**: test unitario en `tests/test_net_liquidity.py` con valores conocidos (ej: junio 2022 WALCL ≈ $8.9T).
3. **Backtest**: ejecutar `python -m liquidity_monitor.backtest.engine` y comprobar que genera report HTML con métricas y los 4 criterios de validación marcados ✓/✗.
4. **Dashboard**: `streamlit run src/liquidity_monitor/dashboard/app.py` y verificar que la señal actual coincide con el último valor calculado en el notebook.

## Entregables por fase

- **F1**: repo inicializado + notebook exploración + 5 series cacheadas.
- **F2**: report de backtest con veredicto sobre los 4 criterios. **Decisión go/no-go aquí**.
- **F3** (condicional): dashboard funcional + instrucciones de despliegue local.
