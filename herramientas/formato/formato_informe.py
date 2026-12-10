# -*- coding: utf-8 -*-
"""Maquetacion de los informes largos (borradores *_v2.md con PORTADA ... FIN PORTADA)."""
import os
import re

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

from lib_formato_alumno import documento_base, sombra

AQUI = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(AQUI, "SO17_Plan_Seguridad", "logo_upt.png")
NEGRO = RGBColor(0, 0, 0)
SIMBOLOS = {r"\times": "×", r"\approx": "≈", r"\cdot": "·", r"\rightarrow": "→", r"\Rightarrow": "⇒",
            r"\leq": "≤", r"\geq": "≥", r"\le": "≤", r"\ge": "≥", r"\neq": "≠", r"\oplus": "⊕",
            r"\quad": "  ", r"\,": " ", r"\%": "%", r"\_": "_", r"\left": "", r"\right": ""}


def latex_a_texto(f):
    f = re.sub(r"\\(?:text|mathrm|mathbf|texttt)\{((?:[^{}]|\\_)*)\}", r"\1", f)
    for k, v in SIMBOLOS.items():
        f = f.replace(k, v)
    f = re.sub(r"_\{([^{}]*)\}", r" (\1)", f)
    f = re.sub(r"\^\{([^{}]*)\}", r"^\1", f)
    f = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1) / (\2)", f)
    return f.replace("{", "").replace("}", "").strip()


def formulas(texto):
    return re.sub(r"\$\$?([^$`]*\\[^$`]*)\$\$?", lambda m: latex_a_texto(m.group(1)), texto)


def escribir(par, texto, tam=None, cursiva=False, negrita=False):
    """Convierte **negrita**, *cursiva* y `codigo` en formato real de Word."""
    texto = formulas(texto.replace("<br>", "\n"))
    activo = False
    for t in re.split(r"(``.+?``|`[^`]+`|\*\*)", texto):
        if not t:
            continue
        if t == "**":
            activo = not activo
            continue
        if t.startswith("`") and t.endswith("`") and len(t) > 2:
            trozos = [(t.strip("`"), True, False)]
        else:
            trozos = []
            for s in re.split(r"(?<![\w*])(\*[^*\s](?:[^*]*[^*\s])?\*)(?![\w*])", t):
                if s:
                    it = len(s) > 2 and s[0] == s[-1] == "*"
                    trozos.append((s[1:-1] if it else s, False, it))
        for txt, es_codigo, it in trozos:
            r = par.add_run(txt)
            if negrita or activo:
                r.bold = True
            if cursiva or it:
                r.italic = True
            if es_codigo:
                r.font.name = "Consolas"
                r.font.size = Pt((tam or 12) - 1)
            elif tam:
                r.font.size = Pt(tam)


def parrafo(d, texto, alin=WD_ALIGN_PARAGRAPH.JUSTIFY, **kw):
    par = d.add_paragraph()
    par.alignment = alin
    escribir(par, texto, **kw)
    return par


def campo(par, instr, provisional):
    for tipo in ("begin", "instr", "separate", "texto", "end"):
        r = par.add_run()
        if tipo == "instr":
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = instr
            r._r.append(e)
        elif tipo == "texto":
            r.text = provisional
        else:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), tipo)
            r._r.append(e)


