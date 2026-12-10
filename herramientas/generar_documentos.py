#!/usr/bin/env python3
"""Genera informe, artículo IMRD, manuales y presentación a partir de datos/<vpn>/variables.

Uso:  python herramientas/generar_documentos.py            (desde la raíz del repositorio)
Lo que todavía no tiene datos sale marcado como PENDIENTE (en amarillo). Nada se inventa.
Requiere: python-docx y python-pptx.
"""
import csv
import statistics
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.shared import Cm, Pt
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches
from pptx.util import Pt as PtP

RAIZ = Path(__file__).resolve().parent.parent
SAL = RAIZ / "documentos" / "u3"
SITIO = "https://krcrimson.github.io/seguridad-u3-vpn/"
REPO = "https://github.com/KrCrimson/seguridad-u3-vpn"
VPN = {"wireguard": "WireGuard", "openvpn": "OpenVPN", "ipsec": "IPsec"}
COMPANERO = sys.argv[1] if len(sys.argv) > 1 else "[Nombre del compañero]"
AUTORES = f"Sebastian Rodrigo Arce Bracamonte y {COMPANERO}"
TITULO = "Rendimiento de WireGuard, OpenVPN e IPsec con 30 conexiones concurrentes"
CURSO = "Proyecto de Unidad III — Seguridad de Tecnología de Información"
UNI = "Universidad Privada de Tacna — Escuela Profesional de Ingeniería de Sistemas — Tacna, 2026"


# ---------------------------------------------------------------- resultados (mismas definiciones que el dashboard)
def util(f):
    return f["ronda"] not in ("0", "NA")


def numeros(filas, col):
    return [float(f[col]) for f in filas if f[col] not in ("NA", "")]


def por_segundo(filas):
    suma = {}
    for f in filas:
        if util(f) and f["omitido"] == "NO" and float(f["duracion_s"]) >= 0.5:
            k = (f["ronda"], f["concurrencia"], f["segundo_medido"])
            suma[k] = suma.get(k, 0) + float(f["bits_por_segundo"]) / 1e6
    return list(suma.values())


def bajo_carga(filas):
    grupos = {}
    for f in filas:
        if util(f) and f["momento"] == "tcp":
            grupos.setdefault(f["ronda"], []).append(f)
    return [f for g in grupos.values() for f in g[9:-2]]


VARS = [  # nombre, unidad, archivo, más es mejor, muestras
    ("Throughput total TCP", "Mbps", "1.1_throughput", True, por_segundo),
    ("Latencia con carga TCP", "ms", "1.2_latencia", False,
     lambda r: numeros([f for f in r if util(f) and f["sentido"] == "servidor_a_cliente" and f["momento"] == "tcp"], "rtt_ms")),
    ("Latencia con carga UDP", "ms", "1.2_latencia", False,
     lambda r: numeros([f for f in r if util(f) and f["sentido"] == "servidor_a_cliente" and f["momento"] == "udp"], "rtt_ms")),
    ("Jitter por cliente", "ms", "1.3_jitter", False, lambda r: numeros([f for f in r if util(f)], "jitter_ms")),
    ("Pérdida por cliente", "%", "1.4_perdida", False, lambda r: numeros([f for f in r if util(f)], "perdida_pct")),
    ("CPU del servidor (TCP)", "%", "2.1_cpu_servidor", None, lambda r: numeros(bajo_carga(r), "cpu_total_pct")),
    ("RAM usada del servidor (TCP)", "MB", "2.2_ram_servidor", False,
     lambda r: [(float(f["ram_total_kb"]) - float(f["ram_disponible_kb"])) / 1024 for f in bajo_carga(r) if f["ram_total_kb"] != "NA"]),
]


def leer(vpn, archivo):
    ruta = RAIZ / "datos" / vpn / "variables" / f"{archivo}.csv"
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def resultados():
    res = []
    for nombre, unidad, archivo, alto, muestras in VARS:
        por_vpn = {}
        for v in VPN:
            m = muestras(leer(v, archivo))
            por_vpn[v] = (statistics.median(m), min(m), max(m), len(m)) if m else None
        res.append((nombre, unidad, alto, por_vpn))
    return res


