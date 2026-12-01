"use strict";

const API = "/api/analytics";
const STORAGE_KEY = "atlas_activos";

const DEFAULTS = [
  { simbolo: "AAPL", exchange: "NASDAQ", sector: "Tecnología" },
  { simbolo: "XOM", exchange: "NYSE", sector: "Energía" },
  { simbolo: "GC1!", exchange: "COMEX", sector: "Materias Primas" },
];

const FONT = { family: "IBM Plex Mono, ui-monospace, monospace", color: "#8B98A9", size: 10.5 };
const GRID = "#1E2733";
const AXIS = "#2A3644";
const PALETTE = ["#D4A72C", "#5B7FA6", "#3E9E6E", "#B87333", "#7A6FA8", "#2F7E7E"];
const UP = "#3E9E6E";
const DOWN = "#C4564A";

/* ---------------- utilidades ---------------- */

function $(id) {
  return document.getElementById(id);
}

function num(v) {
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

function fmtNum(v, dec = 2) {
  const n = num(v);
  return n === null ? "—" : n.toFixed(dec);
}

function fmtPct(v, signo = true) {
  const n = num(v);
  if (n === null) return "—";
  return (signo && n > 0 ? "+" : "") + n.toFixed(2) + "%";
}

function cls(v) {
  const n = num(v);
  if (n === null || n === 0) return "";
  return n > 0 ? "up" : "down";
}

function safe(v) {
  if (v === null || v === undefined || v === "" ) return "—";
  if (typeof v === "number" && !Number.isFinite(v)) return "—";
  return v;
}

function hexA(hex, alfa) {
  const n = parseInt(hex.slice(1), 16);
  return "rgba(" + ((n >> 16) & 255) + "," + ((n >> 8) & 255) + "," + (n & 255) + "," + alfa + ")";
}

function aFechasISO(fechas) {
  return (fechas || []).map((f) => {
    const s = String(f);
    if (s.length === 7) return s + "-01";
    return s.slice(0, 10);
  });
}

function marcarActualizado() {
  const d = new Date();
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  $("ultima-actualizacion").textContent = "ACT. " + hh + ":" + mm;
}

function setEstado(texto, esError = false) {
  const el = $("estado");
  el.textContent = texto || "";
  el.className = "state" + (texto ? " on" : "") + (esError ? " error" : "");
}

/* ---------------- api ---------------- */

async function leerJson(resp) {
  const txt = await resp.text();
  try {
    return JSON.parse(txt);
  } catch (e) {
    throw new Error("HTTP " + resp.status);
  }
}

async function apiGet(path) {
  const data = await leerJson(await fetch(API + path));
  if (data && data.error) throw new Error(data.error);
  return data;
}

async function apiPost(path, body) {
  const data = await leerJson(await fetch(API + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }));
  if (data && data.error) throw new Error(data.error);
  return data;
}

/* ---------------- graficos ---------------- */

function chartHead(titulo, unidad) {
  return '<div class="chart-head"><span class="chart-title">' + titulo + "</span>" +
    (unidad ? '<span class="chart-unit">' + unidad + "</span>" : "") + "</div>";
}

function chartLayout(opts) {
  const o = opts || {};
  return {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: FONT,
    margin: o.margin || { t: 12, r: 18, b: 44, l: 54 },
    showlegend: !!o.legend,
    legend: {
      orientation: "h", y: -0.22, x: 0,
      font: { size: 9.5 }, bgcolor: "rgba(0,0,0,0)",
    },
    hovermode: "x unified",
    hoverlabel: { bgcolor: "#151B26", bordercolor: "#2A3644", font: FONT },
    xaxis: Object.assign({
      type: "date", tickformat: "%b %y", nticks: 6, automargin: true,
      showgrid: false, zeroline: false, linecolor: GRID, tickcolor: GRID,
    }, o.xaxis || {}),
    yaxis: Object.assign({
      showgrid: true, gridcolor: GRID, zeroline: false,
      linecolor: GRID, tickcolor: GRID, automargin: true,
    }, o.yaxis || {}),
  };
}

