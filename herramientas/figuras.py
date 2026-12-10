"""Figuras de los documentos, todas calculadas desde datos/."""
import statistics

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

import base as b  # noqa: E402

SAL = b.RAIZ / "documentos" / "figuras"
NOMBRES, COLORES = list(b.VPN.values()), [b.COLOR[v] for v in b.VPN]
plt.rcParams.update({"font.family": "Arial", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "axes.axisbelow": True})


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(SAL / f"{nombre}.png", dpi=160)
    plt.close(fig)


def barras(nombre, clave, eje, formato=b.fmt):
    fig, ax = plt.subplots(figsize=(7.5, 3.0))
    valores = [b.med(v, clave) for v in b.VPN]
    r = ax.bar(NOMBRES, valores, color=COLORES, width=.55)
    ax.bar_label(r, labels=[formato(x) for x in valores], padding=3)
    ax.set_ylabel(eje)
    ax.set_ylim(0, max(valores) * 1.18 or 1)
    guardar(fig, nombre)


def grupos(nombre, etiquetas, claves, eje):
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ancho = .8 / len(b.VPN)
    for i, v in enumerate(b.VPN):
        vals = [b.med(v, c) for c in claves]
        r = ax.bar([k + i * ancho - .4 + ancho / 2 for k in range(len(claves))], vals, ancho * .95, color=b.COLOR[v], label=b.VPN[v])
        ax.bar_label(r, labels=[b.fmt(x) for x in vals], padding=2, fontsize=9)
    ax.set_xticks(range(len(claves)), etiquetas)
    ax.set_ylabel(eje)
    ax.margins(y=.15)
    ax.legend(frameon=False)
    guardar(fig, nombre)


def lineas(nombre, series, eje_x, eje_y, alto=3.6):
    fig, ax = plt.subplots(figsize=(7.5, alto))
    for v, ys in series.items():
        ax.plot(range(1, len(ys) + 1), ys, color=b.COLOR[v], label=b.VPN[v], linewidth=1.4)
    ax.set_xlabel(eje_x)
    ax.set_ylabel(eje_y)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.14))
    guardar(fig, nombre)


def cajas(nombre, clave, eje):
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    c = ax.boxplot([b.muestras(v, clave) for v in b.VPN], tick_labels=NOMBRES, patch_artist=True, showfliers=False, widths=.5)
    for caja, color in zip(c["boxes"], COLORES):
        caja.set(facecolor=color, alpha=.55)
    for m in c["medians"]:
        m.set(color="black", linewidth=1.6)
    ax.set_ylabel(eje)
    ax.set_ylim(bottom=0)
    guardar(fig, nombre)


def caja_texto(ax, x, y, w, h, texto, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=color, ec="#22304d", lw=1))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=9.5)


def flecha(ax, a, c, texto=""):
    ax.add_patch(FancyArrowPatch(a, c, arrowstyle="<|-|>", mutation_scale=12, color="#22304d"))
    if texto:
        ax.text((a[0] + c[0]) / 2, (a[1] + c[1]) / 2 + .12, texto, ha="center", fontsize=9)


def arquitectura():
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.set(xlim=(0, 10), ylim=(0, 6))
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((.15, .25), 9.7, 5.4, boxstyle="round,pad=0.02", fc="#f4f6fa", ec="#8a94ab", ls="--"))
    ax.text(.35, 5.35, "PC anfitriona: Windows 10 sin hipervisor · VirtualBox 7.2 · i5-12400 · 16 GB", fontsize=9)
    ax.add_patch(FancyBboxPatch((.45, .6), 3.6, 4.4, boxstyle="round,pad=0.02", fc="#e8f0fb", ec="#1f4e79"))
    ax.text(2.25, 4.7, "vm-cliente · 4 vCPU · 4 GB\n192.168.1.110", ha="center", va="center", fontsize=9.5, weight="bold")
    for i, t in enumerate(("wgc01", "wgc02", "wgc03", "…", "wgc30")):
        caja_texto(ax, 1.05, 3.55 - i * .62, 2.4, .45, f"contenedor {t}", "#ffffff")
    for i, (t, ip, c) in enumerate((("vm-wireguard", ".120 · túnel 10.0.0.1", "#f6dedc"),
                                    ("vm-openvpn", ".130 · túnel 10.8.0.1", "#f9e6d3"),
                                    ("vm-ipsec", ".140 · túnel 10.9.0.1", "#dde8f8"))):
        y = 3.85 - i * 1.55
        caja_texto(ax, 6.7, y, 2.9, 1.0, f"{t}\n2 vCPU · 4 GB\n192.168.1{ip}", c)
        flecha(ax, (4.15, 2.75), (6.6, y + .5))
    ax.text(5.35, 4.75, "una sola VM servidora\nencendida a la vez", ha="center", fontsize=9, style="italic")
    guardar(fig, "arquitectura")


def ronda():
    fig, ax = plt.subplots(figsize=(8, 1.9))
    ax.set(xlim=(0, 10), ylim=(0, 2))
    ax.axis("off")
    pasos = ("Ping sin carga\n(25 paquetes)", "Pausa\n10 s", "TCP\n30 clientes\n5 s + 15 s", "Pausa\n10 s",
             "UDP 200 Mbps\nentre los 30\n5 s + 15 s", "Pausa\n10 s")
    tonos = ("#dde3ee", "#ffffff", "#cfe0f5", "#ffffff", "#d6efe2", "#ffffff")
    for i, (t, c) in enumerate(zip(pasos, tonos)):
        caja_texto(ax, .1 + i * 1.65, .45, 1.45, 1.1, t, c)
    ax.text(5, .12, "Se repite 11 veces: la ronda 0 es de calentamiento y las rondas 1 a 10 se analizan", ha="center", fontsize=9)
    guardar(fig, "ronda")


def todas():
    SAL.mkdir(parents=True, exist_ok=True)
    arquitectura()
    ronda()
    barras("thr", "thr", "Mbps (mediana)")
    lineas("thr_tiempo", {v: [x for _, x in b.por_segundo(v)] for v in b.VPN}, "segundos medidos (10 rondas seguidas)", "Mbps")
    lineas("thr_ronda", {v: [statistics.median(x for r, x in b.por_segundo(v) if r == k) for k in range(1, 11)] for v in b.VPN},
           "ronda", "Mbps (mediana)")
    lineas("clientes", {v: sorted(b.por_cliente(v), reverse=True) for v in b.VPN}, "clientes, del más rápido al más lento", "Mbps")
    grupos("lat", ["Sin carga", "Carga UDP", "Carga TCP"], ["base", "latu", "lat"], "ms (mediana)")
    cajas("lat_caja", "lat", "ms con carga TCP")
    barras("jit", "jit", "ms (mediana)")
    barras("per", "per", "% (mediana por cliente)")
    grupos("cpu", ["Carga TCP", "Carga UDP"], ["cpu", "cpuu"], "% de CPU (mediana)")
    lineas("cpu_tiempo", {v: b.muestras(v, "cpu") for v in b.VPN}, "segundos con carga TCP", "% de CPU")
    barras("ram", "ram", "MB usados (mediana)")
    barras("ret", "ret", "retransmisiones por ronda")


if __name__ == "__main__":
    todas()
    print("figuras en", SAL)
