"""Presentación en PowerPoint con gráficos nativos."""
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt

import base as b
import textos as t

AZUL, BLANCO = RGBColor(0x17, 0x38, 0x5F), RGBColor(255, 255, 255)
FIG = b.RAIZ / "documentos" / "figuras"


def generar(salida):
    p = Presentation()
    p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)

    def texto(s, x, y, w, h, lineas, tam, color=None):
        tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
        tf.word_wrap = True
        for i, linea in enumerate(lineas):
            par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            par.text = linea
            par.font.size = Pt(tam)
            par.space_after = Pt(14)
            if color:
                par.font.color.rgb = color

    def diapositiva(titulo):
        s = p.slides.add_slide(p.slide_layouts[6])
        franja = s.shapes.add_shape(1, 0, 0, p.slide_width, Inches(1.25))
        franja.fill.solid()
        franja.fill.fore_color.rgb = AZUL
        franja.line.fill.background()
        texto(s, .6, .27, 12, .8, [titulo], 30, BLANCO)
        return s

    def puntos(titulo, lineas, tam=22):
        texto(diapositiva(titulo), .8, 1.7, 11.7, 5.3, ["•  " + x for x in lineas], tam)

    def grafico(titulo, clave, unidad, nota):
        s = diapositiva(titulo)
        datos = CategoryChartData()
        datos.categories = list(b.VPN.values())
        datos.add_series(unidad, [round(b.med(v, clave), 3) for v in b.VPN])
        g = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1.6), Inches(1.6), Inches(10), Inches(4.8), datos).chart
        g.has_legend = False
        g.value_axis.minimum_scale = 0
        g.font.size = Pt(16)
        pl = g.plots[0]
        pl.has_data_labels = True
        pl.data_labels.number_format = "#,##0" if unidad in ("Mbps", "MB") else "0.00"
        pl.data_labels.number_format_is_linked = False
        for i, v in enumerate(b.VPN):
            relleno = pl.series[0].points[i].format.fill
            relleno.solid()
            relleno.fore_color.rgb = RGBColor.from_string(b.COLOR[v][1:].upper())
        texto(s, .8, 6.6, 11.7, .6, [nota], 18)

    def imagen(titulo, nombre, nota):
        s = diapositiva(titulo)
        pic = s.shapes.add_picture(str(FIG / f"{nombre}.png"), Inches(0), Inches(1.5), height=Inches(4.9))
        if pic.width > Inches(12):
            pic.height, pic.width = int(pic.height * Inches(12) / pic.width), Inches(12)
        pic.left = (p.slide_width - pic.width) // 2
        texto(s, .8, 6.6, 11.7, .6, [nota], 18)

    s = p.slides.add_slide(p.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = AZUL
    texto(s, 1, 1.4, 11.3, 1.2, ["WireGuard · OpenVPN · IPsec"], 48, BLANCO)
    texto(s, 1, 2.8, 11.3, 1, [b.TITULO], 24, BLANCO)
    texto(s, 1, 4.2, 11.3, 2.5, b.AUTORES + ["Seguridad de Tecnología de Información · Mag. Renzo Alberto Taco Coayla",
                                              "Universidad Privada de Tacna · 2026"], 18, BLANCO)
    puntos("Problema y objetivo", ["¿Qué VPN responde mejor cuando 30 personas se conectan a la vez?",
                                   "Comparar velocidad, latencia, jitter, pérdida, CPU y memoria de WireGuard, OpenVPN e IPsec"])
    imagen("Arquitectura", "arquitectura", "Un servidor encendido a la vez")
    imagen("Qué pasa en cada ronda", "ronda", "Los datos crudos se guardan sin promediar")
    grafico("Velocidad total", "thr", "Mbps", "Más es mejor")
    imagen("Reparto entre los 30 clientes", "clientes", "WireGuard formó dos grupos; IPsec y OpenVPN repartieron parejo")
    imagen("Latencia", "lat", "La diferencia aparece con el túnel saturado")
    grafico("Jitter", "jit", "ms", "Menos es mejor")
    grafico("Pérdida de paquetes", "per", "%", "Mediana por cliente")
    grafico("CPU del servidor (carga TCP)", "cpu", "%", "Usar menos CPU no es mejor si se mueve menos tráfico")
    grafico("Memoria del servidor", "ram", "MB", "No fue un límite")
    grafico("Retransmisiones por ronda", "ret", "n", "IPsec reenvió muchos menos segmentos")
    puntos("¿Cuál conviene?", [f"Velocidad con muchos usuarios: WireGuard ({t.M('wireguard', 'thr')} Mbps)",
                               f"Estabilidad y CPU libre: IPsec ({t.M('ipsec', 'thr')} Mbps)",
                               f"OpenVPN quedó detrás en este laboratorio ({t.M('openvpn', 'thr')} Mbps)"], 24)
    puntos("Limitaciones", t.LIMITES[:5], 20)
    puntos("Evidencias", [f"Dashboard: {b.SITIO}dashboard/", f"Evidencias: {b.EVID}", f"Repositorio: {b.REPO}"], 22)
    p.save(salida)