function renderChart(id, traces, opts) {
  const o = opts || {};
  const layout = chartLayout(Object.assign({}, o, {
    legend: o.legend === undefined ? traces.length > 1 : o.legend,
  }));
  Plotly.newPlot(id, traces, layout, {
    responsive: true,
    displaylogo: false,
    modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"],
  });
}

/* ---------------- kpis ---------------- */

function kpi(label, valor, nota, clase) {
  return '<div class="kpi"><div class="kpi-label">' + label + "</div>" +
    '<div class="kpi-value mono ' + (clase || "") + '">' + valor + "</div>" +
    '<div class="kpi-note">' + (nota || "") + "</div></div>";
}

function unidadMacro(nombre) {
  const n = String(nombre || "").toLowerCase();
  if (n.indexOf("inflaci") >= 0 || n.indexOf("referencia") >= 0 || n.indexOf("desempleo") >= 0) return "%";
  if (n.indexOf("oro") >= 0 || n.indexOf("plata") >= 0 || n.indexOf("cobre") >= 0) return "USD";
  return "índice";
}

/* ---------------- macro ---------------- */

async function initMacro() {
  const pais = $("pais").value;
  setEstado("CARGANDO…");
  try {
    const data = await apiGet("/macro?pais=" + encodeURIComponent(pais));
    const series = data.series || [];
    renderKpisMacro(series);

    const cont = $("charts-macro");
    cont.innerHTML = "";
    if (!series.length) {
      cont.innerHTML = '<div class="chart-box wide"><div class="empty">SIN DATOS PARA ESTA FUENTE</div></div>';
    } else {
      series.forEach((s, i) => {
        const id = "plot-macro-" + i;
        const valores = s.valores || [];
        const box = document.createElement("div");
        box.className = "chart-box";
        box.innerHTML = chartHead(s.nombre || "SERIE", unidadMacro(s.nombre)) +
          (valores.length ? '<div class="chart" id="' + id + '"></div>' : '<div class="empty">SIN DATOS</div>');
        cont.appendChild(box);
        if (!valores.length) return;
        const color = PALETTE[i % PALETTE.length];
        renderChart(id, [{
          type: "scatter",
          mode: "lines",
          name: s.nombre,
          x: aFechasISO(s.fechas),
          y: valores,
          line: { color: color, width: 1.6 },
          fill: "tozeroy",
          fillcolor: hexA(color, 0.07),
          hovertemplate: "%{y:.2f}<extra></extra>",
        }], { legend: false });
      });
    }
    marcarActualizado();
    setEstado("");
  } catch (e) {
    setEstado("SIN DATOS · " + e.message, true);
  }
}

function renderKpisMacro(series) {
  const el = $("kpi-macro");
  if (!series.length) {
    el.innerHTML = kpi("SERIES", "—", "SIN DATOS");
    return;
  }
  el.innerHTML = series.slice(0, 4).map((s) => {
    const vals = (s.valores || []).map(num).filter((v) => v !== null);
    const last = vals.length ? vals[vals.length - 1] : null;
    const prev = vals.length > 1 ? vals[vals.length - 2] : null;
    const delta = (last !== null && prev !== null && prev !== 0) ? ((last - prev) / Math.abs(prev)) * 100 : null;
    return kpi(
      s.nombre || "SERIE",
      fmtNum(last),
      delta === null ? "—" : fmtPct(delta) + " vs. anterior",
      cls(delta)
    );
  }).join("");
}

/* ---------------- sectorial ---------------- */

