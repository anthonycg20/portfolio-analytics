"""Markowitz, Black-Litterman, backtesting y KPIs."""

from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from api.services.data import descargar_benchmark_tv, descargar_precios_tv

BENCHMARKS = {
    "S&P 500 (SPY)": ("SPY", "AMEX"),
    "Nasdaq 100 (QQQ)": ("QQQ", "NASDAQ"),
    "Global Equity (VT)": ("VT", "AMEX"),
    "Bitcoin (BTCUSD)": ("BTCUSD", "CRYPTO"),
}


def _calc_volatilidad(pesos, cov):
    return np.sqrt(np.dot(pesos.T, np.dot(cov, pesos)))


def _calc_neg_sharpe(pesos, ret, cov, rf):
    rend = np.sum(ret * pesos)
    vol = np.sqrt(np.dot(pesos.T, np.dot(cov, pesos)))
    return -(rend - rf) / vol if vol > 0 else 0.0


def _calc_neg_rendimiento(pesos, ret):
    return -np.sum(ret * pesos)


def _drawdown(series):
    peak = series.cummax()
    return (series - peak) / peak * 100


def _kpis(serie_base100, ret_diarios, rf):
    ret_total = serie_base100.iloc[-1] - 100
    años = len(ret_diarios) / 252 if len(ret_diarios) > 0 else 1.0
    cagr = ((serie_base100.iloc[-1] / 100) ** (1 / años) - 1) * 100
    vol_anual = ret_diarios.std() * np.sqrt(252) * 100
    ret_anual = ret_diarios.mean() * 252
    sharpe = (ret_anual - rf) / (vol_anual / 100) if vol_anual > 0 else 0
    return {
        "Retorno Total (%)": round(ret_total, 2),
        "CAGR (%)": round(cagr, 2),
        "Volatilidad Anual (%)": round(vol_anual, 2),
        "Sharpe Ratio": round(sharpe, 2),
        "Max Drawdown (%)": round(_drawdown(serie_base100).min(), 2),
    }