def fmt(x):
    return f"{x:.0f}" if x >= 100 else f"{x:.3f}"


def mejor(alto, por_vpn):
    """Frase con la mejor mediana; solo cuando están las tres VPN."""
    if any(v is None for v in por_vpn.values()):
        return None
    if alto is None:  # CPU: no se declara ganador sin considerar cuánto tráfico mueve cada VPN
        return "no se compara sola (depende del tráfico movido)"
    valor = (max if alto else min)(v[0] for v in por_vpn.values())
    gana = [VPN[k] for k, v in por_vpn.items() if abs(v[0] - valor) <= 0.05 * abs(valor)]  # empate práctico: 5 %
    return "empate entre las tres" if len(gana) == 3 else " y ".join(gana)


R = resultados()
COMPLETO = all(mejor(a, p) is not None for _, _, a, p in R)


# ---------------------------------------------------------------- ayudas de Word
def nuevo_doc(titulo, subtitulo):
    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2.5)
    d.styles["Normal"].font.name = "Arial"
    d.styles["Normal"].font.size = Pt(11)
    d.add_heading(titulo, 0)
    for linea in (subtitulo, CURSO, AUTORES, UNI):
        parrafo(d, linea)
    d.add_paragraph(f"Sitio del proyecto: {SITIO}\nRepositorio: {REPO}")
    return d


def parrafo(d, texto):
    p = d.add_paragraph()
    partes = texto.replace("[", "\0[").replace("]", "]\0").split("\0")
    for parte in partes:
        run = p.add_run(parte)
        if parte.startswith("["):
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return p


def lista(d, items, numerada=False):
    for i in items:
        d.add_paragraph(i, style="List Number" if numerada else "List Bullet")


def codigo(d, texto):
    r = d.add_paragraph().add_run(texto.strip("\n"))
    r.font.name = "Consolas"
    r.font.size = Pt(9)


def tabla(d, filas):
    t = d.add_table(rows=len(filas), cols=len(filas[0]))
    t.style = "Light Grid Accent 1"
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila):
            celda = t.cell(i, j)
            celda.text = str(v)
            if str(v) == "pendiente":
                celda.paragraphs[0].runs[0].font.highlight_color = WD_COLOR_INDEX.YELLOW
    d.add_paragraph()


def tabla_resultados(d):
    filas = [["Variable (mediana)"] + list(VPN.values())]
    for nombre, unidad, _, p in R:
        filas.append([f"{nombre} ({unidad})"] + [fmt(p[v][0]) if p[v] else "pendiente" for v in VPN])
    tabla(d, filas)
    detalle = [["Variable", "VPN", "Muestras", "Mínimo", "Mediana", "Máximo"]]
    for nombre, unidad, _, p in R:
        for v, n in VPN.items():
            if p[v]:
                detalle.append([f"{nombre} ({unidad})", n, p[v][3], fmt(p[v][1]), fmt(p[v][0]), fmt(p[v][2])])
    if len(detalle) > 1:
        tabla(d, detalle)


def hallazgos(d):
    for nombre, unidad, alto, p in R:
        g = mejor(alto, p)
        if g is None:
            parrafo(d, f"{nombre}: [PENDIENTE: falta la corrida de alguna VPN]")
        else:
            valores = ", ".join(f"{VPN[v]} {fmt(p[v][0])}" for v in VPN)
            d.add_paragraph(f"{nombre}: {g} ({valores} {unidad})." if alto is None else f"{nombre}: mejor mediana, {g} ({valores} {unidad}).", style="List Bullet")


# ---------------------------------------------------------------- textos comunes
OBJETIVO = ("Comparar el rendimiento de red y el consumo de recursos del servidor de WireGuard, OpenVPN e IPsec "
            "cuando 30 clientes usan la VPN al mismo tiempo.")
