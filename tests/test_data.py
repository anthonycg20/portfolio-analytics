import pandas as pd
import pytest
from api.services.data import (
    obtener_serie_bcrp,
    obtener_serie_yahoo,
    obtener_fundamentales,
    descargar_precios_tv,
)


def test_obtener_serie_bcrp_parsea_meses_espanol(monkeypatch):
    payload = {"periods": [
        {"name": "Ene.2022", "values": ["1.5"]},
        {"name": "Abr.2022", "values": ["2.0"]},
    ]}

    class Resp:
        def json(self):
            return payload

    monkeypatch.setattr("api.services.data.requests.get", lambda url, **kwargs: Resp())
    df = obtener_serie_bcrp("PN01273PM")
    assert list(df.columns) == ["Fechas", "Valores"]
    assert df["Valores"].tolist() == [1.5, 2.0]
    assert pd.api.types.is_datetime64_any_dtype(df["Fechas"])
    assert df["Fechas"].isna().sum() == 0


def test_obtener_serie_bcrp_falla_vacio(monkeypatch):
    def boom(url):
        raise RuntimeError("network")

    monkeypatch.setattr("api.services.data.requests.get", boom)
    df = obtener_serie_bcrp("BAD")
    assert df.empty
    assert list(df.columns) == ["Fechas", "Valores"]


def test_obtener_serie_yahoo(monkeypatch):
    raw = pd.DataFrame({
        "Date": pd.to_datetime(["2024-01-01", "2024-01-02"]),
        "Close": [10.0, 11.0],
    })
    monkeypatch.setattr("api.services.data.yf.download", lambda *a, **k: raw)
    df = obtener_serie_yahoo("GC=F")
    assert list(df.columns) == ["Fechas", "Valores"]
    assert df["Valores"].tolist() == [10.0, 11.0]


def test_obtener_fundamentales_fallback_a_yfinance(monkeypatch):
    def falla(sectores):
        raise RuntimeError("403")

    monkeypatch.setattr("api.services.data.obtener_fundamentales_finviz", falla)
    monkeypatch.setattr(
        "api.services.data.obtener_fundamentales_sectoriales",
        lambda s: pd.DataFrame([{"Sector": "Tecnología", "Ticker": "XLK", "P/E": 30.0}]),
    )
    result = obtener_fundamentales({"Tecnología": "XLK"})
    assert result["source"] == "yfinance"
    assert result["rows"][0]["P/E"] == 30.0


def test_obtener_fundamentales_usa_finviz_cuando_disponible(monkeypatch):
    monkeypatch.setattr(
        "api.services.data.obtener_fundamentales_finviz",
        lambda s: pd.DataFrame([{"Sector": "Tecnología", "Ticker": "XLK", "P/E": 25.0}]),
    )
    result = obtener_fundamentales({"Tecnología": "XLK"})
    assert result["source"] == "finviz"
    assert result["rows"][0]["P/E"] == 25.0


def test_descargar_precios_tv_usa_instancia_unica(monkeypatch):
    calls = []

    class FakeTV:
        def __init__(self):
            calls.append("init")

        def get_hist(self, **kw):
            return pd.DataFrame(
                {"close": [1.0, 2.0]},
                index=pd.to_datetime(["2024-01-01", "2024-01-02"]),
            )

    monkeypatch.setattr("api.services.data.TvDatafeed", FakeTV)
    precios, nombres, sectores = descargar_precios_tv(
        [{"simbolo": "AAPL", "exchange": "NASDAQ", "sector": "Tecnología"}],
        "2024-01-01",
        "2024-01-31",
    )
    assert calls == ["init"]
    assert nombres == ["AAPL (NASDAQ)"]
    assert sectores["AAPL (NASDAQ)"] == "Tecnología"
    assert list(precios.columns) == ["AAPL (NASDAQ)"]


def test_descargar_precios_tv_sin_datos_lanza_error(monkeypatch):
    class FakeTV:
        def get_hist(self, **kw):
            return None

    monkeypatch.setattr("api.services.data.TvDatafeed", FakeTV)
    with pytest.raises(RuntimeError, match="SIN DATOS TV"):
        descargar_precios_tv(
            [{"simbolo": "X", "exchange": "NYSE", "sector": "S"}],
            "2024-01-01",
            "2024-01-31",
        )
