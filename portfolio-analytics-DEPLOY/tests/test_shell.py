from pathlib import Path


def test_html_referencia_recursos():
    h = Path("public/index.html").read_text(encoding="utf-8")
    for token in ["styles.css", "plotly.min.js", "app.js"]:
        assert token in h


def test_html_tiene_tres_modulos():
    h = Path("public/index.html").read_text(encoding="utf-8")
    for token in ["modulo-macro", "modulo-sectorial", "modulo-portafolio"]:
        assert f'id="{token}"' in h