def optimize(body):
    activos = body["activos"]
    if len(activos) < 2:
        raise ValueError("Se necesitan al menos 2 activos")

    restricciones_cfg = body.get("restricciones", {})
    min_activo = restricciones_cfg.get("minActivo", 0.01)
    min_sectores = restricciones_cfg.get("minSectores", {})
    p = body["parametros"]
    rf = p["rf"]
    inicio, fin = p["inicio"], p["fin"]
    if date.fromisoformat(inicio) >= date.fromisoformat(fin):
        raise ValueError("inicio debe ser anterior a fin")
    tau = p["tau"]
    confianza = p["confianza"]
    aversion = p["aversion"]

    precios, nombres_validos, mapeo_sectores = descargar_precios_tv(activos, inicio, fin)
    dias_totales = (date.fromisoformat(fin) - date.fromisoformat(inicio)).days
    n_bars = max(30, min(int((dias_totales * 5) / 7) + 30, 1200))

    bench_nombre = p.get("benchmark", "S&P 500 (SPY)")
    bench_tuple = BENCHMARKS.get(bench_nombre)
    series_bench = None
    if bench_tuple:
        s = descargar_benchmark_tv(bench_tuple, n_bars)
        if s is not None:
            s = s.loc[str(inicio):str(fin)].dropna()
            if not s.empty:
                series_bench = s

    rendimientos = precios.pct_change().dropna()
    if rendimientos.empty:
        raise RuntimeError("SIN DATOS TV")

    rend_med = rendimientos.mean().values * 252
    cov = rendimientos.cov().values * 252
    n = len(nombres_validos)

    limites = tuple((min_activo, 1.0) for _ in range(n))
    restricciones = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    for sector, min_peso in min_sectores.items():
        if min_peso > 0:
            indices = [i for i, nom in enumerate(nombres_validos) if mapeo_sectores[nom] == sector]
            if indices:
                restricciones.append({
                    "type": "ineq",
                    "fun": lambda w, idx=indices, ms=min_peso: np.sum(w[idx]) - ms,
                })

    x0 = np.full(n, 1.0 / n)
    opt_minvar = minimize(_calc_volatilidad, x0, args=(cov,), method="SLSQP", bounds=limites, constraints=restricciones)
    opt_sharpe = minimize(_calc_neg_sharpe, x0, args=(rend_med, cov, rf), method="SLSQP", bounds=limites, constraints=restricciones)
    opt_maxret = minimize(_calc_neg_rendimiento, x0, args=(rend_med,), method="SLSQP", bounds=limites, constraints=restricciones)

    pesos_mercado = np.full(n, 1.0 / n)
    ret_equilibrio = aversion * cov @ pesos_mercado
    vistas = p.get("vistasBL", {})
    ret_vistos = np.array([vistas.get(nom, 0.08) for nom in nombres_validos])
    cov_vistas = tau * cov
    omega = np.diag(np.diag(cov_vistas) * (1 - confianza) / confianza)
    matriz_vistas = np.eye(n)
    ajuste = cov_vistas @ matriz_vistas.T @ np.linalg.pinv(
        matriz_vistas @ cov_vistas @ matriz_vistas.T + omega
    )
    ret_bl = ret_equilibrio + ajuste @ (ret_vistos - matriz_vistas @ ret_equilibrio)
    opt_bl = minimize(
        _calc_neg_sharpe, x0, args=(ret_bl, cov, rf),
        method="SLSQP", bounds=limites, constraints=restricciones,
    )

    def _pesos(opt):
        return [round(float(w), 6) for w in opt.x]

    optimos = {
        "minVar": {"pesos": _pesos(opt_minvar), "success": bool(opt_minvar.success)},
        "sharpe": {"pesos": _pesos(opt_sharpe), "success": bool(opt_sharpe.success)},
        "maxRet": {"pesos": _pesos(opt_maxret), "success": bool(opt_maxret.success)},
        "blackLitterman": {"pesos": _pesos(opt_bl), "success": bool(opt_bl.success)},
    }

    ret_diarios = {
        "minVar": rendimientos.dot(opt_minvar.x),
        "sharpe": rendimientos.dot(opt_sharpe.x),
        "maxRet": rendimientos.dot(opt_maxret.x),
    }
    backtest = {}
    kpis = {}
    drawdown = {}
    for clave, serie_ret in ret_diarios.items():
        capital = 100 * (1 + serie_ret).cumprod()
        backtest[clave] = [
            {"fecha": d.strftime("%Y-%m-%d"), "valor": round(float(v), 4)}
            for d, v in capital.items()
        ]
        kpis[clave] = _kpis(capital, serie_ret, rf)
        drawdown[clave] = [
            {"fecha": d.strftime("%Y-%m-%d"), "valor": round(float(v), 4)}
            for d, v in _drawdown(capital).items()
        ]

    if series_bench is not None:
        ret_bench = series_bench.pct_change().dropna()
        capital_bench = 100 * (1 + ret_bench).cumprod()
        backtest["benchmark"] = [
            {"fecha": d.strftime("%Y-%m-%d"), "valor": round(float(v), 4)}
            for d, v in capital_bench.items()
        ]
        kpis["benchmark"] = _kpis(capital_bench, ret_bench, rf)
        drawdown["benchmark"] = [
            {"fecha": d.strftime("%Y-%m-%d"), "valor": round(float(v), 4)}
            for d, v in _drawdown(capital_bench).items()
        ]

    matriz_corr = rendimientos.corr()
    correlaciones = {
        a: {b: round(float(matriz_corr.loc[a, b]), 4) for b in nombres_validos}
        for a in nombres_validos
    }

    precios_anuales = precios.resample("YE").last()
    ret_anuales = precios_anuales.pct_change().dropna() * 100
    retornos_anuales = []
    for año, fila in ret_anuales.iterrows():
        for clave, opt in [("minVar", opt_minvar), ("sharpe", opt_sharpe), ("maxRet", opt_maxret)]:
            valor = float(np.dot(fila.values, opt.x))
            retornos_anuales.append({"año": int(año.year), "estrategia": clave, "retorno": round(valor, 4)})

    return {
        "optimos": optimos,
        "backtest": backtest,
        "kpis": kpis,
        "drawdown": drawdown,
        "correlaciones": correlaciones,
        "retornosAnuales": retornos_anuales,
        "activos": nombres_validos,
        "sectores": mapeo_sectores,
        "blackLitterman": {
            "retornoEquilibrio": [round(float(x), 6) for x in ret_equilibrio],
            "opinion": [round(float(x), 6) for x in ret_vistos],
            "retornoPosterior": [round(float(x), 6) for x in ret_bl],
        },
    }