METODO = (
    "Estudio experimental en laboratorio virtualizado sobre un solo equipo (Intel Core i5-12400, 16 GB de RAM, "
    "Windows 10, VirtualBox sin el hipervisor de Windows). Una máquina virtual cliente (4 vCPU, 4 GB) aloja 30 "
    "contenedores Docker, cada uno con identidad VPN e IP de túnel propias. Cada servidor VPN es una máquina virtual "
    "con 2 vCPU y 4 GB, y se mide uno a la vez. En cada ronda se toma un ping sin carga, una prueba TCP y una prueba "
    "UDP (200 Mbps repartidos entre los 30 clientes) de 15 segundos medidos más 5 iniciales descartados. Se hacen "
    "una ronda de calentamiento, que no se analiza, y 10 rondas de análisis.")
VARIABLES = [["Variable", "Indicador", "Instrumento", "Archivo"],
             ["1.1 Throughput", "Mbps", "iperf3 TCP", "1.1_throughput.csv"],
             ["1.2 Latencia", "RTT en ms", "ping", "1.2_latencia.csv"],
             ["1.3 Jitter", "ms", "iperf3 UDP", "1.3_jitter.csv"],
             ["1.4 Pérdida", "% de paquetes", "iperf3 UDP", "1.4_perdida.csv"],
             ["2.1 CPU del servidor", "% de uso", "/proc/stat, cada segundo", "2.1_cpu_servidor.csv"],
             ["2.2 RAM del servidor", "MB usados", "/proc/meminfo, cada segundo", "2.2_ram_servidor.csv"]]
LIMITES = [
    "Todo corre en un solo equipo con máquinas virtuales: las cifras no se extrapolan a hardware o enlaces físicos.",
    "El servidor iperf3 comparte la máquina virtual con el servidor VPN, así que consume parte de su CPU.",
    "Las VPN se miden en sesiones separadas, no intercaladas.",
    "Cada VPN usa su cifrado y tamaño de paquete habituales: WireGuard ChaCha20-Poly1305; OpenVPN e IPsec AES-256-GCM.",
    "Los clientes salen a través del NAT de Docker, así que IPsec usa encapsulado UDP (NAT-T) y no ESP directo.",
    "En IPsec las marcas de tiempo viajan por la red normal, fuera del túnel, porque no hay interfaz de túnel.",
    "En parte de las pruebas, iperf3 entrega el primer intervalo medido con 2 s de duración; los segundos se numeran por orden.",
    "La CPU se registró en total, no núcleo por núcleo.",
    "La concurrencia es de 30 clientes simulados con contenedores; no se mide cómo cambia con menos clientes.",
    "No se miden peticiones HTTP.",
]
REFERENCIAS = [
    "Anyam, J., Singh, R. R., Larijani, H., & Philip, A. (2025). Empirical performance analysis of WireGuard vs. OpenVPN in cloud and virtualised environments under simulated network conditions. Computers, 14(8), Artículo 326. https://doi.org/10.3390/computers14080326",
    "Dekker, E., & Spaans, P. (2020). Performance comparison of VPN implementations WireGuard, strongSwan, and OpenVPN in a 1 Gbit/s environment [Informe de proyecto de investigación]. Universiteit van Amsterdam. https://rp.os3.nl/2019-2020/p71/report.pdf",
    "Donenfeld, J. A. (2017). WireGuard: Next generation kernel network tunnel. En Proceedings 2017 Network and Distributed System Security Symposium. https://doi.org/10.14722/ndss.2017.23160",
    "Hussein, S. G., & Rehman, S. M. F. U. (2025). Protocol efficiency and resource utilization in VPN technologies: A comparative analysis of OpenVPN and WireGuard. Journal of Techniques, 7(4), 37–42. https://doi.org/10.51173/jt.v7i4.2768",
    "Kaufman, C., Hoffman, P., Nir, Y., Eronen, P., & Kivinen, T. (2014). Internet key exchange protocol version 2 (IKEv2) (RFC 7296). https://doi.org/10.17487/RFC7296",
    "Kent, S., & Seo, K. (2005). Security architecture for the Internet protocol (RFC 4301). https://doi.org/10.17487/RFC4301",
]


