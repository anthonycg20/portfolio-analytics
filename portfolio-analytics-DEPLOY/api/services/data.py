"""Capa de obtención de datos: BCRP, Yahoo, Finviz y TradingView."""

from datetime import date

import numpy as np
import pandas as pd
import requests
import yfinance as yf
from finvizfinance.group.overview import Overview
from finvizfinance.group.valuation import Valuation
from tvDatafeed import Interval, TvDatafeed

from api.services.cache import ttl_cache

MAPA_NOMBRES_FINVIZ = {
    "Technology": "Tecnología",
    "Financial": "Financiero",
    "Energy": "Energía",
    "Healthcare": "Salud",
    "Consumer Cyclical": "Consumo Discrecional",
    "Consumer Defensive": "Consumo Masivo",
    "Basic Materials": "Materiales Básicos",
    "Industrials": "Industriales",
    "Utilities": "Servicios Públicos",
    "Real Estate": "Bienes Raíces",
    "Communication Services": "Comunicación",
}

MESES_ES_TO_EN = {
    "Ene.": "Jan.", "Feb.": "Feb.", "Mar.": "Mar.", "Abr.": "Apr.",
    "May.": "May.", "Jun.": "Jun.", "Jul.": "Jul.", "Ago.": "Aug.",
    "Sep.": "Sep.", "Oct.": "Oct.", "Nov.": "Nov.", "Dic.": "Dec.",
}


@ttl_cache(ttl_seconds=3600)
def obtener_serie_bcrp(cod_ser, per="/2022-1/2026-10"):
    url = f"https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{cod_ser}/json{per}"
    try:
        response = requests.get(url, timeout=5)
        response_json = response.json()
        valores, fechas = [], []
        for i in response_json.get("periods"):
            for w in i["values"]:
                valores.append(float(w))
            fechas.append(i["name"])
        df = pd.DataFrame({"Fechas": fechas, "Valores": valores})

        for es_abbr, en_abbr in MESES_ES_TO_EN.items():
            df["Fechas"] = df["Fechas"].astype(str).str.replace(es_abbr, en_abbr, regex=False)
        df["Fechas"] = pd.to_datetime(df["Fechas"], format="%b.%Y")
        return df
    except requests.exceptions.Timeout:
        raise
    except Exception:
        return pd.DataFrame(columns=["Fechas", "Valores"])


@ttl_cache(ttl_seconds=3600)
def obtener_serie_yahoo(ticker, period="5y"):
    try:
        data = yf.download(ticker, period=period, progress=False)
        if data.empty:
            return pd.DataFrame(columns=["Fechas", "Valores"])
        df = data.reset_index()[["Date", "Close"]]
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = ["Date", "Close"]
        df.columns = ["Fechas", "Valores"]
        df["Fechas"] = pd.to_datetime(df["Fechas"])
        return df
    except Exception:
        return pd.DataFrame(columns=["Fechas", "Valores"])


@ttl_cache(ttl_seconds=3600)
def obtener_fundamentales_finviz(sectores):
    df_overview = Overview().screener_view(group="Sector")
    df_valuation = Valuation().screener_view(group="Sector")
    df_merged = pd.merge(df_overview, df_valuation, on="Name", suffixes=("", "_val"))

    def clean_num(val, is_market_cap=False):
        if pd.isna(val) or val == "-":
            return np.nan
        val = str(val).replace(",", "").replace("%", "")
        if is_market_cap and "B" in val:
            return float(val.replace("B", ""))
        try:
            return float(val)
        except ValueError:
            return np.nan

    datos = []
    for _, row in df_merged.iterrows():
        nombre_ingles = row["Name"]
        if nombre_ingles in MAPA_NOMBRES_FINVIZ:
            sector_es = MAPA_NOMBRES_FINVIZ[nombre_ingles]
            dividend = clean_num(row.get("Dividend"))
            short_float = clean_num(row.get("Float Short"))
            datos.append({
                "Sector": sector_es,
                "Ticker": sectores.get(sector_es, "-"),
                "Market Cap ($B)": clean_num(row.get("Market Cap"), is_market_cap=True),
                "P/E": clean_num(row.get("P/E")),
                "Fwd P/E": clean_num(row.get("Fwd P/E")),
                "PEG": clean_num(row.get("PEG")),
                "P/S": clean_num(row.get("P/S")),
                "P/B": clean_num(row.get("P/B")),
                "Dividend Yield (%)": dividend * 100 if dividend else np.nan,
                "Short Float (%)": short_float * 100 if short_float else np.nan,
            })
    return pd.DataFrame(datos)


