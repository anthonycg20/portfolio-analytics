"use strict";

const API = "/api/analytics";
const STORAGE_KEY = "atlas_activos";

const DEFAULTS = [
  { simbolo: "AAPL", exchange: "NASDAQ", sector: "Tecnología" },
  { simbolo: "XOM", exchange: "NYSE", sector: "Energía" },
  { simbolo: "GC1!", exchange: "COMEX", sector: "Materias Primas" },
];

const PLOTLY_FONT = { family: "IBM Plex Mono, monospace", color: "#8B98A9", size: 11 };
const GRID_COLOR = "#1E2733";
const COLORS = ["#D4A72C", "#2b5c8f", "#2e8b57", "#B87333", "#4b5284", "#4682b4"];

function baseLayout(extra = {}) {
  return Object.assign({
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: PLOTLY_FONT,
    margin: { t: 30, r: 16, b: 40, l: 50 },
    xaxis: { gridcolor: GRID_COLOR, zerolinecolor: GRID_COLOR, showgrid: true },
    yaxis: { gridcolor: GRID_COLOR, zerolinecolor: GRID_COLOR, showgrid: true },
    legend: { orientation: "h", y: 1.12, x: 0 },
    hovermode: "x unified",
  }, extra);
}

async function apiGet(path) {
  const resp = await fetch(API + path);
  const data = await resp.json();
  if (data && data.error) throw new Error(data.error);
  return data;
}

async function apiPost(path, body) {
  const resp = await fetch(API + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await resp.json();
  if (data && data.error) throw new Error(data.error);
  return data;
}

function renderChart(divId, traces, layout) {
  Plotly.newPlot(divId, traces, baseLayout(layout), { responsive: true, displaylogo: false });
}

function setEstado(texto, esError = false) {
  const el = document.getElementById("estado");
  el.textContent = texto;
  el.className = "estado" + (esError ? " error" : "");
}

function fmtPct(v, signo = true) {
  const n = Number(v || 0);
  return (signo && n > 0 ? "+" : "") + n.toFixed(2) + "%";
}

function kpi(label, valor, clase = "") {
  return '<div class="kpi"><div class="k-label">' + label +
    '</div><div class="k-value mono ' + clase + '">' + valor + "</div></div>";
}

function cargarActivos() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : DEFAULTS.slice();
  } catch (e) {
    return DEFAULTS.slice();
  }
}

function guardarActivos(lista) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(lista));
}

function renderListaActivos() {
  const lista = cargarActivos();
  const ul = document.getElementById("lista-activos");
  ul.innerHTML = "";
  lista.forEach((a, i) => {
    const li = document.createElement("li");
    li.innerHTML = "<span>" + a.simbolo + " / " + a.exchange + "</span>";
    const btn = document.createElement("button");
    btn.textContent = "×";
    btn.title = "Quitar";
    btn.onclick = () => {
      const actual = cargarActivos();
      actual.splice(i, 1);
      guardarActivos(actual);
      renderListaActivos();
    };
    li.appendChild(btn);
    ul.appendChild(li);
  });
}

function initTabs() {
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      document.querySelectorAll(".modulo").forEach((m) => m.classList.remove("active"));
      tab.classList.add("active");
      document.getElementById("modulo-" + tab.dataset.modulo).classList.add("active");
      cargarModulo(tab.dataset.modulo);
    });
  });
}

function initControles() {
  document.getElementById("agregar").onclick = () => {
    const simbolo = document.getElementById("simbolo").value.trim().toUpperCase();
    const exchange = document.getElementById("exchange").value.trim().toUpperCase();
    const sector = document.getElementById("sector").value.trim();
    if (!simbolo || !exchange || !sector) {
      setEstado("COMPLETA LOS 3 CAMPOS", true);
      return;
    }
    const actual = cargarActivos();
    if (!actual.some((a) => a.simbolo === simbolo && a.exchange === exchange)) {
      actual.push({ simbolo, exchange, sector });
      guardarActivos(actual);
    }
    renderListaActivos();
    setEstado("");
  };

  document.getElementById("borrar").onclick = () => {
    guardarActivos([]);
    renderListaActivos();
  };

  document.getElementById("pais").onchange = () => initMacro();
  document.getElementById("periodo").onchange = () => {
    const active = document.querySelector(".tab.active").dataset.modulo;
    cargarModulo(active);
  };
  document.getElementById("calcular").onclick = () => {
    const active = document.querySelector(".tab.active").dataset.modulo;
    cargarModulo(active);
  };
}

