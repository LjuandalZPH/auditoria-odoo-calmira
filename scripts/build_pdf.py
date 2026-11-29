"""Combina los documentos Markdown de docs/ en un único PDF con portada e índice.

Uso: python scripts/build_pdf.py
Genera: docs/Complemento_Auditoria_Calmira.pdf
"""
import os
import markdown
from xhtml2pdf import pisa

BASE = os.path.join(os.path.dirname(__file__), "..")
DOCS = os.path.join(BASE, "docs")

ARCHIVOS = [
    "resumen_trabajo.md",
    "resultados_pruebas.md",
    "complemento_auditoria.md",
]

CSS = """
@page {
    size: letter;
    margin: 2.2cm 2cm 2.2cm 2cm;
    @frame footer { -pdf-frame-content: footerContent; bottom: 1cm; margin-left: 2cm; margin-right: 2cm; height: 1cm; }
}
body { font-family: Helvetica, sans-serif; font-size: 10pt; color: #2b2b2b; line-height: 1.4; }
h1 { color: #c0392b; font-size: 18pt; margin-top: 0.4cm; border-bottom: 2pt solid #c0392b; padding-bottom: 4pt; }
h2 { color: #c0392b; font-size: 14pt; margin-top: 0.5cm; }
h3 { color: #4a4a4a; font-size: 12pt; margin-top: 0.4cm; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 8.5pt; }
th { background-color: #c0392b; color: white; padding: 4pt 6pt; text-align: left; }
td { border: 0.5pt solid #ccc; padding: 4pt 6pt; vertical-align: top; }
tr:nth-child(even) td { background-color: #f7f5f2; }
code { background-color: #f0f0f0; padding: 1pt 3pt; font-family: Courier, monospace; font-size: 8.5pt; }
pre { background-color: #f0f0f0; padding: 6pt; font-family: Courier, monospace; font-size: 8pt; }
blockquote { border-left: 3pt solid #c0392b; margin: 6pt 0; padding-left: 10pt; color: #555; font-style: italic; }
a { color: #c0392b; }
hr { border: none; border-top: 0.5pt solid #ccc; margin: 10pt 0; }
.portada { text-align: center; margin-top: 6cm; }
.portada h1 { border: none; font-size: 24pt; }
.portada h3 { color: #777; font-weight: normal; }
"""

PORTADA = """
<div class="portada">
<h1>Auditoría de Control de Acceso (A.9)<br/>Calmira Distribuciones S.A.S.</h1>
<h3>Complemento técnico y documental — Laboratorio Odoo 18 + PostgreSQL</h3>
<h3>NTC-ISO-IEC 27001:2013 — Dominio A.9</h3>
<p style="margin-top:2cm; color:#999;">Universidad del Valle &mdash; Facultad de Ingeniería &mdash; Ciberseguridad &mdash; 2026</p>
</div>
<pdf:nextpage />
"""

FOOTER = """
<div id="footerContent" style="text-align:center; font-size:8pt; color:#999;">
Calmira Distribuciones S.A.S. — Complemento de auditoría A.9 — página <pdf:pagenumber/>
</div>
"""


def markdown_a_html(ruta):
    texto = open(ruta, encoding="utf-8").read()
    return markdown.markdown(texto, extensions=["tables", "fenced_code", "toc"])


def main():
    cuerpos = []
    for nombre in ARCHIVOS:
        ruta = os.path.join(DOCS, nombre)
        cuerpos.append(markdown_a_html(ruta))
        cuerpos.append('<pdf:nextpage />')

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/><style>{CSS}</style></head>
<body>
{FOOTER}
{PORTADA}
{''.join(cuerpos)}
</body></html>"""

    salida = os.path.join(DOCS, "Complemento_Auditoria_Calmira.pdf")
    with open(salida, "wb") as f:
        resultado = pisa.CreatePDF(html, dest=f)

    if resultado.err:
        print("Hubo errores generando el PDF")
        return 1
    print("PDF generado en:", os.path.abspath(salida))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
