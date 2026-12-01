"""Descarga respuestas reales de produccion para usarlas como fixtures visuales."""

import json
from datetime import date
from pathlib import Path

import requests

BASE = "https://portfolio-analytics-neon.vercel.app"
OUT = Path(__file__).resolve().parent / "fixtures"
OUT.mkdir(exist_ok=True)

macro = requests.get(BASE + "/api/analytics/macro?pais=pe", timeout=90).json()
(OUT / "macro.json").write_text(json.dumps(macro, ensure_ascii=False), encoding="utf-8")

sectorial = requests.get(BASE + "/api/analytics/sectorial?periodo=1y", timeout=90).json()
(OUT / "sectorial.json").write_text(json.dumps(sectorial, ensure_ascii=False), encoding="utf-8")

activos = [
    {"simbolo": "AAPL", "exchange": "NASDAQ", "sector": "Tecnología"},
    {"simbolo": "XOM", "exchange": "NYSE", "sector": "Energía"},
    {"simbolo": "GC1!", "exchange": "COMEX", "sector": "Materias Primas"},
]
fin = date.today()
inicio = fin.replace(year=fin.year - 4)
body = {
    "activos": activos,
    "restricciones": {"minActivo": 0.01, "minSectores": {}},
    "parametros": {
        "rf": 0.045,
        "benchmark": "S&P 500 (SPY)",
        "inicio": inicio.isoformat(),
        "fin": fin.isoformat(),
        "vistasBL": {f"{a['simbolo']} ({a['exchange']})": 0.08 for a in activos},
        "tau": 0.05,
        "confianza": 0.5,
        "aversion": 2.5,
    },
}
opt = requests.post(BASE + "/api/analytics/optimize", json=body, timeout=180).json()
(OUT / "optimize.json").write_text(json.dumps(opt, ensure_ascii=False), encoding="utf-8")

for name in ("macro", "sectorial", "optimize"):
    print(name, (OUT / f"{name}.json").stat().st_size, "bytes")