function cargarModulo(modulo) {
  if (modulo === "macro") return initMacro();
  if (modulo === "sectorial") return initSectorial();
  return initPortafolio();
}

async function initMacro() {
  const pais = document.getElementById("pais").value;
  setEstado("CARGANDO…");
  try {
    const data = await apiGet("/macro?pais=" + encodeURIComponent(pais));
    const kpis = data.series.slice(0, 5).map((s) => {
      const v = s.valores.length ? s.valores[s.valores.length - 1] : 0;
      return kpi(s.nombre, Number(v).toFixed(2));
    }).join("");
    document.getElementById("kpi-macro").innerHTML = kpis || "<div class='kpi'>SIN DATOS</div>";

    const cont = document.getElementById("charts-macro");
    cont.innerHTML = "";
    data.series.forEach((s, i) => {
      const div = document.createElement("div");
      div.className = "chart-box";
      div.innerHTML = '<div class="chart" id="chart-macro-' + i + '"></div>';
      cont.appendChild(div);
      renderChart("chart-macro-" + i, [{
        type: "scatter", mode: "lines", x: s.fechas, y: s.valores,
        line: { color: COLORS[i % COLORS.length], width: 1.5 }, name: s.nombre,
      }], { title: { text: s.nombre, font: { size: 12 } }, showlegend: false });
    });
    setEstado("");
  } catch (e) {
    setEstado("SIN DATOS · " + e.message, true);
  }
}

async function initSectorial() {
  const periodo = document.getElementById("periodo").value;
  setEstado("CARGANDO…");
  try {
    const data = await apiGet("/sectorial?periodo=" + encodeURIComponent(periodo));
    const rend = data.rendimientos || [];
    document.getElementById("kpi-sectorial").innerHTML =
      kpi("SECTORES", String(rend.length)) +
      kpi("LIDER", rend.length ? rend[0].sector : "-") +
      kpi("FUENTE", data.source || "-");

    renderChart("chart-sectorial", [{
      type: "bar", orientation: "h",
      x: rend.map((r) => r.rendimiento),
      y: rend.map((r) => r.sector),
      marker: { color: rend.map((r) => r.rendimiento >= 0 ? "#2E7D5B" : "#B3483C") },
      text: rend.map((r) => fmtPct(r.rendimiento, true)),
      textposition: "outside",
    }], { title: { text: "RENDIMIENTO SECTORIAL", font: { size: 12 } }, showlegend: false, margin: { l: 160, r: 40, t: 30, b: 40 } });

    const tabla = document.getElementById("tabla-fundamentales");
    const filas = data.fundamentales || [];
    const columnas = ["Sector", "Ticker", "P/E", "Fwd P/E", "PEG", "P/S", "P/B", "Dividend Yield (%)", "Short Float (%)"];
    let html = "<thead><tr>" + columnas.map((c) => "<th>" + c + "</th>").join("") + "</tr></thead><tbody>";
    filas.forEach((f) => {
      html += "<tr>" + columnas.map((c) => {
        const v = f[c];
        const esNum = typeof v === "number";
        return "<td class='" + (esNum ? "num" : "") + "'>" +
          (esNum ? Number(v).toFixed(2) : (v === null || v === undefined ? "-" : v)) + "</td>";
      }).join("") + "</tr>";
    });
    tabla.innerHTML = html + "</tbody>";
    setEstado("");
  } catch (e) {
    setEstado("SIN DATOS · " + e.message, true);
  }
}