DISCUSION = [
    "Con 30 clientes, WireGuard movió casi el doble que IPsec y más de cuatro veces lo que movió OpenVPN, y trabajó con "
    "el procesador del servidor casi lleno: en este laboratorio su límite fue la CPU.",
    "IPsec movió alrededor de la mitad que WireGuard usando cerca de la mitad de CPU, tuvo la latencia más baja sin carga "
    "y con carga UDP, no perdió pings bajo carga TCP y registró muchas menos retransmisiones.",
    "OpenVPN tuvo el menor throughput y la mayor latencia, y su servidor descartó paquetes (errores del búfer UDP y "
    "descartes en la interfaz de túnel). Que use menos CPU que WireGuard no significa que sea más eficiente: mueve mucho menos tráfico.",
    "Como explicación posible, no comprobada aquí: OpenVPN 2.x procesa el tráfico en un solo hilo en espacio de usuario, y "
    "en IPsec todo el tráfico llega desde una misma dirección por el NAT, lo que puede concentrar el descifrado en un núcleo.",
    "La memoria del servidor fue parecida en las tres y no limitó ninguna prueba.",
]
CONCLUSION = [
    "Si lo prioritario es la velocidad con muchos usuarios a la vez, WireGuard fue la mejor opción en este laboratorio.",
    "IPsec es la alternativa cuando importan la estabilidad y dejar CPU libre, a cambio de la mitad de velocidad.",
    "OpenVPN rindió por debajo de las otras dos en velocidad, latencia, jitter y pérdida.",
    "Los resultados valen para este laboratorio; no se extrapolan a hardware o enlaces físicos.",
]


def retransmisiones(d):
    filas = [["Retransmisiones TCP por ronda (mediana, todos los clientes)"] + list(VPN.values())]
    valores = []
    for v in VPN:
        por_ronda = {}
        for f in leer(v, "apoyo_retransmisiones_tcp"):
            if util(f) and f["omitido"] == "NO" and f["retransmisiones"] != "NA":
                por_ronda[f["ronda"]] = por_ronda.get(f["ronda"], 0) + int(f["retransmisiones"])
        valores.append(f"{statistics.median(por_ronda.values()):.0f}" if por_ronda else "pendiente")
    tabla(d, filas + [["Segundos medidos"] + valores])


def informe():
    d = nuevo_doc(TITULO, "Informe del proyecto")
    d.add_heading("1. Objetivo", 1)
    d.add_paragraph(OBJETIVO)
    d.add_heading("2. Arquitectura", 1)
    tabla(d, [["Máquina", "Rol", "Recursos", "IP de red", "IP de túnel"],
              ["vm-cliente", "30 contenedores cliente", "4 vCPU, 4 GB", "192.168.1.110", "10.0.0.11–40 (WireGuard)"],
              ["vm-wireguard", "Servidor WireGuard", "2 vCPU, 4 GB", "192.168.1.120", "10.0.0.1"],
              ["vm-openvpn", "Servidor OpenVPN", "2 vCPU, 4 GB", "192.168.1.130", "10.8.0.1"],
              ["vm-ipsec", "Servidor IPsec", "2 vCPU, 4 GB", "192.168.1.140", "10.9.0.1"]])
    d.add_heading("3. Método", 1)
    d.add_paragraph(METODO)
    tabla(d, VARIABLES)
    d.add_heading("4. Resultados", 1)
    tabla_resultados(d)
    retransmisiones(d)
    hallazgos(d)
    d.add_heading("Interpretación", 2)
    lista(d, DISCUSION)
    d.add_heading("5. Limitaciones", 1)
    lista(d, LIMITES)
    d.add_heading("6. Conclusiones", 1)
    lista(d, CONCLUSION)
    d.add_heading("7. Evidencias", 1)
    d.add_paragraph(f"Datos crudos, scripts, manuales y dashboard: {SITIO}")
    d.save(SAL / "Informe_U3.docx")