@ttl_cache(ttl_seconds=3600)
def obtener_fundamentales_sectoriales(sectores):
    datos = []
    for nombre_sector, ticker in sectores.items():
        try:
            info = yf.Ticker(ticker).info
            mcap = info.get("marketCap") or info.get("totalAssets") or 0
            pe = info.get("trailingPE")
            fwd_pe = info.get("forwardPE")
            peg = info.get("pegRatio")
            ps = info.get("priceToSalesTrailing12Months")
            pb = info.get("priceToBook")
            div_yield = info.get("dividendYield") or info.get("trailingAnnualDividendYield")
            if div_yield and div_yield < 1:
                div_yield *= 100
            short_float = info.get("shortPercentOfFloat")
            if short_float and short_float < 1:
                short_float *= 100
            recom = info.get("recommendationKey", "N/A").replace("_", " ").title()
            datos.append({
                "Sector": nombre_sector,
                "Ticker": ticker,
                "Market Cap ($B)": round(mcap / 1e9, 2) if mcap else None,
                "P/E": round(pe, 2) if pe is not None else None,
                "Fwd P/E": round(fwd_pe, 2) if fwd_pe is not None else None,
                "PEG": round(peg, 2) if peg is not None else None,
                "P/S": round(ps, 2) if ps is not None else None,
                "P/B": round(pb, 2) if pb is not None else None,
                "Dividend Yield (%)": round(div_yield, 2) if div_yield is not None else None,
                "Short Float (%)": round(short_float, 2) if short_float is not None else None,
                "Recomendación": recom,
            })
        except Exception:
            datos.append({
                "Sector": nombre_sector, "Ticker": ticker,
                "Market Cap ($B)": None, "P/E": None, "Fwd P/E": None,
                "PEG": None, "P/S": None, "P/B": None,
                "Dividend Yield (%)": None, "Short Float (%)": None,
                "Recomendación": "N/A",
            })
    return pd.DataFrame(datos)


def _rows_json_safe(df):
    """Convierte NaN/inf en None para que la respuesta sea JSON válido."""
    df = df.replace([np.inf, -np.inf], np.nan)
    return [
        {k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in row.items()}
        for row in df.to_dict(orient="records")
    ]


def obtener_fundamentales(sectores):
    """Finviz primero; si falla (403 en serverless), usa yfinance."""
    try:
        df = obtener_fundamentales_finviz(sectores)
        if df is None or df.empty:
            raise RuntimeError("finviz vacío")
        return {"source": "finviz", "rows": _rows_json_safe(df)}
    except Exception:
        df = obtener_fundamentales_sectoriales(sectores)
        return {"source": "yfinance", "rows": _rows_json_safe(df)}


def descargar_precios_tv(activos, inicio, fin, tv=None):
    """Descarga precios diarios de TradingView. Una sola instancia por request."""
    if tv is None:
        tv = TvDatafeed()
    df_precios = pd.DataFrame()
    nombres_validos = []
    mapeo_sectores = {}

    dias_totales = (date.fromisoformat(fin) - date.fromisoformat(inicio)).days
    n_bars = max(30, min(int((dias_totales * 5) / 7) + 30, 1200))

    for activo in activos:
        nombre_col = f"{activo['simbolo']} ({activo['exchange']})"
        try:
            data = tv.get_hist(
                symbol=activo["simbolo"],
                exchange=activo["exchange"],
                interval=Interval.in_daily,
                n_bars=n_bars,
            )
            if data is not None and not data.empty:
                data.index = pd.to_datetime(data.index).normalize()
                df_precios[nombre_col] = data["close"]
                nombres_validos.append(nombre_col)
                mapeo_sectores[nombre_col] = activo["sector"]
        except Exception:
            pass

    if df_precios.empty:
        raise RuntimeError("SIN DATOS TV")

    df_precios = df_precios.loc[str(inicio):str(fin)].dropna()
    if df_precios.empty:
        raise RuntimeError("SIN DATOS TV")
    return df_precios, nombres_validos, mapeo_sectores


def descargar_benchmark_tv(bench, n_bars, tv=None):
    """Descarga el benchmark. Devuelve None si falla."""
    if tv is None:
        tv = TvDatafeed()
    simbolo, exchange = bench
    try:
        data = tv.get_hist(
            symbol=simbolo, exchange=exchange,
            interval=Interval.in_daily, n_bars=n_bars,
        )
        if data is not None and not data.empty:
            data.index = pd.to_datetime(data.index).normalize()
            return data["close"]
    except Exception:
        pass
    return None
