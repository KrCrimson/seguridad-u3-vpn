#!/usr/bin/env python3
"""Genera figuras, informe, artículo IMRD, manuales, anexo de evidencias, presentación y página de evidencias.

Uso (desde la raíz del repositorio):  python herramientas/generar_documentos.py
PDF y Word usan el formato de los informes del curso (herramientas/formato). El PDF se hace con Microsoft Edge.
Requiere: python-docx, python-pptx, matplotlib, pymupdf, markdown-it-py.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "formato"))

import formato_informe  # noqa: E402
import pdf_informe  # noqa: E402
from docx import Document  # noqa: E402
from docx.opc.constants import RELATIONSHIP_TYPE  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

import base as b  # noqa: E402
import evidencias  # noqa: E402
import figuras  # noqa: E402
import presentacion  # noqa: E402
import textos  # noqa: E402

SAL = b.RAIZ / "documentos" / "u3"
PIE = "Arce y Flores  ·  Evidencias: krcrimson.github.io/seguridad-u3-vpn/evidencias"
URL = re.compile(r"(https?://[^\s<>()|]+[^\s<>()|.,;])")


def enlazar(ruta):
    """Convierte en hipervínculos reales las direcciones escritas en el Word."""
    d = Document(ruta)
    parrafos = list(d.paragraphs) + [p for t in d.tables for f in t.rows for c in f.cells for p in c.paragraphs]
    for p in parrafos:
        for run in list(p.runs):
            if "http" not in run.text:
                continue
            anterior = run._r
            for i, trozo in enumerate(URL.split(run.text)):
                if not trozo:
                    continue
                r = OxmlElement("w:r")
                if run._r.rPr is not None:
                    r.append(type(run._r.rPr)(run._r.rPr) if False else __import__("copy").deepcopy(run._r.rPr))
                texto = OxmlElement("w:t")
                texto.set(qn("xml:space"), "preserve")
                texto.text = trozo
                r.append(texto)
                nuevo = r
                if i % 2:
                    nuevo = OxmlElement("w:hyperlink")
                    nuevo.set(qn("r:id"), p.part.relate_to(trozo, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
                    nuevo.append(r)
                anterior.addnext(nuevo)
                anterior = nuevo
            run._r.getparent().remove(run._r)
    d.save(ruta)


def documento(nombre, md):
    fuente = SAL / "fuentes" / f"{nombre}.md"
    fuente.write_text(md, encoding="utf-8")
    pdf_informe.generar(None, nombre, "", md=str(fuente), salida=str(SAL / f"{nombre}.pdf"))
    # Word: sin la sintaxis de enlaces de markdown
    plano = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", lambda m: m[2] if m[1] == m[2] else f"{m[1]} ({m[2]})", md)
    plano = re.sub(r"<(https?://[^>]+)>", r"\1", plano)
    temporal = SAL / "fuentes" / f"{nombre}.word.md"
    temporal.write_text(plano, encoding="utf-8")
    formato_informe.construir(str(temporal), str(SAL / f"{nombre}.docx"), PIE)
    temporal.unlink()
    enlazar(SAL / f"{nombre}.docx")


if __name__ == "__main__":
    (SAL / "fuentes").mkdir(parents=True, exist_ok=True)
    logo = str(Path(__file__).resolve().parent / "formato" / "logo_upt.png")
    formato_informe.LOGO = pdf_informe.LOGO = logo
    pdf_informe.PIE = PIE
    figuras.todas()
    documento("Informe_U3", textos.informe())
    documento("Articulo_IMRD", textos.imrd())
    documento("Manual_Despliegue", textos.manual_despliegue())
    documento("Manual_Usuario", textos.manual_usuario())
    documento("Anexo_Evidencias", evidencias.documento())
    evidencias.pagina()
    presentacion.generar(SAL / "Presentacion_U3.pptx")
    print("listo:", SAL)