def imrd():
    d = nuevo_doc(TITULO, "Artículo (estructura IMRD)")
    d.add_heading("Resumen", 1)
    d.add_paragraph(f"{OBJETIVO} Se usó un laboratorio virtualizado con 30 clientes en contenedores y 10 rondas por VPN.")
    d.add_paragraph("WireGuard tuvo el mayor throughput total, seguido de IPsec y OpenVPN. IPsec usó cerca de la mitad de la CPU "
                    "de WireGuard y registró muchas menos retransmisiones; OpenVPN tuvo la mayor latencia, jitter y pérdida.")
    d.add_paragraph("Palabras clave: VPN, WireGuard, OpenVPN, IPsec, rendimiento, concurrencia.")
    d.add_heading("1. Introducción", 1)
    d.add_paragraph("Elegir entre OpenVPN, IPsec y WireGuard para el acceso remoto exige datos comparables, y los estudios "
                    "publicados miden en entornos, con métricas y sobre servidores distintos (Anyam et al., 2025; Dekker y "
                    "Spaans, 2020; Hussein y Rehman, 2025). WireGuard se implementa en el núcleo de Linux (Donenfeld, 2017); "
                    "IPsec protege el tráfico IP (Kent y Seo, 2005) y negocia sus claves con IKEv2 (Kaufman et al., 2014).")
    d.add_paragraph(OBJETIVO)
    d.add_heading("2. Métodos", 1)
    d.add_paragraph(METODO)
    tabla(d, VARIABLES)
    d.add_paragraph("Los datos crudos se extraen con scripts propios, se validan automáticamente (archivos completos, "
                    "series sin huecos, scripts con SHA-256 sin cambios) y se resumen con la mediana, el mínimo y el máximo. "
                    "El throughput total es la suma de los 30 clientes en cada segundo medido; CPU y RAM se toman solo "
                    "en los segundos con carga TCP.")
    d.add_heading("3. Resultados", 1)
    tabla_resultados(d)
    d.add_heading("4. Discusión", 1)
    hallazgos(d)
    retransmisiones(d)
    for texto in DISCUSION:
        d.add_paragraph(texto)
    d.add_heading("5. Conclusiones", 2)
    lista(d, CONCLUSION)
    d.add_heading("Limitaciones", 2)
    lista(d, LIMITES)
    d.add_heading("Referencias", 1)
    for ref in REFERENCIAS:
        d.add_paragraph(ref)
    d.save(SAL / "Articulo_IMRD.docx")