def estilos(d):
    for nombre, tam, antes in (("Heading 1", 16, 0), ("Heading 2", 14, 18), ("Heading 3", 12, 12), ("Heading 4", 12, 10)):
        h = d.styles[nombre]
        h.font.name = "Arial"
        h.font.size = Pt(tam)
        h.font.bold = True
        h.font.italic = nombre == "Heading 4"
        h.font.color.rgb = NEGRO
        rf = h.element.rPr.find(qn("w:rFonts"))
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            rf.attrib.pop(qn(a), None)
        pf = h.paragraph_format
        pf.space_before, pf.space_after = Pt(antes), Pt(8)
        pf.line_spacing = 1.5
        pf.keep_with_next = True
    h1 = d.styles["Heading 1"]
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.page_break_before = True
    borde = OxmlElement("w:pBdr")
    abajo = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "12"), ("w:space", "6"), ("w:color", "000000")):
        abajo.set(qn(k), v)
    borde.append(abajo)
    h1.element.get_or_add_pPr().insert(0, borde)
    for nombre in ("TOC 1", "TOC 2"):
        if nombre not in [s.name for s in d.styles]:
            s = d.styles.add_style(nombre, 1)
            s.base_style = d.styles["Normal"]
            s.paragraph_format.space_after = Pt(2)
            s.paragraph_format.line_spacing = 1.15
            s.paragraph_format.left_indent = Cm(0 if nombre == "TOC 1" else 0.6)
            s.font.bold = nombre == "TOC 1"
            s.font.size = Pt(11)


def caratula(d, lineas):
    par = d.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run().add_picture(LOGO, height=Cm(4.5))
    for linea in (x.strip() for x in lineas):
        if not linea:
            continue
        mayus = linea.upper()
        titulo = linea[0] in '"“'
        tam = 18 if titulo else 16 if mayus.startswith("UNIVERSIDAD") else 12
        destacado = titulo or mayus.startswith(("UNIVERSIDAD", "FACULTAD", "ESCUELA", "LABORATORIO"))
        c = parrafo(d, linea.strip('"“”'), WD_ALIGN_PARAGRAPH.CENTER, tam=tam, negrita=destacado)
        c.paragraph_format.space_after = Pt(4)
        if titulo or mayus.startswith(("LABORATORIO", "CURSO", "AUTOR", "ESTUDIANTE", "TACNA")):
            c.paragraph_format.space_before = Pt(22)


def codigo(d, lineas):
    sangria = min((len(x) - len(x.lstrip()) for x in lineas if x.strip()), default=0)
    par = d.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.line_spacing = 1.0
    par.paragraph_format.space_after = Pt(10)
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", "F0F0F0")):
        shd.set(qn(k), v)
    pPr.append(shd)
    for n, linea in enumerate(lineas):
        if n:
            par.add_run().add_break()
        r = par.add_run(linea[sangria:] or " ")
        r.font.name = "Consolas"
        r.font.size = Pt(8.5)


def anchos_columnas(filas, ncols, tam, total=16.0):
    """Cada columna recibe como minimo lo que ocupa su palabra mas larga; el resto se reparte segun el texto."""
    columnas = [[f[j] for f in filas if j < len(f)] for j in range(ncols)]
    por_letra = 0.022 * tam  # cm por caracter en Arial, con holgura para la negrita
    minimos = []
    for col in columnas:
        palabras = re.sub(r"<br\s*/?>|[*`\\]", " ", " ".join(col)).split()
        minimos.append(min(5.0, 0.45 + por_letra * max([len(p) for p in palabras] + [3])))
    if sum(minimos) >= total:
        return [total * m / sum(minimos) for m in minimos]
    pesos = [max(6, min(60, sum(map(len, col)) / max(1, len(col)))) for col in columnas]
    sobra = total - sum(minimos)
    return [m + sobra * p / sum(pesos) for m, p in zip(minimos, pesos)]


def tabla(d, filas):
    ncols = len(filas[0])
    tam = 9.5 if ncols < 5 else 8.5
    anchos = anchos_columnas(filas, ncols, tam)
    t = d.add_table(rows=len(filas), cols=ncols)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for j, col in enumerate(t.columns):
        col.width = Cm(anchos[j])
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila[:ncols]):
            c = t.rows[i].cells[j]
            c.width = Cm(anchos[j])
            par = c.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.15
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT  # justificar celdas angostas deja huecos
            escribir(par, v, tam=tam, negrita=i == 0)
            if i == 0:
                sombra(c, "D9D9D9")
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    d.add_paragraph().paragraph_format.space_after = Pt(0)


