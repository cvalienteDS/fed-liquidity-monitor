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

## Ejecutar notebook de exploración

```bash
source .venv/bin/activate
jupyter notebook notebooks/01_exploracion_series.ipynb
```

El notebook descarga las 5 series FRED, calcula Net Liquidity y las visualiza.
Los datos se cachean en `data/cache/` como parquet para evitar descargas repetidas.