def manual_despliegue():
    d = nuevo_doc("Manual de despliegue", "Cómo montar el laboratorio de máquinas virtuales")
    d.add_heading("1. Requisitos", 1)
    lista(d, ["Equipo con 16 GB de RAM, procesador con VT-x y unos 30 GB libres.",
              "VirtualBox 7 y Ubuntu Server 24.04 LTS.",
              "Para medir: arrancar Windows sin hipervisor (HypervisorPresent = False) y no encender más de dos VMs."])
    d.add_heading("2. Máquinas virtuales", 1)
    d.add_paragraph("Cada VM lleva el adaptador 1 en modo puente (gestión y tráfico VPN) y el adaptador 2 en red interna.")
    tabla(d, [["VM", "vCPU / RAM", "IP puente", "Paquetes"],
              ["vm-cliente", "4 / 4 GB", "192.168.1.110", "docker.io wireguard-tools python3"],
              ["vm-wireguard", "2 / 4 GB", "192.168.1.120", "wireguard iperf3 nginx python3"]])
    d.add_heading("3. Servidor WireGuard", 1)
    codigo(d, """
sudo apt update && sudo apt install -y wireguard iperf3 nginx python3
umask 077; wg genkey | tee srv.key | wg pubkey > srv.pub
# /etc/wireguard/wg0.conf
[Interface]
Address = 10.0.0.1/24
ListenPort = 51820
PrivateKey = (contenido de srv.key; no se publica)
sudo systemctl enable --now wg-quick@wg0
sudo systemctl stop iperf3.service      # libera el puerto 5201""")
    d.add_paragraph("Nginx solo sirve para marcar el inicio y fin de cada prueba (/etc/nginx/conf.d/vpn_medicion.conf):")
    codigo(d, r"""
log_format vpn_medicion '$time_iso8601\t$remote_addr\t$request_uri\t$status\t$bytes_sent\t$request_time';
server {
    listen 10.0.0.1:80;
    keepalive_timeout 0;
    location /marca/ { access_log /var/log/nginx/vpn_medicion_acceso.log vpn_medicion; return 204; }
}""")
    d.add_heading("4. Cliente y 30 contenedores", 1)
    d.add_paragraph("Copie las carpetas scripts y docker del repositorio (codigo/corrida_30) a /srv/lab en la VM cliente.")
    codigo(d, """
sudo apt install -y docker.io wireguard-tools
sudo /srv/lab/scripts/generar_clientes_wg.sh --endpoint 192.168.1.120:51820 --srv-pub <llave pública del servidor>
# agregue /srv/lab/peers_servidor.conf al wg0.conf del servidor y cárguelo:
sudo wg addconf wg0 peers_servidor.conf
sudo /srv/lab/scripts/contenedores.sh construir
sudo /srv/lab/scripts/contenedores.sh subir 30
sudo /srv/lab/scripts/contenedores.sh estado   # debe responder: 30""")
    d.add_heading("5. OpenVPN", 1)
    d.add_paragraph("VM vm-openvpn (192.168.1.130). Es una instancia propia del laboratorio, sin tocar /etc/openvpn. "
                    "Scripts en codigo/corrida_30/openvpn, copiados a /srv/lab/openvpn en las dos VMs.")
    codigo(d, """
sudo apt install -y openvpn iperf3 nginx
# servidor                                  # cliente
sudo ./ovpn_servidor.sh pki
                                            sudo ./ovpn_clientes.sh solicitudes
# copiar csr/*.csr al servidor (públicos)
sudo ./ovpn_servidor.sh firmar
# copiar ca.crt y certs/*.crt al cliente (públicos; las .key no se copian)
                                            sudo ./ovpn_clientes.sh configurar 192.168.1.130
                                            sudo docker build -f openvpn/Dockerfile -t ovpn-cli:lab docker/
sudo ./ovpn_servidor.sh iniciar
                                            sudo ./ovpn_clientes.sh subir      # 30 de 30""")
    d.add_heading("6. IPsec (strongSwan, IKEv2)", 1)
    d.add_paragraph("VM vm-ipsec (192.168.1.140). El script respalda /etc/ipsec.conf e ipsec.secrets y los restaura con "
                    "\"detener\". Cada contenedor corre su propio charon y recibe una IP virtual 10.9.0.11–40.")
    codigo(d, """
sudo apt install -y strongswan iperf3 nginx
# servidor                                  # cliente
sudo ./ipsec_servidor.sh pki
                                            sudo ./ipsec_clientes.sh solicitudes
# copiar csr/*.csr al servidor
sudo ./ipsec_servidor.sh firmar
# copiar ca.crt y certs/*.crt al cliente
                                            sudo ./ipsec_clientes.sh configurar 192.168.1.140
                                            sudo docker build -t ipsec-cli:lab -f ipsec/Dockerfile .
sudo ./ipsec_servidor.sh iniciar
                                            sudo ./ipsec_clientes.sh subir     # 30 de 30
sudo ./ipsec_servidor.sh detener            # al terminar""")
    d.add_paragraph("Las marcas de tiempo van a 192.168.1.140:80 (IP_MARCA en config_ipsec.env), así que nginx debe escuchar ahí.")
    d.add_heading("7. Seguridad", 1)
    lista(d, ["Las llaves privadas quedan en las VMs; no se copian a Windows ni se suben al repositorio.",
              "Antes de publicar, revisar que no haya llaves, contraseñas ni rutas con nombres de usuario."])
    d.save(SAL / "Manual_Despliegue.docx")