def imagen(d, ruta, pie):
    ruta = os.path.join(AQUI, ruta)
    with Image.open(ruta) as im:
        ancho, alto = im.size
    w = min(16.0, 18.0 * ancho / alto)
    par = d.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.keep_with_next = True
    par.add_run().add_picture(ruta, width=Cm(w))
    parrafo(d, pie, WD_ALIGN_PARAGRAPH.CENTER, tam=10, cursiva=True)


def construir(md_path, salida, pie):
    texto = open(md_path, encoding="utf-8").read().replace("​", "")
    portada, cuerpo = texto.split("FIN PORTADA", 1)
    # el indice escrito a mano se reemplaza por el indice real de Word
    cuerpo = re.sub(r"(?ms)^## TABLA DE CONTENIDO.*?(?=^## )", "", cuerpo)

    d, s = documento_base()
    estilos(d)
    s.different_first_page_header_footer = True
    ft = s.footer.paragraphs[0]
    ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
    escribir(ft, pie + "  |  Página ", tam=8)
    campo(ft, "PAGE", "1")

    caratula(d, portada.split("PORTADA", 1)[1].split("\n"))
    t = parrafo(d, "TABLA DE CONTENIDO", WD_ALIGN_PARAGRAPH.CENTER, tam=15, negrita=True)
    t.paragraph_format.page_break_before = True
    campo(d.add_paragraph(), r'TOC \o "1-2" \h \z \u', "Actualizar campo para generar el índice.")

    lineas = cuerpo.split("\n")
    i = 0
    while i < len(lineas):
        l = lineas[i].rstrip()
        s_ = l.strip()
        if not s_ or s_ == "---":
            i += 1
            continue
        if s_.startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                crudo = lineas[i].strip()[1:]
                crudo = crudo[:-1] if crudo.endswith("|") else crudo
                fila = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", crudo)]
                if not all(re.match(r"^:?-+:?$", c) for c in fila if c):
                    filas.append(fila)
                i += 1
            if filas:
                tabla(d, filas)
            continue
        if s_.startswith("```"):
            i += 1
            bloque = []
            while i < len(lineas) and not lineas[i].strip().startswith("```"):
                bloque.append(lineas[i].rstrip())
                i += 1
            i += 1
            if bloque:
                codigo(d, bloque)
            continue
        titulo = re.match(r"^(#{2,5})\s+(.*)$", s_)
        img = re.match(r"^!\[(.*?)\]\((.*?)\)$", s_)
        vineta = re.match(r"^(\s*)[-*]\s+(.*)$", l)
        numero = re.match(r"^(\s*)(\d+\.)\s+(.*)$", l)
        if titulo:
            escribir(d.add_heading("", level=len(titulo.group(1)) - 1), titulo.group(2).replace("**", ""))
        elif img:
            imagen(d, img.group(2), img.group(1))
        elif vineta:
            par = d.add_paragraph(style="List Bullet 2" if len(vineta.group(1)) >= 2 else "List Bullet")
            par.paragraph_format.space_after = Pt(2)
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            escribir(par, vineta.group(2))
        elif numero:
            par = parrafo(d, f"{numero.group(2)}\t{numero.group(3)}")
            nivel = 1.5 if len(numero.group(1)) >= 2 else 0.75
            par.paragraph_format.left_indent = Cm(nivel)
            par.paragraph_format.first_line_indent = Cm(-0.75)
            par.paragraph_format.space_after = Pt(2)
        elif s_.startswith(">"):
            par = parrafo(d, s_.lstrip("> "), cursiva=True)
            par.paragraph_format.left_indent = Cm(1)
        elif s_.startswith("$$"):
            parrafo(d, s_, WD_ALIGN_PARAGRAPH.CENTER)
        elif s_.startswith("`[") and s_.endswith("]`"):
            parrafo(d, s_[2:-2], tam=10, cursiva=True)
        else:
            parrafo(d, s_)
        i += 1
    d.save(salida)