async function initPortafolio() {
  const activos = cargarActivos();
  if (activos.length < 2) {
    setEstado("AGREGA AL MENOS 2 ACTIVOS", true);
    return;
  }
  setEstado("CARGANDO…");
  const body = {
    activos,
    restricciones: { minActivo: 0.01, minSectores: {} },
    parametros: {
      rf: 0.045,
      benchmark: "S&P 500 (SPY)",
      inicio: (() => { const d = new Date(); d.setFullYear(d.getFullYear() - 4); return d.toISOString().slice(0, 10); })(),
      fin: new Date().toISOString().slice(0, 10),
      vistasBL: Object.fromEntries(activos.map((a) => [a.simbolo + " (" + a.exchange + ")", 0.08])),
      tau: 0.05, confianza: 0.5, aversion: 2.5,
    },
  };
  try {
    const data = await apiPost("/optimize", body);
    const k = data.kpis || {};
    document.getElementById("kpi-portafolio").innerHTML =
      kpi("SHARPE", Number((k.sharpe || {})["Sharpe Ratio"] || 0).toFixed(2)) +
      kpi("CAGR", fmtPct((k.sharpe || {})["CAGR (%)"])) +
      kpi("VOL. ANUAL", fmtPct((k.sharpe || {})["Volatilidad Anual (%)"])) +
      kpi("MAX DD", fmtPct((k.sharpe || {})["Max Drawdown (%)"]));

    const nombres = data.activos || [];
    const cont = document.getElementById("charts-portafolio");
    cont.innerHTML = "";

    ["minVar", "sharpe", "maxRet"].forEach((clave, i) => {
      const div = document.createElement("div");
      div.className = "chart-box";
      div.innerHTML = '<div class="chart" id="chart-pie-' + i + '"></div>';
      cont.appendChild(div);
      const pesos = (data.optimos[clave] || {}).pesos || [];
      renderChart("chart-pie-" + i, [{
        type: "pie", labels: nombres, values: pesos, hole: 0.4,
        marker: { colors: COLORS }, textinfo: "label+percent",
      }], { title: { text: clave.toUpperCase(), font: { size: 12 } }, showlegend: false });
    });

    const series = Object.entries(data.backtest || {}).map(([clave, puntos], i) => ({
      type: "scatter", mode: "lines", name: clave,
      x: puntos.map((p) => p.fecha), y: puntos.map((p) => p.valor),
      line: { color: COLORS[i % COLORS.length], width: 1.5 },
    }));
    const divBack = document.createElement("div");
    divBack.className = "chart-box";
    divBack.innerHTML = '<div class="chart" id="chart-backtest"></div>';
    cont.appendChild(divBack);
    renderChart("chart-backtest", series, { title: { text: "CAPITAL BASE 100", font: { size: 12 } } });

    const divDd = document.createElement("div");
    divDd.className = "chart-box";
    divDd.innerHTML = '<div class="chart" id="chart-dd"></div>';
    cont.appendChild(divDd);
    renderChart("chart-dd", Object.entries(data.drawdown || {}).map(([clave, puntos], i) => ({
      type: "scatter", mode: "lines", name: clave,
      x: puntos.map((p) => p.fecha), y: puntos.map((p) => p.valor),
      line: { color: COLORS[i % COLORS.length], width: 1 },
    })), { title: { text: "DRAWDOWN", font: { size: 12 } } });

    const cols = ["Retorno Total (%)", "CAGR (%)", "Volatilidad Anual (%)", "Sharpe Ratio", "Max Drawdown (%)"];
    let html = "<thead><tr><th>ESTRATEGIA</th>" + cols.map((c) => "<th class='num'>" + c + "</th>").join("") + "</tr></thead><tbody>";
    Object.entries(k).forEach(([estr, vals]) => {
      html += "<tr><td>" + estr + "</td>" + cols.map((c) => {
        const v = Number(vals[c] || 0);
        const cls = c.includes("Retorno") || c.includes("CAGR") ? (v >= 0 ? "up" : "down") : "";
        return "<td class='num " + cls + "'>" + v.toFixed(2) + (c.includes("Sharpe") ? "" : "%") + "</td>";
      }).join("") + "</tr>";
    });
    document.getElementById("tabla-kpis").innerHTML = html + "</tbody>";

    const bl = data.blackLitterman || {};
    document.getElementById("tabla-bl").innerHTML =
      "<div class='panel-label'>BLACK-LITTERMAN · RETORNO POSTERIOR</div><table class='data-table'><thead><tr><th>ACTIVO</th><th class='num'>EQUILIBRIO</th><th class='num'>OPINION</th><th class='num'>POSTERIOR</th><th class='num'>PESO</th></tr></thead><tbody>" +
      nombres.map((n, i) => "<tr><td>" + n + "</td>" +
        "<td class='num'>" + fmtPct((bl.retornoEquilibrio || [])[i] * 100) + "</td>" +
        "<td class='num'>" + fmtPct((bl.opinion || [])[i] * 100) + "</td>" +
        "<td class='num'>" + fmtPct((bl.retornoPosterior || [])[i] * 100) + "</td>" +
        "<td class='num'>" + fmtPct(((data.optimos.blackLitterman || {}).pesos || [])[i] * 100) + "</td></tr>").join("") +
      "</tbody></table>";
    setEstado("");
  } catch (e) {
    setEstado("SIN DATOS · " + e.message, true);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initTabs();
  initControles();
  renderListaActivos();
  initMacro();
});
