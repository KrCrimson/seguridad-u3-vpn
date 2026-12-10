# -*- coding: utf-8 -*-
"""Formato comun para todos los informes del alumno: Arial, negro, justificado, interlineado 1.5.
Verificado contra las fuentes reales de sus PDF (Lab 3, ISO 27005, Firewalls): cuerpo "ArialMT" 12pt,
titulos "Arial-BoldMT" 12pt, color 0x000000 en todo el documento.
"""
import os
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

NEGRO = RGBColor(0x00, 0x00, 0x00)


def documento_base(ancho_cm=21, alto_cm=29.7, margen_cm=2.5):
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(ancho_cm), Cm(alto_cm)
    s.left_margin = s.right_margin = Cm(margen_cm)
    s.top_margin = s.bottom_margin = Cm(margen_cm)
    n = d.styles["Normal"]
    n.font.name = "Arial"
    n.font.size = Pt(12)
    n.font.color.rgb = NEGRO
    n.paragraph_format.space_after = Pt(6)
    n.paragraph_format.line_spacing = 1.5
    for nom, tam in (("Heading 1", 13), ("Heading 2", 12), ("Heading 3", 12), ("Heading 4", 12)):
        h = d.styles[nom]
        h.font.name = "Arial"
        h.font.size = Pt(tam)
        h.font.bold = True
        h.font.color.rgb = NEGRO
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(5)
        h.paragraph_format.line_spacing = 1.5
        h.paragraph_format.keep_with_next = True
    return d, s


def codigo(d, lineas_codigo):
    """Bloque de codigo/terminal: monoespaciado, fondo gris, sin justificar."""
    par = d.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.line_spacing = 1.15
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F0F0F0")
    pPr.append(shd)
    for idx, linea in enumerate(lineas_codigo):
        if idx > 0:
            par.add_run().add_break()
        r = par.add_run(linea if linea.strip() else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(9.5)
        r.font.color.rgb = NEGRO
    d.add_paragraph().paragraph_format.space_after = Pt(0)


def runs(par, texto, tam=None, cursiva=False, negrita_todo=False):
    """Escribe el texto en el parrafo. **as** marca negrita; *as* marca cursiva (si no choca con **)."""
    partes = re.split(r"(\*\*.+?\*\*)", texto)
    for parte in partes:
        if not parte:
            continue
        if parte.startswith("**") and parte.endswith("**"):
            sub = [(parte[2:-2], True)]
        else:
            sub = [(parte, False)]
        for txt, negrita in sub:
            for t2 in re.split(r"(\*[^*]+\*)", txt):
                if not t2:
                    continue
                it = t2.startswith("*") and t2.endswith("*") and len(t2) > 1
                t3 = t2[1:-1] if it else t2
                r = par.add_run(t3)
                r.bold = negrita or negrita_todo
                r.italic = it or cursiva
                if tam:
                    r.font.size = Pt(tam)
                r.font.color.rgb = NEGRO


def p(d, texto, centro=False, justificado=True, **kw):
    par = d.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER if centro else (WD_ALIGN_PARAGRAPH.JUSTIFY if justificado else WD_ALIGN_PARAGRAPH.LEFT)
    runs(par, texto, **kw)
    return par


def vin(d, items, tam=None):
    for it in items:
        par = d.add_paragraph(style="List Bullet")
        par.paragraph_format.space_after = Pt(2)
        par.paragraph_format.line_spacing = 1.5
        runs(par, it, tam=tam)


def sombra(celda, color):
    tcPr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def tabla(d, filas, anchos=None, tam=9.5, centrar=()):
    """`filas` incluye la cabecera como primera fila."""
    ncols = len(filas[0])
    if anchos is None:
        disponible = 16.0
        anchos = [disponible / ncols] * ncols
    t = d.add_table(rows=len(filas), cols=ncols)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila):
            if j >= ncols:
                break
            c = t.rows[i].cells[j]
            c.width = Cm(anchos[j])
            par = c.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.15
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER if (i == 0 or j in centrar) else WD_ALIGN_PARAGRAPH.LEFT
            runs(par, v, tam=tam, negrita_todo=(i == 0))
            if i == 0:
                sombra(c, "D9D9D9")
    for fila in t.rows:
        fila._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    d.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def imagen(d, ruta, pie, ancho_cm=14):
    """Inserta una captura centrada con su pie de figura justo debajo (texto en cursiva, mas pequeno)."""
    if not os.path.isfile(ruta):
        p(d, f"[FALTA IMAGEN: {ruta}]", centro=True, cursiva=True, tam=10)
        return
    par = d.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run().add_picture(ruta, width=Cm(ancho_cm))
    p(d, pie, centro=True, cursiva=True, tam=10)


