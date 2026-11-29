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
    assert "fmtPct((k.sharpe" in js