async function initSectorial() {
  const periodo = $("periodo").value;
  setEstado("CARGANDO…");
  try {
    const data = await apiGet("/sectorial?periodo=" + encodeURIComponent(periodo));
    const rend = (data.rendimientos || []).slice().sort((a, b) => num(a.rendimiento) - num(b.rendimiento));
    const lider = rend.length ? rend[rend.length - 1].sector : null;

    $("kpi-sectorial").innerHTML =
      kpi("SECTORES", String(rend.length), "ETF sectoriales SPDR") +
      kpi("LÍDER", safe(lider), "mejor rendimiento del período") +
      kpi("FUENTE", safe(data.source || "—").toString().toUpperCase(), "fundamentales");

    const box = $("chart-sectorial");
    box.innerHTML = chartHead("RENDIMIENTO SECTORIAL · " + periodo.toUpperCase(), "%") +
      (rend.length ? '<div class="chart tall" id="plot-sectorial"></div>' : '<div class="empty">SIN DATOS</div>');

    if (rend.length) {
      const valores = rend.map((r) => num(r.rendimiento) || 0);
      const minimo = Math.min.apply(null, valores.concat([0]));
      const maximo = Math.max.apply(null, valores.concat([0]));
      const margen = (maximo - minimo) * 0.12 || 1;
      const estrecho = box.clientWidth < 560;
      const cortos = {
        "Consumo Discrecional": "C. Discrecional",
        "Materiales Básicos": "Mat. Básicos",
        "Servicios Públicos": "Serv. Públicos",
        "Consumo Masivo": "C. Masivo",
        "Comunicación": "Comunicación",
      };
      const etiquetas = rend.map((r) => (estrecho && cortos[r.sector]) ? cortos[r.sector] : r.sector);
      renderChart("plot-sectorial", [{
        type: "bar",
        orientation: "h",
        x: valores,
        y: etiquetas,
        marker: { color: valores.map((v) => (v >= 0 ? UP : DOWN)) },
        text: rend.map((r) => fmtPct(r.rendimiento)),
        textposition: "outside",
        textfont: { family: "IBM Plex Mono, monospace", size: estrecho ? 9 : 10, color: "#8B98A9" },
        cliponaxis: false,
        hovertemplate: "%{y}: %{x:.2f}%<extra></extra>",
      }], {
        legend: false,
        margin: { t: 16, r: 60, b: 40, l: estrecho ? 92 : 8 },
        xaxis: {
          type: "linear", showgrid: true, gridcolor: GRID, zeroline: true,
          zerolinecolor: AXIS, ticksuffix: "%", nticks: 6,
          range: [minimo - margen, maximo + margen],
        },
        yaxis: { showgrid: false, automargin: true },
      });
    }

    renderTablaFundamentales(data.fundamentales || []);
    marcarActualizado();
    setEstado("");
  } catch (e) {
    setEstado("SIN DATOS · " + e.message, true);
  }
}

function renderTablaFundamentales(filas) {
  const cols = ["Sector", "Ticker", "P/E", "Fwd P/E", "PEG", "P/S", "P/B", "Dividend Yield (%)", "Short Float (%)"];
  let html = "<thead><tr>" + cols.map((c) => "<th>" + c + "</th>").join("") + "</tr></thead><tbody>";
  if (!filas.length) {
    html += '<tr><td colspan="' + cols.length + '" class="nulo">SIN DATOS</td></tr>';
  }
  filas.forEach((f) => {
    html += "<tr>";
    cols.forEach((c, idx) => {
      const v = f[c];
      if (idx === 0) {
        html += "<td>" + safe(v) + "</td>";
      } else if (idx === 1) {
        html += '<td class="ticker">' + safe(v) + "</td>";
      } else if (typeof v === "number" && Number.isFinite(v)) {
        html += "<td>" + v.toFixed(2) + "</td>";
      } else {
        html += '<td><span class="nulo">' + "—" + "</span></td>";
      }
    });
    html += "</tr>";
  });
  $("tabla-fundamentales").innerHTML = html + "</tbody>";
}

/* ---------------- portafolio ---------------- */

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

function actualizarResumen() {
  const n = cargarActivos().length;
  $("resumen-universo").textContent = n + (n === 1 ? " ACTIVO" : " ACTIVOS");
}

