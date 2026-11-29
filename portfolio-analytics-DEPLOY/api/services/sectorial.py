"""Servicio de análisis sectorial (ETFs)."""

import pandas as pd
import yfinance as yf

from api.services.data import obtener_fundamentales

SECTORES = {
    "Tecnología": "XLK",
    "Financiero": "XLF",
    "Energía": "XLE",
    "Salud": "XLV",
    "Consumo Discrecional": "XLY",
    "Consumo Masivo": "XLP",
    "Materiales Básicos": "XLB",
    "Industriales": "XLI",
    "Servicios Públicos": "XLU",
    "Bienes Raíces": "XLRE",
    "Comunicación": "XLC",
}


def _json_safe(value):
    if isinstance(value, float):
        import math
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    return value


def sectorial(periodo):
    tickers = list(SECTORES.values())
    data = yf.download(tickers, period=periodo, progress=False)["Close"]
    if data.empty:
        return {"periodo": periodo, "rendimientos": [], "fundamentales": [], "source": "none"}

    precios_inicio = data.iloc[0]
    precios_fin = data.iloc[-1]
    rendimientos = ((precios_fin - precios_inicio) / precios_inicio) * 100

    mapa_nombres = {v: k for k, v in SECTORES.items()}
    filas = []
    for ticker, valor in rendimientos.items():
        try:
            v = round(float(valor), 2)
        except (TypeError, ValueError):
            continue
        filas.append({
            "sector": mapa_nombres.get(ticker, ticker),
            "ticker": ticker,
            "rendimiento": v,
        })
    filas.sort(key=lambda r: r["rendimiento"], reverse=True)

    fundamental = obtener_fundamentales(SECTORES)
    return {
        "periodo": periodo,
        "rendimientos": filas,
        "fundamentales": _json_safe(fundamental["rows"]),
        "source": fundamental["source"],
    }
