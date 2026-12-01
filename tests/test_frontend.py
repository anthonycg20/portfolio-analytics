from pathlib import Path


def test_css_paleta_y_tipografia():
    css = Path("public/styles.css").read_text(encoding="utf-8")
    for token in ["#0A0D12", "#11161F", "#1E2733", "#D4A72C", "IBM Plex Mono", "IBM Plex Sans"]:
        assert token in css


def test_no_emojis_en_ui():
    for name in ["index.html", "app.js", "styles.css"]:
        text = Path("public", name).read_text(encoding="utf-8")
        assert "💡" not in text and "🚀" not in text and "📈" not in text


def test_app_js_formato_numeros():
    js = Path("public/app.js").read_text(encoding="utf-8")
    assert "mono" in js
    assert "toFixed" in js


def test_app_js_signo_y_lookback_calendario():
    js = Path("public/app.js").read_text(encoding="utf-8")
    assert "function fmtPct" in js
    assert "setFullYear" in js
    assert "fmtPct(k[" in js


def test_html_barras_por_modulo():
    html = Path("public/index.html").read_text(encoding="utf-8")
    assert 'id="bar-macro"' in html
    assert 'id="bar-sectorial"' in html
    assert 'id="bar-portafolio"' in html
    assert 'class="sidebar"' not in html


def test_css_tokens_y_sin_adornos():
    css = Path("public/styles.css").read_text(encoding="utf-8")
    for token in ("#0A0D12", "#D4A72C", "#3E9E6E", "#C4564A", "#5B7FA6"):
        assert token in css
    assert "box-shadow" not in css
    assert "border-radius" not in css
    assert ".chart-head" in css
    assert ".weights" in css


def test_app_js_eje_fechas_y_leyenda_inferior():
    js = Path("public/app.js").read_text(encoding="utf-8")
    assert "tickformat" in js
    assert "nticks" in js
    assert "legend" in js
    assert "y: -0.22" in js
    layout = js.split("function chartLayout")[1][:500]
    assert 'title: "' not in layout


def test_sectorial_barras_horizontales_y_nulos():
    js = Path("public/app.js").read_text(encoding="utf-8")
    assert 'orientation: "h"' in js
    assert "ticksuffix" in js
    assert '"—"' in js


def test_portafolio_sin_donuts_y_con_barras_de_peso():
    js = Path("public/app.js").read_text(encoding="utf-8")
    assert 'type: "pie"' not in js
    assert "weightBars" in js
    assert "kpi-value" in js


def test_estados_y_accesibilidad():
    js = Path("public/app.js").read_text(encoding="utf-8")
    html = Path("public/index.html").read_text(encoding="utf-8")
    assert "aria-selected" in html
    assert "disabled = true" in js
    assert "SIN DATOS" in js
