# -*- coding: utf-8 -*-
"""PDF de los informes largos directamente desde su borrador .md, con Microsoft Edge (sin Word).

    python pdf_informe.py            # genera los 6
    python pdf_informe.py firewalls  # genera uno (parte del nombre del borrador)
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf
from markdown_it import MarkdownIt

from formato_informe import AQUI, LOGO, formulas

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PIE = "Sebastian Arce Bracamonte (2019062986) — "
CASOS = [
    ("alta_disponibilidad", "Laboratorio_10_Alta_Disponibilidad_Arce", "Alta Disponibilidad"),
    ("zabbix", "Laboratorio_NOC_Zabbix_Arce", "NOC con Zabbix"),
    ("firewalls", "Laboratorio_11_Firewalls_Arce", "Firewalls"),
    ("lab13_14_certificados", "Laboratorios_13_14_Certificados_Digitales_Arce", "Certificados Digitales"),
    ("ingenieria_inversa", "Laboratorio_Ingenieria_Inversa_Arce", "Ingeniería Inversa"),
    ("drp", "Laboratorio_DRP_Kuntur_Arce", "DRP"),
    ("plan_seguridad", "Laboratorio_SO17_Plan_Seguridad_ISTI_Arce", "Plan de Seguridad"),
]

CSS = """
@page { size: A4; margin: 2.5cm 2.5cm 2.2cm 2.5cm;
        @bottom-center { content: "%(pie)s  |  Página " counter(page); font: 8pt Arial; color: #000; } }
@page :first { @bottom-center { content: none; } }
html { font-family: Arial, sans-serif; font-size: 12pt; color: #000; }
body { margin: 0; line-height: 1.72; overflow-wrap: break-word; }
p, li { text-align: justify; orphans: 2; widows: 2; }
p { margin: 0 0 8pt; } ul, ol { margin: 0 0 8pt; padding-left: 22pt; } li { margin-bottom: 2pt; }
h2 { break-before: page; text-align: center; font-size: 16pt; border-bottom: 1.5pt solid #000;
     padding-bottom: 6pt; margin: 0 0 14pt; line-height: 1.4; }
h3 { font-size: 14pt; margin: 16pt 0 8pt; } h4 { font-size: 12pt; margin: 12pt 0 6pt; }
h5 { font-size: 12pt; font-style: italic; margin: 10pt 0 6pt; }
h2, h3, h4, h5 { break-after: avoid; }
table { border-collapse: collapse; width: 100%%; margin: 4pt 0 14pt; font-size: 9.5pt; line-height: 1.32; }
th, td { border: 0.7pt solid #000; padding: 3pt 5pt; vertical-align: top; text-align: left; overflow-wrap: break-word; }
th { background: #d9d9d9; }
@page apaisada { size: A4 landscape; }
.t12 { page: apaisada; font-size: 7pt; line-height: 1.2; } .t12 th, .t12 td { padding: 1.5pt 2pt; }
.t6 { font-size: 8.5pt; } .t8 { font-size: 7pt; line-height: 1.2; }
.t6 th, .t6 td { padding: 2pt 3pt; } .t8 th, .t8 td { padding: 1.5pt 2pt; overflow-wrap: anywhere; } thead { display: table-header-group; } tr { break-inside: avoid; }
code { font-family: Consolas, monospace; font-size: 0.92em; overflow-wrap: anywhere; }
td code, th code { overflow-wrap: anywhere; }
pre { background: #f0f0f0; padding: 6pt 8pt; font-size: 8.5pt; line-height: 1.2; white-space: pre-wrap;
      overflow-wrap: anywhere; margin: 0 0 10pt; }
pre code { font-size: 1em; }
figure { margin: 6pt 0 12pt; text-align: center; break-inside: avoid; }
figure img { max-width: 100%%; max-height: 17cm; }
figcaption { font-size: 10pt; font-style: italic; margin-top: 4pt; }
blockquote { margin: 0 0 8pt 1cm; font-style: italic; }
.portada { text-align: center; break-after: page; } .portada img { height: 4.5cm; }
.portada p { text-align: center; margin: 0 0 4pt; }
.titulo-indice { text-align: center; font-weight: bold; font-size: 15pt; }
.indice a { display: flex; align-items: baseline; color: #000; text-decoration: none; font-size: 11pt; line-height: 1.35; }
.indice a span.t { flex: 0 1 auto; } .indice a span.r { flex: 1; border-bottom: 1px dotted #000; margin: 0 4pt; min-width: 12pt; }
.indice a span.n { flex: 0 0 22pt; text-align: right; }
.indice a.n2 { font-weight: bold; margin-top: 5pt; } .indice a.n3 { padding-left: 0.6cm; }
"""


def portada(lineas):
    salida = ['<div class="portada"><img src="%s">' % Path(LOGO).as_uri()]
    for linea in (x.strip() for x in lineas):
        if not linea:
            continue
        mayus = linea.upper()
        titulo = linea[0] in '"“'
        tam = 18 if titulo else 16 if mayus.startswith("UNIVERSIDAD") else 12
        negrita = titulo or mayus.startswith(("UNIVERSIDAD", "FACULTAD", "ESCUELA", "LABORATORIO"))
        antes = 22 if titulo or mayus.startswith(("LABORATORIO", "CURSO", "AUTOR", "ESTUDIANTE", "TACNA")) else 0
        salida.append('<p style="font-size:%dpt;margin-top:%dpt;font-weight:%s">%s</p>'
                      % (tam, antes, "bold" if negrita else "normal", html.escape(linea.strip('"“”').replace("**", ""))))
    return "".join(salida) + "</div>"


def cortes(documento):
    """Permite partir cadenas muy largas; si algo no cabe, Edge encoge TODAS las paginas.
    No se toca el codigo (pre/code): alli ya parte overflow-wrap, y el salto invisible sale como cuadrito."""
    def palabra(m):
        return re.sub(r"([/._:,;=|-])(?=[^;&]{4})", r"\1<wbr>", m.group(0))
    salida, en_codigo = [], 0
    for x in re.split(r"(<[^>]+>)", documento):
        if x.startswith("<"):
            if re.match(r"<(pre|code)", x):
                en_codigo += 1
            elif re.match(r"</(pre|code)>", x):
                en_codigo = max(0, en_codigo - 1)
            salida.append(x)
        elif en_codigo:
            salida.append(x)
        else:
            salida.append(re.sub(r"[^\s&;]{22,}", palabra, x))
    return "".join(salida)


def tablas_anchas(documento):
    def clase(m):
        n = m.group(0).split("</tr>")[0].count("<th")
        return m.group(0).replace("<table>", '<table class="t%d">' % (12 if n >= 12 else 8 if n >= 8 else 6), 1) if n >= 6 else m.group(0)
    return re.sub(r"(?s)<table>.*?</table>", clase, documento)


def cuerpo_html(md):
    md = re.sub(r"(?ms)^## TABLA DE CONTENIDO.*?(?=^## )", "", md)
    md = re.sub(r"(?m)^---\s*$", "", md)
    md = re.sub(r"(?m)^`\[(.*)\]`\s*$", r"*\1*", md)  # notas de figura: cursiva, no codigo
    partes = re.split(r"(?ms)(^[ \t]*```.*?^[ \t]*```[ \t]*$)", md)  # no tocar los bloques de codigo
    md = "".join(p if i % 2 else formulas(p) for i, p in enumerate(partes))
    motor = MarkdownIt("commonmark", {"html": False, "breaks": True}).enable("table")
    out = motor.render(md).replace("&lt;br&gt;", "<br>").replace("&lt;br/&gt;", "<br>")

    def figura(m):
        ruta = Path(AQUI, html.unescape(m.group(1)).replace("%20", " "))
        if not ruta.exists():
            raise SystemExit("Falta la imagen: %s" % ruta)
        return '<figure><img src="%s"><figcaption>%s</figcaption></figure>' % (ruta.as_uri(), m.group(2))

    out = re.sub(r'<p><img src="([^"]*)" alt="([^"]*)" ?/?></p>', figura, out)

    entradas = []

    def anclar(m):
        ident = "s%d" % len(entradas)
        entradas.append((int(m.group(1)), ident, re.sub(r"<[^>]+>", "", m.group(2))))
        return '<h%s id="%s">%s</h%s>' % (m.group(1), ident, m.group(2), m.group(1))

    out = re.sub(r"<h([23])>(.*?)</h\1>", anclar, out)
    return out, entradas


def indice(entradas, paginas):
    filas = ['<p class="titulo-indice">TABLA DE CONTENIDO</p><div class="indice">']
    for nivel, ident, texto in entradas:
        filas.append('<a class="n%d" href="#%s"><span class="t">%s</span><span class="r"></span><span class="n">%s</span></a>'
                     % (nivel, ident, texto, paginas.get(ident, "000")))
    return "".join(filas) + "</div>"


def edge(documento, destino, trabajo):
    fuente = Path(trabajo, "informe.html")
    fuente.write_text(documento, encoding="utf-8")
    if os.path.exists(destino):
        os.remove(destino)
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    "--user-data-dir=" + os.path.join(trabajo, "perfil"), "--print-to-pdf=" + destino, fuente.as_uri()],
                   check=True, timeout=600, capture_output=True)
    if not os.path.exists(destino):
        raise SystemExit("Edge no genero " + destino)


def generar(borrador, nombre, corto, md=None, salida=None):
    """md y salida permiten generar un informe que vive fuera de esta carpeta."""
    texto = open(md or os.path.join(AQUI, "borradores", borrador + "_borrador_v2.md"), encoding="utf-8").read()
    cab, md = texto.replace("​", "").split("FIN PORTADA", 1)
    cuerpo, entradas = cuerpo_html(md)
    cuerpo = tablas_anchas(cortes(cuerpo))
    base = '<!doctype html><html lang="es"><head><meta charset="utf-8"><style>%s</style></head><body>%s' % (
        CSS % {"pie": PIE + corto}, portada(cab.split("PORTADA", 1)[1].split("\n")))
    trabajo = tempfile.mkdtemp(prefix="pdf_informe_")
    try:
        provisional = os.path.join(trabajo, "uno.pdf")
        edge(base + indice(entradas, {}) + cuerpo + "</body></html>", provisional, trabajo)
        with pymupdf.open(provisional) as d:  # segunda pasada: numeros reales del indice
            destinos = d.resolve_names()
            paginas = {i: destinos[i]["page"] + 1 for _, i, _ in entradas if i in destinos}
        final = salida or os.path.join(AQUI, "entregables", nombre + ".pdf")
        if not salida and os.path.exists(final):
            os.makedirs(os.path.join(AQUI, "entregables", "anteriores"), exist_ok=True)
            respaldo = os.path.join(AQUI, "entregables", "anteriores", nombre + "_previo.pdf")
            if not os.path.exists(respaldo):
                shutil.move(final, respaldo)
        edge(base + indice(entradas, paginas) + cuerpo + "</body></html>", final, trabajo)
        with pymupdf.open(final) as d:
            print("OK %s: %d paginas, indice %d/%d" % (nombre, d.page_count, len(paginas), len(entradas)), flush=True)
    finally:
        shutil.rmtree(trabajo, ignore_errors=True)


if __name__ == "__main__":
    for caso in CASOS:
        if len(sys.argv) < 2 or sys.argv[1] in caso[0]:
            generar(*caso)