def salto(d):
    d.add_page_break()


def encabezado_pie(d, s, texto_pie, clasificacion=None):
    if clasificacion:
        hdr = s.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = hdr.add_run(clasificacion)
        r.font.size = Pt(8.5)
        r.font.bold = True
        r.font.name = "Arial"
        r.font.color.rgb = NEGRO
    ft = s.footer.paragraphs[0]
    ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
    runs(ft, texto_pie, tam=8)


# ---------------------------------------------------------------- Markdown -> Word
def _parse_tabla_md(lineas, i):
    """Lee un bloque de tabla GFM desde la linea i. Devuelve (filas, siguiente_indice)."""
    filas = []
    j = i
    while j < len(lineas) and lineas[j].lstrip().startswith("|"):
        fila = [c.strip() for c in lineas[j].strip().strip("|").split("|")]
        if not re.match(r"^:?-+:?$", fila[0]):  # saltar la fila separadora ---|---|---
            filas.append(fila)
        j += 1
    return filas, j


def insertar_campo_toc(d):
    """Inserta un campo TOC real de Word (se actualiza con clic derecho > Actualizar campo, o F9)."""
    par = d.add_paragraph()
    par.paragraph_format.space_after = Pt(6)
    for tipo, instr in (("begin", None), ("instr", r'TOC \o "1-3" \h \z \u'), ("separate", None),
                        ("texto", "Haga clic derecho aquí y elija «Actualizar campo» para generar el índice."),
                        ("end", None)):
        r = par.add_run()
        r.font.name = "Arial"
        r.font.size = Pt(11)
        if tipo == "instr":
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = instr
            r._r.append(e)
        elif tipo == "texto":
            r.text = instr
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), tipo)
            r._r.append(fc)


def markdown_a_word(d, s, texto_md, titulo_pie, clasificacion=None):
    encabezado_pie(d, s, titulo_pie, clasificacion)
    lineas = texto_md.replace("​", "").split("\n")
    i = 0
    portada_activa = True  # hasta la primera seccion numerada, todo va centrado (caratula)
    toc_insertado = False
    while i < len(lineas):
        l = lineas[i].rstrip()
        if not l.strip():
            i += 1
            continue
        if l.startswith("|"):
            filas, i = _parse_tabla_md(lineas, i)
            if filas:
                tabla(d, filas)
            continue
        if l.strip() == "---":
            if not portada_activa:
                salto(d)
            i += 1
            continue
        if l.strip().startswith("```"):
            i += 1
            bloque = []
            while i < len(lineas) and not lineas[i].strip().startswith("```"):
                bloque.append(lineas[i].rstrip())
                i += 1
            i += 1  # saltar la cerca de cierre
            if bloque:
                codigo(d, bloque)
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", l)
        if m:
            nivel, txt = len(m.group(1)), m.group(2).strip().strip('"').strip("“”")
            es_toc = txt.strip().upper().startswith("TABLA DE CONTENIDO")
            es_seccion = re.match(r"^\d+(\.\d+)*\.?\s+[A-ZÁÉÍÓÚÑ]", txt) or re.match(r"^(ANEXO|Anexo)\b", txt)
            if es_toc or es_seccion:
                portada_activa = False
            if portada_activa:
                tam = {1: 18, 2: 15, 3: 13}.get(nivel, 12)
                p(d, f"**{txt}**", centro=True, tam=tam)
            else:
                if es_seccion and not toc_insertado:
                    p(d, "**TABLA DE CONTENIDO**", centro=True, tam=15)
                    insertar_campo_toc(d)
                    toc_insertado = True
                    salto(d)
                h = d.add_heading("", level=min(nivel, 3))
                runs(h, txt)
                if es_toc:
                    insertar_campo_toc(d)
                    toc_insertado = True
                    salto(d)
            i += 1
            continue
        if l.lstrip().startswith(("- ", "* ")):
            items = []
            while i < len(lineas) and lineas[i].lstrip().startswith(("- ", "* ")):
                items.append(lineas[i].lstrip()[2:].strip())
                i += 1
            vin(d, items)
            continue
        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", l.strip())
        if m_img:
            pie, ruta = m_img.group(1), m_img.group(2)
            imagen(d, ruta, pie)
            i += 1
            continue
        if l.strip().startswith("`[") and l.strip().endswith("]`"):
            # nota de verificacion que dejo el redactor: se conserva visible, en cursiva
            p(d, l.strip()[1:-1], cursiva=True, tam=10)
            i += 1
            continue
        p(d, l.strip(), centro=portada_activa)
        i += 1
