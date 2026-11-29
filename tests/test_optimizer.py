import pandas as pd
import pytest
from api.services.optimizer import optimize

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


def test_optimize_vistas_bl_compat(monkeypatch):
    idx = pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"])
    precios = pd.DataFrame(
        {"AAPL (NASDAQ)": [10.0, 11.0, 12.0], "XOM (NYSE)": [20.0, 21.0, 20.0]},
        index=idx,
    )
    monkeypatch.setattr(
        "api.services.optimizer.descargar_precios_tv",
        lambda *a, **k: (
            precios,
            ["AAPL (NASDAQ)", "XOM (NYSE)"],
            {"AAPL (NASDAQ)": "Tecnología", "XOM (NYSE)": "Energía"},
        ),
    )
    monkeypatch.setattr(
        "api.services.optimizer.descargar_benchmark_tv", lambda *a, **k: None
    )
    r = optimize(BODY)
    assert set(r["optimos"].keys()) == {"minVar", "sharpe", "maxRet", "blackLitterman"}
    assert "kpis" in r and "drawdown" in r
    assert abs(sum(r["optimos"]["sharpe"]["pesos"]) - 1.0) < 1e-6


def test_optimize_menos_de_dos_activos():
    body = dict(BODY)
    body["activos"] = BODY["activos"][:1]
    with pytest.raises(ValueError, match="2 activos"):
        optimize(body)


def test_optimize_fechas_invertidas():
    body = dict(BODY)
    body["parametros"] = dict(BODY["parametros"], inicio="2026-01-01", fin="2024-01-01")
    with pytest.raises(ValueError, match="inicio"):
        optimize(body)


def test_optimize_propaga_error_tv(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("SIN DATOS TV")

    monkeypatch.setattr("api.services.optimizer.descargar_precios_tv", boom)
    with pytest.raises(RuntimeError, match="SIN DATOS TV"):
        optimize(BODY)