function renderListaActivos() {
  const lista = cargarActivos();
  const ul = $("lista-activos");
  ul.innerHTML = "";
  if (!lista.length) {
    const li = document.createElement("li");
    li.className = "vacio";
    li.textContent = "sin activos";
    ul.appendChild(li);
    actualizarResumen();
    return;
  }
  lista.forEach((a, i) => {
    const li = document.createElement("li");
    const span = document.createElement("span");
    span.textContent = a.simbolo;
    const em = document.createElement("em");
    em.textContent = a.exchange;
    span.appendChild(em);
    const btn = document.createElement("button");
    btn.textContent = "×";
    btn.title = "Quitar " + a.simbolo;
    btn.setAttribute("aria-label", "Quitar " + a.simbolo);
    btn.onclick = () => {
      const actual = cargarActivos();
      actual.splice(i, 1);
      guardarActivos(actual);
      renderListaActivos();
    };
    li.appendChild(span);
    li.appendChild(btn);
    ul.appendChild(li);
  });
  actualizarResumen();
}

function construirBody(activos) {
  const fin = new Date();
  const inicio = new Date();
  inicio.setFullYear(inicio.getFullYear() - 4);
  return {
    activos: activos,
    restricciones: { minActivo: 0.01, minSectores: {} },
    parametros: {
      rf: 0.045,
      benchmark: "S&P 500 (SPY)",
      inicio: inicio.toISOString().slice(0, 10),
      fin: fin.toISOString().slice(0, 10),
      vistasBL: Object.fromEntries(activos.map((a) => [a.simbolo + " (" + a.exchange + ")", 0.08])),
      tau: 0.05,
      confianza: 0.5,
      aversion: 2.5,
    },
  };
}

async function initPortafolio() {
  const activos = cargarActivos();
  actualizarResumen();
  if (activos.length < 2) {
    setEstado("AGREGA AL MENOS 2 ACTIVOS", true);
    return;
  }
  const boton = $("calcular");
  boton.disabled = true;
  setEstado("CALCULANDO…");
  try {
    const data = await apiPost("/optimize", construirBody(activos));
    renderKpisPortafolio(data);
    renderChartsPortafolio(data);
    renderTablaKpis(data);
    renderBL(data);
    marcarActualizado();
    setEstado("");
  } catch (e) {
    setEstado("SIN DATOS · " + e.message, true);
  } finally {
    boton.disabled = false;
  }
}

function renderKpisPortafolio(data) {
  const k = ((data.kpis || {}).sharpe) || {};
  $("kpi-portafolio").innerHTML =
    kpi("SHARPE", fmtNum(k["Sharpe Ratio"]), "estrategia máximo Sharpe") +
    kpi("CAGR", fmtPct(k["CAGR (%)"]), "anualizado", cls(k["CAGR (%)"])) +
    kpi("VOL. ANUAL", fmtPct(k["Volatilidad Anual (%)"], false), "desviación anualizada") +
    kpi("MAX DD", fmtPct(k["Max Drawdown (%)"], false), "peor caída desde máximo");
}

function weightBars(optimos, activos) {
  const estrategias = [
    ["minVar", "MIN VAR"],
    ["sharpe", "MAX SHARPE"],
    ["maxRet", "MAX RET"],
  ];
  let html = '<div class="weights">';
  estrategias.forEach(([clave, etiqueta]) => {
    const pesos = ((optimos || {})[clave] || {}).pesos || [];
    const total = pesos.reduce((a, b) => a + (num(b) || 0), 0) || 1;
    html += '<div class="wrow"><span class="wlabel">' + etiqueta + '</span><div class="wbar">';
    activos.forEach((nombre, i) => {
      const p = ((num(pesos[i]) || 0) / total) * 100;
      if (p <= 0) return;
      const color = PALETTE[i % PALETTE.length];
      html += '<span class="wseg" style="width:' + p.toFixed(2) + "%;background:" + color +
        '" title="' + nombre + " · " + p.toFixed(2) + '%">' + (p >= 8 ? p.toFixed(0) + "%" : "") + "</span>";
    });
    html += "</div></div>";
  });
  html += "</div>";
  html += '<div class="wlegend">' + activos.map((n, i) =>
    '<span><i style="background:' + PALETTE[i % PALETTE.length] + '"></i>' + n + "</span>").join("") + "</div>";
  return html;
}