def manual_usuario():
    d = nuevo_doc("Manual de usuario", "Cómo hacer una corrida y ver los resultados")
    d.add_heading("1. Configurar", 1)
    d.add_paragraph("Todo se ajusta en config_sesion.env:")
    tabla(d, [["Parámetro", "Valor usado", "Qué hace"],
              ["NIVELES", "30", "Clientes que generan carga a la vez"],
              ["RONDAS", "10", "Rondas de análisis (además de la ronda 0)"],
              ["DUR_TCP_S / DUR_UDP_S", "15", "Segundos medidos por prueba"],
              ["OMITIR_S", "5", "Segundos iniciales descartados"],
              ["TASA_UDP_TOTAL_MBPS", "200", "Carga UDP total, repartida entre los clientes"],
              ["IP_SRV_TUN", "10.0.0.1", "IP del servidor dentro del túnel"]])
    d.add_heading("2. Ejecutar una sesión", 1)
    codigo(d, """
# servidor
PUERTO_BASE=5200 /srv/lab/scripts/servidor_iperf3.sh iniciar 30
sudo python3 registrador.py --rol servidor --salida recursos_servidor_1hz.csv --nic enp0s3 --tun wg0 &
ping -D -i 0.2 10.0.0.11 > ping_servidor_cliente.txt &
# cliente
sudo python3 registrador.py --rol cliente --salida recursos_cliente_1hz.csv --nic enp0s3 --tun wg0 &
sudo /srv/lab/scripts/correr_sesion.sh /srv/lab/config_sesion.env""")
    d.add_heading("3. Procesar los datos", 1)
    d.add_paragraph("Copie la salida de las dos VMs a datos\\<SESION> y ejecute:")
    codigo(d, """
python scripts\\extraer_concurrencia.py --sesion datos\\<SESION>
python scripts\\validar_sesion.py --sesion datos\\<SESION>
python por_variable.py datos\\<SESION>""")
    d.add_heading("4. Publicar y ver el dashboard", 1)
    codigo(d, """
python herramientas\\publicar_datos.py wireguard <carpeta de la sesión>
python herramientas\\generar_documentos.py
git add -A && git commit -m "Resultados" && git push""")
    d.add_paragraph(f"El dashboard está en {SITIO}dashboard/. La pestaña General compara las medianas; cada pestaña "
                    "de VPN muestra mínimo, mediana, P95, máximo, la serie de throughput y los CSV para descargar.")
    d.add_heading("5. Usarlo en un sistema propio", 1)
    lista(d, ["Cambie las IP, la interfaz de red (--nic) y la del túnel (--tun) por las suyas.",
              "Para otra cantidad de clientes, genere las identidades con --n y ajuste NIVELES y CLIENTES_TOTALES.",
              "Si la VPN cifra o autentica de otra forma, cambie solo la configuración de los contenedores; las pruebas "
              "y el procesamiento no dependen del protocolo."])
    d.save(SAL / "Manual_Usuario.docx")


# ---------------------------------------------------------------- presentación
AZUL = RGBColor(0x1F, 0x4E, 0x79)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
COLORES = {"wireguard": RGBColor(0xB3, 0x26, 0x1E), "openvpn": RGBColor(0xC2, 0x5E, 0x00), "ipsec": RGBColor(0x1D, 0x5F, 0xB8)}


def portada(p):
    s = p.slides.add_slide(p.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = AZUL
    tf = s.shapes.add_textbox(Inches(1), Inches(1.6), Inches(11.3), Inches(4.5)).text_frame
    tf.word_wrap = True
    for i, (texto, tam) in enumerate((("WireGuard · OpenVPN · IPsec", 48), (TITULO, 24), (CURSO, 18), (AUTORES, 20), (UNI, 14))):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.text = texto
        par.font.size = PtP(tam)
        par.font.color.rgb = BLANCO
        par.space_after = PtP(18)


def diapositiva(p, titulo, puntos=()):
    s = p.slides.add_slide(p.slide_layouts[5])
    s.shapes.title.text = titulo
    s.shapes.title.text_frame.paragraphs[0].font.size = PtP(32)
    s.shapes.title.text_frame.paragraphs[0].font.color.rgb = AZUL
    if puntos:
        tf = s.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5)).text_frame
        tf.word_wrap = True
        for i, texto in enumerate(puntos):
            par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            par.text = "•  " + texto
            par.font.size = PtP(22)
            par.space_after = PtP(12)
    return s


