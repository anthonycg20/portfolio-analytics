"""FastAPI app: expuesta como `app` para Vercel Serverless."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from api.services.macro import macro
from api.services.optimizer import optimize
from api.services.sectorial import sectorial

app = FastAPI(title="ATLAS Portfolio Analytics")

@app.get("/api/analytics/macro")
def get_macro(pais: str = "pe"):
    try:
        return macro(pais)
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/analytics/sectorial")
def get_sectorial(periodo: str = "1y"):
    try:
        return sectorial(periodo)
    except Exception as e:
        return {"error": str(e)}


@app.post("/api/analytics/optimize")
async def post_optimize(request: Request):
    body = await request.json()
    try:
        return optimize(body)
    except Exception as e:
        return {"error": str(e)}


_PUBLIC = Path(__file__).resolve().parent.parent / "public"
if _PUBLIC.is_dir():
    app.mount("/", StaticFiles(directory=str(_PUBLIC), html=True), name="public")
