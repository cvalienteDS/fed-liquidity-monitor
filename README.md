# Liquidity Monitor

Monitor semanal de liquidez FED que calcula `NetLiquidity = WALCL - TGA - RRP` y genera señal SPY/BIL.

## Setup

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -e ".[dev]"
```

Obtén tu API key gratuita en https://fred.stlouisfed.org/docs/api/api_key.html y copia el archivo de ejemplo:

```bash
cp .env.example .env
# edita .env y añade tu FRED_API_KEY
```

## Ejecutar exploración (Fase 1)

```bash
.venv/bin/python scripts/01_exploracion_series.py
```

El script descarga las 5 series FRED, calcula Net Liquidity y guarda dos gráficos en `data/figures/`.
Los datos se cachean en `data/cache/` como parquet para evitar descargas repetidas.

El script usa celdas `# %%` (formato percent) por lo que también se puede abrir y ejecutar interactivamente desde VSCode o Jupyter (`jupytext`).

## Tests

```bash
.venv/bin/python -m pytest tests/ -q
```
