"""Servicio de indicadores macroeconómicos."""

from api.services.data import obtener_serie_bcrp, obtener_serie_yahoo

SERIES_BCRP = {
    "PBI": "PN01728AM",
    "Tasa de Referencia": "PD04722MM",
    "Inflación": "PN01273PM",
    "Tasa de Desempleo": "PN38063GM",
}
SERIES_USA = {
    "PBI (Miles de Millones USD)": "GDP",
    "Inflación IPC (Índice)": "CPIAUCSL",
    "Tasa de Desempleo (%)": "UNRATE",
    "Tasa de Interés FED (%)": "FEDFUNDS",
    "Tasa Bonos Tesoro 10A (%)": "DGS10",
    "Producción Industrial (Índice)": "INDPRO",
}
SERIES_METALES = {"Oro": "GC=F", "Plata": "SI=F", "Cobre": "HG=F"}


def _to_series(nombre, df):
    return {
        "nombre": nombre,
        "fechas": [d.strftime("%Y-%m") for d in df["Fechas"]],
        "valores": [float(v) for v in df["Valores"]],
    }


def macro(pais):
    if pais == "pe":
        fuentes = [(nombre, obtener_serie_bcrp(cod)) for nombre, cod in SERIES_BCRP.items()]
    elif pais == "usa":
        fuentes = [(nombre, obtener_serie_yahoo(cod)) for nombre, cod in SERIES_USA.items()]
    elif pais == "metales":
        fuentes = [(nombre, obtener_serie_yahoo(cod)) for nombre, cod in SERIES_METALES.items()]
    else:
        raise ValueError("pais inválido: usa pe, usa o metales")

    series = [_to_series(nombre, df) for nombre, df in fuentes if not df.empty]
    return {"pais": pais, "series": series}
