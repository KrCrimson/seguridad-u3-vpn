"""Página web y documento de evidencias, divididos por métrica y por máquina virtual."""
import html
import re

import base as b
import textos as t

# ancla, título, explicación, figuras, archivo de datos, claves
METRICAS = [
    ("m-thr", "Velocidad (throughput)", "Datos que pasan por segundo, medidos por iperf3 en cada cliente.", ["thr", "thr_tiempo", "clientes"], "1.1_throughput", ["thr"]),
    ("m-lat", "Latencia", "Ida y vuelta del ping desde el servidor al primer cliente, y del primer cliente al servidor.", ["lat", "lat_caja"], "1.2_latencia", ["base", "latu", "lat"]),
    ("m-jit", "Jitter", "Variación del retardo en la prueba UDP.", ["jit"], "1.3_jitter", ["jit"]),
    ("m-per", "Pérdida de paquetes", "Paquetes UDP que no llegaron, por cliente y prueba.", ["per"], "1.4_perdida", ["per"]),
    ("m-cpu", "CPU del servidor", "Contadores de /proc/stat leídos cada segundo.", ["cpu", "cpu_tiempo"], "2.1_cpu_servidor", ["cpu", "cpuu"]),
    ("m-ram", "Memoria del servidor", "Memoria total y disponible de /proc/meminfo cada segundo.", ["ram"], "2.2_ram_servidor", ["ram"]),
    ("m-ret", "Retransmisiones TCP", "Segmentos reenviados que reporta iperf3.", ["ret"], "apoyo_retransmisiones_tcp", ["ret"]),
]
ALIAS = {"m-latu": "m-lat"}
VMS = [("vm-cliente", None, "Aloja los 30 contenedores. 4 vCPU, 4048 MB, disco de 20 GB, 192.168.1.110.",
        "Ubuntu 24.04.4 LTS, núcleo 6.8.0-147, Docker 29.1.3, iperf3 3.17.1 en los contenedores, Python 3.12.3."),
       ("vm-wireguard", "wireguard", "Servidor WireGuard. 2 vCPU, 4096 MB, disco de 15 GB, 192.168.1.120, túnel 10.0.0.1.",
        "Ubuntu 24.04.4 LTS, núcleo 6.8.0-147, wireguard-tools 1.0.20210914, iperf3 3.16, nginx 1.24.0."),
       ("vm-openvpn", "openvpn", "Servidor OpenVPN. 2 vCPU, 4096 MB, disco de 15 GB, 192.168.1.130, túnel 10.8.0.1.",
        "Ubuntu 24.04.4 LTS, núcleo 6.8.0-147, OpenVPN 2.6.19, iperf3 3.16, nginx 1.24.0."),
       ("vm-ipsec", "ipsec", "Servidor IPsec. 2 vCPU, 4096 MB, disco de 15 GB, 192.168.1.140, túnel 10.9.0.1.",
        "Ubuntu 24.04.4 LTS, núcleo 6.8.0-147, strongSwan 5.9.13, iperf3 3.16, nginx 1.24.0.")]


def extracto(rel, n=6, ancho=118):
    """Primeras líneas reales de un archivo publicado."""
    ruta = b.RAIZ / rel
    if not ruta.exists():
        return None
    lineas = ruta.read_text(encoding="utf-8", errors="replace").splitlines()[:n]
    return "\n".join(x if len(x) <= ancho else x[:ancho - 1] + "…" for x in lineas)


def archivos_vm(nombre, vpn):
    """[(título, ruta relativa, líneas)] de evidencia propia de cada máquina."""
    if vpn is None:
        out = []
        for v, n in b.VPN.items():
            out += [(f"Consumo de los contenedores antes de la carga ({n})", f"datos/{v}/sesion/logs/cliente/docker_stats_ronda0_N30.csv", 6),
                    (f"Bitácora de las pruebas lanzadas ({n})", f"datos/{v}/sesion/bitacora_cliente.csv", 5),
                    (f"Registro del orquestador ({n})", f"datos/{v}/sesion/logs/cliente/correr_sesion.log", 5),
                    (f"CPU y RAM de la máquina cliente, cada segundo ({n})", f"datos/{v}/sesion/csv/recursos_1hz_cliente.csv", 4)]
        return out
    s = f"datos/{vpn}/sesion"
    return [("Resultado de la validación", f"{s}/validacion.txt", 12),
            ("Notas del entorno antes de medir", f"{s}/logs/notas_entorno_{vpn}.txt", 8),
            ("Marcas de tiempo anotadas por nginx", f"{s}/logs/servidor/nginx_marcas.log", 5),
            ("Ping del servidor al cliente", f"{s}/logs/servidor/ping_servidor_cliente.txt", 6),
            ("CPU y RAM del servidor, contadores crudos", f"{s}/csv/recursos_1hz_servidor.csv", 5),
            ("Errores de red del servidor, contadores crudos", f"{s}/csv/contadores_red_1hz_servidor.csv", 4)]


