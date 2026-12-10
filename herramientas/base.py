"""Datos y cálculos comunes de los documentos (mismas definiciones que el dashboard)."""
import csv
import statistics
from functools import lru_cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITIO = "https://krcrimson.github.io/seguridad-u3-vpn/"
REPO = "https://github.com/KrCrimson/seguridad-u3-vpn"
EVID = SITIO + "evidencias/"
VPN = {"wireguard": "WireGuard", "openvpn": "OpenVPN", "ipsec": "IPsec"}
COLOR = {"wireguard": "#b3261e", "openvpn": "#c25e00", "ipsec": "#1d5fb8"}
SRV_VM = {"wireguard": "vm-wireguard", "openvpn": "vm-openvpn", "ipsec": "vm-ipsec"}
AUTORES = ["Sebastian Rodrigo Arce Bracamonte", "Mario Antonio Flores Ramos"]
TITULO = "Rendimiento de WireGuard, OpenVPN e IPsec con 30 conexiones concurrentes"


@lru_cache(maxsize=None)
def leer(vpn, archivo):
    ruta = RAIZ / "datos" / vpn / "variables" / f"{archivo}.csv"
    with ruta.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def util(f):
    return f["ronda"] not in ("0", "NA")


def numeros(filas, col):
    return [float(f[col]) for f in filas if f[col] not in ("NA", "")]


def medidos(filas):
    return [f for f in filas if util(f) and f["omitido"] == "NO"]


def por_segundo(vpn):
    """[(ronda, Mbps)] sumando los 30 clientes en cada segundo medido."""
    suma = {}
    for f in medidos(leer(vpn, "1.1_throughput")):
        k = (int(f["ronda"]), int(f["segundo_medido"]))
        suma[k] = suma.get(k, 0) + float(f["bits_por_segundo"]) / 1e6
    return [(k[0], suma[k]) for k in sorted(suma)]


def por_cliente(vpn):
    b, t = {}, {}
    for f in medidos(leer(vpn, "1.1_throughput")):
        c = int(f["cliente"])
        b[c] = b.get(c, 0) + float(f["bytes"])
        t[c] = t.get(c, 0) + float(f["duracion_s"])
    return [b[c] * 8 / t[c] / 1e6 for c in sorted(b)]


def bajo_carga(filas, momento="tcp"):
    grupos = {}
    for f in filas:
        if util(f) and f["momento"] == momento:
            grupos.setdefault(f["ronda"], []).append(f)
    return [f for g in grupos.values() for f in g[9:-2]]


def ping(vpn, momento):
    return [f for f in leer(vpn, "1.2_latencia")
            if util(f) and f["sentido"] == "servidor_a_cliente" and f["momento"] == momento]


def retrans_ronda(vpn):
    r = {}
    for f in medidos(leer(vpn, "apoyo_retransmisiones_tcp")):
        if f["retransmisiones"] != "NA":
            r[int(f["ronda"])] = r.get(int(f["ronda"]), 0) + int(f["retransmisiones"])
    return [r[k] for k in sorted(r)]


def muestras(vpn, clave):
    if clave == "thr":
        return [v for _, v in por_segundo(vpn)]
    if clave in ("lat", "latu", "base"):
        return numeros(ping(vpn, {"lat": "tcp", "latu": "udp", "base": "pingbase"}[clave]), "rtt_ms")
    if clave == "jit":
        return numeros([f for f in leer(vpn, "1.3_jitter") if util(f)], "jitter_ms")
    if clave == "per":
        return numeros([f for f in leer(vpn, "1.4_perdida") if util(f)], "perdida_pct")
    if clave == "cli":
        return por_cliente(vpn)
    if clave == "cpu":
        return numeros(bajo_carga(leer(vpn, "2.1_cpu_servidor")), "cpu_total_pct")
    if clave == "cpuu":
        return numeros(bajo_carga(leer(vpn, "2.1_cpu_servidor"), "udp"), "cpu_total_pct")
    if clave == "ram":
        return [(float(f["ram_total_kb"]) - float(f["ram_disponible_kb"])) / 1024
                for f in bajo_carga(leer(vpn, "2.2_ram_servidor")) if f["ram_total_kb"] != "NA"]
    if clave == "ret":
        return retrans_ronda(vpn)
    raise KeyError(clave)


def cuantil(datos, p):
    s = sorted(datos)
    i = (len(s) - 1) * p
    b = int(i)
    return s[b] + (s[min(b + 1, len(s) - 1)] - s[b]) * (i - b)


def med(vpn, clave):
    return statistics.median(muestras(vpn, clave))


def fmt(x):
    if x >= 1000:
        return f"{x:,.0f}".replace(",", " ")
    if x >= 100:
        return f"{x:.0f}"
    if x >= 10:
        return f"{x:.1f}".replace(".", ",")
    return f"{x:.2f}".replace(".", ",")


def pings_perdidos(vpn):
    p = ping(vpn, "tcp")
    return sum(f["rtt_ms"] == "NA" for f in p), len(p)


def contador_delta(vpn, columna):
    """Cuánto creció un contador acumulado del servidor entre el inicio y el fin de la sesión."""
    v = [int(f[columna]) for f in leer(vpn, "apoyo_errores_red") if f[columna] != "NA"]
    return v[-1] - v[0] if v else None