def presentacion():
    p = Presentation()
    p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
    portada(p)
    diapositiva(p, "Problema y objetivo", ["¿Qué VPN rinde mejor cuando 30 personas se conectan a la vez?", OBJETIVO])
    diapositiva(p, "Arquitectura", ["1 VM cliente con 30 contenedores Docker, cada uno con identidad propia",
                                    "1 VM por servidor VPN (2 vCPU, 4 GB), encendida de a una",
                                    "Un solo equipo, sin hipervisor de Windows"])
    diapositiva(p, "Procedimiento", ["Por ronda: ping sin carga → TCP → UDP (200 Mbps en total)",
                                     "15 s medidos + 5 s descartados", "Ronda de calentamiento + 10 rondas",
                                     "El servidor registra CPU, RAM y red cada segundo"])
    diapositiva(p, "Variables", [f"{f[0]} ({f[1]}) — {f[2]}" for f in VARIABLES[1:]])
    for nombre, unidad, alto, por_vpn in R:
        s = diapositiva(p, f"{nombre} ({unidad})")
        con = [v for v in VPN if por_vpn[v]]
        g = mejor(alto, por_vpn)
        nota = s.shapes.add_textbox(Inches(0.8), Inches(6.4), Inches(11.7), Inches(0.6)).text_frame
        if alto is None:
            nota.text = "Sin ganador: el uso de CPU depende de cuánto tráfico mueve cada VPN."
        else:
            nota.text = f"{'Más' if alto else 'Menos'} es mejor. " + (f"Mejor mediana: {g}." if g else "[PENDIENTE: faltan corridas]")
        if con:
            datos = CategoryChartData()
            datos.categories = [VPN[v] for v in con]
            datos.add_series(f"Mediana ({unidad})", [round(por_vpn[v][0], 3) for v in con])
            g_ = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(2), Inches(1.7), Inches(9.3), Inches(4.5), datos).chart
            g_.has_legend = False
            g_.plots[0].has_data_labels = True
            g_.value_axis.minimum_scale = 0
            g_.plots[0].data_labels.number_format = "#,##0" if unidad in ("Mbps", "MB") else "0.##"
            g_.plots[0].data_labels.number_format_is_linked = False
            for i, v in enumerate(con):
                punto = g_.plots[0].series[0].points[i].format.fill
                punto.solid()
                punto.fore_color.rgb = COLORES[v]
    diapositiva(p, "Qué significan los resultados", [
        "WireGuard: el más rápido, con la CPU del servidor casi llena",
        "IPsec: la mitad de velocidad, menos CPU y muchas menos retransmisiones",
        "OpenVPN: el más lento y con más latencia; su servidor descartó paquetes",
        "Memoria parecida en las tres: no fue un límite"])
    diapositiva(p, "Conclusiones", CONCLUSION)
    diapositiva(p, "Limitaciones", [LIMITES[i] for i in (0, 1, 2, 3, 4)])
    diapositiva(p, "Evidencias", [f"Dashboard, datos crudos, scripts y manuales: {SITIO}"])
    p.save(SAL / "Presentacion.pptx")


if __name__ == "__main__":
    SAL.mkdir(parents=True, exist_ok=True)
    for f in (informe, imrd, manual_despliegue, manual_usuario, presentacion):
        f()
    print("Generados en", SAL)
    print("Variables con datos:", sum(any(p.values()) for *_, p in R), "de", len(R), "| completo:", COMPLETO)