def pagina():
    e = html.escape
    css = """<style>body{margin:0;font:15px/1.6 system-ui,'Segoe UI',sans-serif;background:#eef2f8;color:#131c31}
header{background:linear-gradient(120deg,#0b1a36,#17385f);color:#fff;padding:1.6rem 1rem}header>div,main{max-width:1000px;margin:0 auto}
header a{color:#bcdcff;margin-right:1rem;font-size:13px}main{padding:1rem 1rem 4rem}section{background:#fff;border:1px solid #e2e7f1;border-radius:16px;padding:1.2rem 1.4rem;margin:1rem 0;scroll-margin-top:1rem}
h2{margin:1.8rem 0 .2rem}h3{margin:.1rem 0 .4rem}img{max-width:100%;border:1px solid #e2e7f1;border-radius:10px;margin:.5rem 0}
pre{background:#0f1830;color:#dbe6ff;padding:.8rem;border-radius:10px;overflow-x:auto;font-size:12px;line-height:1.45}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #e2e7f1;padding:.4rem .6rem;text-align:right}td:first-child,th:first-child{text-align:left}
.indice a{display:inline-block;background:#fff;border:1px solid #d5ddec;border-radius:99px;padding:.25rem .9rem;margin:.2rem;text-decoration:none}a{color:#1d5fb8}summary{cursor:pointer;font-weight:600}</style>"""
    h = [f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Evidencias</title>{css}</head><body><header><div><a href="../index.html">← Inicio</a><a href="../dashboard/">Dashboard</a>
<h1>Evidencias del experimento</h1><p>Organizadas por métrica y por máquina virtual. Todo sale de las tres sesiones aprobadas del 10/12/2026.</p></div></header><main>
<h2>Por métrica</h2><p class="indice">""" + "".join(f'<a href="#{a}">{n}</a>' for a, n, *_ in METRICAS) +
         '</p><h2>Por máquina virtual</h2><p class="indice">' + "".join(f'<a href="#{n}">{n}</a>' for n, *_ in VMS) + "</p>"]
    for ancla, nombre, expl, figs, archivo, claves in METRICAS:
        extra = "".join(f'<span id="{k}"></span>' for k, v in ALIAS.items() if v == ancla)
        h.append(f'<section id="{ancla}">{extra}<h3>{nombre}</h3><p>{expl}</p>' +
                 "".join(f'<img src="../documentos/figuras/{f}.png" alt="{nombre}" loading="lazy">' for f in figs))
        h.append("<table><tr><th>Medida (mediana)" + "".join(f"<th>{n}" for n in b.VPN.values()) + "".join(
            "<tr><td>" + e({"base": "sin carga", "latu": "carga UDP", "lat": "carga TCP", "cpu": "carga TCP", "cpuu": "carga UDP"}.get(c, nombre)) +
            "".join(f"<td>{t.M(v, c)}" for v in b.VPN) for c in claves) + "</table>")
        for v, n in b.VPN.items():
            rel = f"datos/{v}/variables/{archivo}.csv"
            h.append(f'<details><summary>{n}: datos crudos</summary><p><a href="../{rel}" download>Descargar {archivo}.csv</a></p><pre>{e(extracto(rel) or "")}</pre></details>')
        h.append("</section>")
    for nombre, vpn, desc, versiones in VMS:
        h.append(f'<section id="{nombre}"><h3>{nombre}</h3><p>{desc}<br>{versiones}</p>')
        for titulo, rel, n in archivos_vm(nombre, vpn):
            x = extracto(rel, n)
            if x:
                h.append(f'<details><summary>{e(titulo)}</summary><p><a href="../{rel}">Abrir el archivo completo</a></p><pre>{e(x)}</pre></details>')
        for v in ([vpn] if vpn else b.VPN):
            h.append(f'<p><a href="{b.REPO}/tree/main/datos/{v}/sesion">Todos los archivos de la sesión de {b.VPN[v]}</a> · '
                     f'<a href="../datos/{v}/sesion_{v}.zip">descargar en .zip</a></p>')
        h.append("</section>")
    h.append("""<script>function abrir(){const s=document.getElementById(location.hash.slice(1));if(s)s.querySelector('details')?.setAttribute('open','')}
addEventListener('hashchange',abrir);abrir()</script></main></body></html>""")
    (b.RAIZ / "evidencias").mkdir(exist_ok=True)
    (b.RAIZ / "evidencias" / "index.html").write_text("".join(h), encoding="utf-8", newline="\n")


def documento():
    md = t.portada("Anexo de Evidencias", "Evidencias por métrica y por máquina virtual")
    md += "\n## 1. EVIDENCIAS POR MÉTRICA\n\n"
    for i, (ancla, nombre, expl, figs, archivo, claves) in enumerate(METRICAS, 1):
        md += f"### 1.{i}. {nombre}\n\n{expl}\n\n" + t.fig(figs[0], f"Figura 1.{i}. {nombre}") + "\n" + t.medianas(claves) + "\n"
        md += f"Datos crudos: `datos/<vpn>/variables/{archivo}.csv`.\n\n" + t.ev(ancla, "Ver en línea") + "\n"
    md += "## 2. EVIDENCIAS POR MÁQUINA VIRTUAL\n\n"
    for i, (nombre, vpn, desc, versiones) in enumerate(VMS, 1):
        md += f"### 2.{i}. {nombre}\n\n{desc}\n\n{versiones}\n\n"
        items = archivos_vm(nombre, vpn)
        if vpn is None:
            items = [x for x in items if "WireGuard" in x[0]]  # en el documento, un ejemplo; las tres están en línea
        for titulo, rel, n in items:
            x = extracto(rel, n, 96)
            if x:
                md += f"**{titulo}** (`{rel}`)\n\n```\n{x}\n```\n\n"
        md += t.ev(nombre, "Ver todos los archivos de esta máquina") + "\n"
    return re.sub(r"\n{3,}", "\n\n", md)