function renderChartsPortafolio(data) {
  const activos = data.activos || [];
  const cont = $("charts-portafolio");
  cont.innerHTML = "";

  const pesos = document.createElement("div");
  pesos.className = "chart-box wide";
  pesos.innerHTML = chartHead("PESOS POR ESTRATEGIA", "% del capital") +
    weightBars(data.optimos || {}, activos);
  cont.appendChild(pesos);

  const equity = document.createElement("div");
  equity.className = "chart-box";
  equity.innerHTML = chartHead("CAPITAL BASE 100", "índice") + '<div class="chart tall" id="plot-equity"></div>';
  cont.appendChild(equity);

  const dd = document.createElement("div");
  dd.className = "chart-box";
  dd.innerHTML = chartHead("DRAWDOWN", "%") + '<div class="chart tall" id="plot-drawdown"></div>';
  cont.appendChild(dd);

  const series = Object.entries(data.backtest || {}).map(([clave, puntos], i) => ({
    type: "scatter",
    mode: "lines",
    name: clave,
    x: (puntos || []).map((p) => String(p.fecha).slice(0, 10)),
    y: (puntos || []).map((p) => p.valor),
    line: { color: PALETTE[i % PALETTE.length], width: 1.5 },
    hovertemplate: "%{y:.1f}<extra>" + clave + "</extra>",
  }));
  if (series.length) {
    renderChart("plot-equity", series, { legend: true, margin: { t: 14, r: 18, b: 56, l: 52 } });
  } else {
    $("plot-equity").outerHTML = '<div class="empty">SIN DATOS</div>';
  }

  const ddSeries = Object.entries(data.drawdown || {}).map(([clave, puntos], i) => ({
    type: "scatter",
    mode: "lines",
    name: clave,
    x: (puntos || []).map((p) => String(p.fecha).slice(0, 10)),
    y: (puntos || []).map((p) => p.valor),
    line: { color: PALETTE[i % PALETTE.length], width: 1.2 },
    fill: "tozeroy",
    fillcolor: hexA(PALETTE[i % PALETTE.length], 0.12),
    hovertemplate: "%{y:.2f}%<extra>" + clave + "</extra>",
  }));
  if (ddSeries.length) {
    renderChart("plot-drawdown", ddSeries, {
      legend: true,
      margin: { t: 14, r: 18, b: 56, l: 52 },
      yaxis: { ticksuffix: "%" },
    });
  } else {
    $("plot-drawdown").outerHTML = '<div class="empty">SIN DATOS</div>';
  }
}

function renderTablaKpis(data) {
  const k = data.kpis || {};
  const cols = [
    ["Retorno Total (%)", true, true],
    ["CAGR (%)", true, true],
    ["Volatilidad Anual (%)", false, false],
    ["Sharpe Ratio", null, true],
    ["Max Drawdown (%)", false, true],
  ];
  const filas = Object.entries(k);
  if (!filas.length) {
    $("tabla-kpis").innerHTML = '<tbody><tr><td class="nulo">SIN DATOS</td></tr></tbody>';
    return;
  }

  const mejores = {};
  cols.forEach(([c, , mayorEsMejor], idx) => {
    const valores = filas.map(([, v]) => num(v[c])).filter((v) => v !== null);
    if (!valores.length) return;
    mejores[idx] = mayorEsMejor ? Math.max.apply(null, valores) : Math.min.apply(null, valores);
  });

  let html = "<thead><tr><th>ESTRATEGIA</th>" +
    cols.map(([c]) => "<th>" + c.replace(" (%)", "") + "</th>").join("") + "</tr></thead><tbody>";
  filas.forEach(([estrategia, vals]) => {
    html += "<tr><td>" + estrategia + "</td>";
    cols.forEach(([c, signo], idx) => {
      const v = num(vals[c]);
      const esMejor = v !== null && mejores[idx] !== undefined && v === mejores[idx];
      const texto = v === null ? "—" : (signo === null ? v.toFixed(2) : fmtPct(v, signo));
      html += '<td class="' + (esMejor ? "best" : "") + '">' + texto + "</td>";
    });
    html += "</tr>";
  });
  $("tabla-kpis").innerHTML = html + "</tbody>";
}

