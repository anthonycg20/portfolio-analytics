# ATLAS / Portfolio Analytics

Dashboard financiero propio (HTML/CSS/JS + FastAPI en Vercel) que reemplaza la app Streamlit `app_IP.py`.

## Estructura

```
public/    frontend estático (index.html, styles.css, app.js, vendor/plotly.min.js)
api/       FastAPI serverless (analytics.py + services/)
tests/     pytest
```

## Desarrollo local

```bash
pip install -r requirements.txt   # incluye tvDatafeed desde GitHub
pytest -v
uvicorn analytics:app --reload --app-dir api --port 8000
```

Abrir `http://localhost:8000/index.html`.

## Deploy en Vercel (plan gratuito)

1. Crear proyecto importando esta carpeta.
2. Framework: Other; Build command vacío; Output directory `public`.
3. El runtime instala `tvDatafeed` directamente desde GitHub (ya declarado en `requirements.txt`).
4. Las rutas `/api/analytics/*` se resuelven a la función `api/analytics.py` mediante el rewrite de `vercel.json`.
5. Verificación post-deploy: `GET /api/analytics/macro?pais=pe`, `GET /api/analytics/sectorial?periodo=1y` y `POST /api/analytics/optimize`.

## Módulos

- Macro: BCRP (Perú), Yahoo (EEUU y metales).
- Sectorial: ETFs + fundamentales (yfinance con fallback Finviz).
- Portafolio: Markowitz, Black-Litterman y backtesting con precios de TradingView (`tvDatafeed`).
