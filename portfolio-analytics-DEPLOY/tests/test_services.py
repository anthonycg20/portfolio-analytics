import pandas as pd
import pytest
from api.services.macro import macro
from api.services.sectorial import sectorial


def test_macro_pe(monkeypatch):
    monkeypatch.setattr(
        "api.services.macro.obtener_serie_bcrp",
        lambda cod: pd.DataFrame({
            "Fechas": pd.to_datetime(["2024-01-01"]), "Valores": [1.0],
        }),
    )
    r = macro("pe")
    assert r["pais"] == "pe"
    assert len(r["series"]) == 4
    assert r["series"][0]["nombre"] == "PBI"
    assert r["series"][0]["fechas"] == ["2024-01"]


def test_macro_usa_y_metales(monkeypatch):
    monkeypatch.setattr(
        "api.services.macro.obtener_serie_yahoo",
        lambda ticker, period="5y": pd.DataFrame({
            "Fechas": pd.to_datetime(["2024-01-01"]), "Valores": [100.0],
        }),
    )
    assert len(macro("usa")["series"]) == 6
    assert len(macro("metales")["series"]) == 3


def test_macro_pais_invalido():
    with pytest.raises(ValueError, match="pais"):
        macro("xyz")


def test_sectorial_calcula_rendimientos(monkeypatch):
    tickers = ["XLK", "XLF"]
    idx = pd.to_datetime(["2024-01-01", "2024-01-31"])
    precios = pd.DataFrame({t: [100.0, 110.0] for t in tickers}, index=idx)
    monkeypatch.setattr(
        "api.services.sectorial.yf.download",
        lambda *a, **k: {"Close": precios},
    )
    monkeypatch.setattr(
        "api.services.sectorial.obtener_fundamentales",
        lambda s: {"source": "yfinance", "rows": []},
    )
    r = sectorial("1y")
    assert len(r["rendimientos"]) == 2
    assert r["rendimientos"][0]["rendimiento"] == 10.0
    assert r["source"] == "yfinance"