function renderBL(data) {
  const bl = data.blackLitterman || {};
  const nombres = data.activos || [];
  const pesos = ((data.optimos || {}).blackLitterman || {}).pesos || [];
  const eq = bl.retornoEquilibrio || [];
  const op = bl.opinion || [];
  const post = bl.retornoPosterior || [];

  let html = '<div class="bl-head">Black-Litterman · retorno posterior</div>' +
    "<table class=\"data-table\"><thead><tr><th>ACTIVO</th><th>EQUILIBRIO</th><th>OPINIÓN</th>" +
    "<th>POSTERIOR</th><th>PESO</th></tr></thead><tbody>";

  if (!nombres.length) {
    html += '<tr><td colspan="5" class="nulo">SIN DATOS</td></tr>';
  }
  nombres.forEach((n, i) => {
    const p = num(pesos[i]) || 0;
    html += "<tr><td>" + n + "</td>" +
      "<td>" + fmtPct((num(eq[i]) || 0) * 100) + "</td>" +
      "<td>" + fmtPct((num(op[i]) || 0) * 100) + "</td>" +
      "<td>" + fmtPct((num(post[i]) || 0) * 100) + "</td>" +
      '<td>' + fmtPct(p * 100) +
      '<span class="wminibar"><i style="width:' + Math.min(100, Math.abs(p) * 100).toFixed(1) + '%"></i></span></td>' +
      "</tr>";
  });

  $("tabla-bl").innerHTML = html + "</tbody></table>";
}

/* ---------------- navegacion ---------------- */

function activarModulo(modulo) {
  document.body.dataset.modulo = modulo;
  $("bar-macro").hidden = modulo !== "macro";
  $("bar-sectorial").hidden = modulo !== "sectorial";
  $("bar-portafolio").hidden = modulo !== "portafolio";

  document.querySelectorAll(".tab").forEach((t) => {
    const activo = t.dataset.modulo === modulo;
    t.classList.toggle("active", activo);
    t.setAttribute("aria-selected", activo ? "true" : "false");
  });
  document.querySelectorAll(".modulo").forEach((m) => {
    m.classList.toggle("active", m.id === "modulo-" + modulo);
  });
  setEstado("");
  if (modulo === "macro") return initMacro();
  if (modulo === "sectorial") return initSectorial();
  return initPortafolio();
}

function initTabs() {
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => activarModulo(tab.dataset.modulo));
  });
}

function initControles() {
  $("pais").onchange = () => initMacro();
  $("actualizar-macro").onclick = () => initMacro();
  $("periodo").onchange = () => initSectorial();
  $("actualizar-sectorial").onclick = () => initSectorial();
  $("calcular").onclick = () => initPortafolio();

  $("agregar").onclick = () => {
    const simbolo = $("simbolo").value.trim().toUpperCase();
    const exchange = $("exchange").value.trim().toUpperCase();
    const sector = $("sector").value.trim();
    if (!simbolo || !exchange || !sector) {
      setEstado("COMPLETA LOS 3 CAMPOS", true);
      return;
    }
    const actual = cargarActivos();
    if (actual.some((a) => a.simbolo === simbolo && a.exchange === exchange)) {
      setEstado("EL ACTIVO YA ESTÁ EN LA LISTA", true);
      return;
    }
    actual.push({ simbolo: simbolo, exchange: exchange, sector: sector });
    guardarActivos(actual);
    $("simbolo").value = "";
    $("exchange").value = "";
    $("sector").value = "";
    renderListaActivos();
    setEstado("");
  };

  $("borrar").onclick = () => {
    guardarActivos([]);
    renderListaActivos();
    $("charts-portafolio").innerHTML = "";
    $("tabla-kpis").innerHTML = "";
    $("tabla-bl").innerHTML = "";
    $("kpi-portafolio").innerHTML = "";
    setEstado("AGREGA AL MENOS 2 ACTIVOS", true);
  };
}

document.addEventListener("DOMContentLoaded", () => {
  initTabs();
  initControles();
  renderListaActivos();
  initMacro();
});
