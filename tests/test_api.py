from fastapi.testclient import TestClient
from api.analytics import app

BODY = {
    "activos": [
        {"simbolo": "AAPL", "exchange": "NASDAQ", "sector": "Tecnología"},
        {"simbolo": "XOM", "exchange": "NYSE", "sector": "Energía"},
    ],
    "restricciones": {"minActivo": 0.01, "minSectores": {}},
    "parametros": {
        "rf": 0.045,
        "benchmark": "SPY",
        "inicio": "2024-01-01",
        "fin": "2024-12-31",
        "vistasBL": {"AAPL (NASDAQ)": 0.08, "XOM (NYSE)": 0.08},
        "tau": 0.05,
        "confianza": 0.5,
        "aversion": 2.5,
    },
}


def test_api_timeout_devuelve_error_200(monkeypatch):
    import requests
    def lento(*a, **k):
        raise requests.exceptions.Timeout("timeout")
    monkeypatch.setattr("api.services.data.requests.get", lento)
    client = TestClient(app)
    resp = client.get("/api/analytics/macro?pais=pe")
    assert resp.status_code == 200
    assert "error" in resp.json()


def test_cors_no_es_wildcard():
    client = TestClient(app)
    resp = client.options(
        "/api/analytics/macro",
        headers={"Origin": "https://ejemplo.com", "Access-Control-Request-Method": "GET"},
    )
    assert resp.headers.get("access-control-allow-origin") != "*"


def test_api_macros():
    client = TestClient(app)
    resp = client.get("/api/analytics/macro?pais=pe")
    assert resp.status_code == 200
    assert resp.json()["pais"] == "pe"


def test_api_sectorial_serializa_nan(monkeypatch):
    import math
    monkeypatch.setattr(
        "api.services.sectorial.yf.download",
        lambda *a, **k: {"Close": __import__("pandas").DataFrame(
            {"XLK": [100.0, 110.0]},
            index=__import__("pandas").to_datetime(["2024-01-01", "2024-01-31"]),
        )},
    )
    monkeypatch.setattr(
        "api.services.sectorial.obtener_fundamentales",
        lambda s: {"source": "yfinance", "rows": [{"Sector": "Tecnología", "Ticker": "XLK", "P/B": math.nan}]},
    )
    client = TestClient(app)
    resp = client.get("/api/analytics/sectorial?periodo=1y")
    assert resp.status_code == 200
    assert resp.json()["fundamentales"][0]["P/B"] is None


def test_api_optimize_tv_error(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("SIN DATOS TV")

    monkeypatch.setattr("api.services.optimizer.descargar_precios_tv", boom)
    client = TestClient(app)
    resp = client.post("/api/analytics/optimize", json=BODY)
    assert resp.status_code == 200
    assert resp.json()["error"] == "SIN DATOS TV"
