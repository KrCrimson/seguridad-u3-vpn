#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""registrador.py — una fila por segundo con el estado de la máquina. Solo biblioteca estándar.

Corre en el SERVIDOR VPN (rol servidor) y en la VM CLIENTE (rol cliente) durante toda la sesión.
Lo que no se puede leer se escribe NA, nunca 0. Cada fila trae dt_s (tiempo real desde la fila anterior)
para detectar huecos. Las tasas por segundo se calculan con la diferencia de contadores del kernel.

Uso:
  sudo nice -n -10 python3 registrador.py --rol servidor --salida recursos_servidor_1hz.csv --nic enp0s3 --tun wg0
  sudo nice -n -10 python3 registrador.py --rol cliente  --salida recursos_cliente_1hz.csv  --nic enp0s3 --tun wg0
Se detiene con Ctrl+C o con SIGTERM.
"""
import argparse
import csv
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone

COLUMNAS = [
    "ts_utc", "epoch_ms", "dt_s",
    "cpu_total_pct", "cpu_user_pct", "cpu_system_pct", "cpu_idle_pct", "cpu_iowait_pct",
    "cpu_irq_pct", "cpu_softirq_pct", "cpu_steal_pct",
    "ram_total_mb", "ram_usada_mb", "ram_disponible_mb", "swap_usada_mb", "carga_1min",
    "ctx_cambios_s", "interrupciones_s",
    "nic_rx_mbps", "nic_tx_mbps", "nic_rx_err_s", "nic_rx_drop_s", "nic_tx_err_s", "nic_tx_drop_s",
    "tun_rx_mbps", "tun_tx_mbps", "tun_rx_err_s", "tun_rx_drop_s", "tun_tx_err_s", "tun_tx_drop_s",
    "udp_entrada_s", "udp_errores_s", "udp_rcvbuf_err_s", "udp_sndbuf_err_s",
    "tcp_retrans_s", "tcp_segs_salida_s",
    "iperf3_procesos", "iperf3_cpu_pct_del_total",
    "wg_peers", "wg_peers_handshake_reciente",
]

# Contadores CRUDOS (acumulados, sin calcular), con las columnas de las fichas de medición.
CRUDO_REC = ["epoch_s", "cpu_user", "cpu_nice", "cpu_system", "cpu_idle", "cpu_iowait", "cpu_irq", "cpu_softirq",
             "cpu_steal", "ram_total_kb", "ram_disponible_kb", "proceso_vpn", "proceso_vpn_rss_kb",
             "tcp_retrans_segs_ctr", "nic_rx_bytes_ctr", "nic_tx_bytes_ctr", "tun_rx_bytes_ctr", "tun_tx_bytes_ctr"]
CAMPOS_IF = ["rx_errs", "rx_drop", "rx_fifo", "tx_errs", "tx_drop", "tx_fifo", "tx_colls"]
CRUDO_RED = (["epoch_s"] + [pref + "_" + c + "_ctr" for pref in ("nic", "tun") for c in CAMPOS_IF] +
             ["udp_in_datagrams_ctr", "udp_in_errors_ctr", "udp_rcvbuf_errors_ctr", "udp_sndbuf_errors_ctr",
              "tcp_retrans_segs_ctr"])

PARAR = False


def _parar(*_):
    global PARAR
    PARAR = True


def leer(ruta):
    try:
        with open(ruta, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def leer_cpu():
    """Jiffies acumulados de todos los CPU: user nice system idle iowait irq softirq steal."""
    txt = leer("/proc/stat")
    if not txt:
        return None, None, None
    ctx = intr = None
    cpu = None
    for linea in txt.splitlines():
        partes = linea.split()
        if partes[0] == "cpu":
            cpu = [int(x) for x in partes[1:9]]
        elif partes[0] == "ctxt":
            ctx = int(partes[1])
        elif partes[0] == "intr":
            intr = int(partes[1])
    return cpu, ctx, intr


def leer_memoria():
    txt = leer("/proc/meminfo")
    if not txt:
        return None
    datos = {}
    for linea in txt.splitlines():
        k, _, v = linea.partition(":")
        datos[k] = int(v.split()[0])
    total = datos.get("MemTotal")
    disp = datos.get("MemAvailable")
    swap_t, swap_l = datos.get("SwapTotal", 0), datos.get("SwapFree", 0)
    if total is None or disp is None:
        return None
    return total / 1024.0, (total - disp) / 1024.0, disp / 1024.0, (swap_t - swap_l) / 1024.0


def leer_interfaz(nombre):
    """Acumulados de /proc/net/dev: rx_bytes rx_err rx_drop tx_bytes tx_err tx_drop rx_fifo tx_fifo tx_colls."""
    txt = leer("/proc/net/dev")
    if not txt or not nombre:
        return None
    for linea in txt.splitlines():
        if ":" not in linea:
            continue
        iface, _, resto = linea.partition(":")
        if iface.strip() == nombre:
            c = [int(x) for x in resto.split()]
            return c[0], c[2], c[3], c[8], c[10], c[11], c[4], c[12], c[13]
    return None


def leer_snmp():
    """Contadores UDP y TCP de /proc/net/snmp."""
    txt = leer("/proc/net/snmp")
    if not txt:
        return None
    tablas = {}
    lineas = txt.splitlines()
    for i in range(0, len(lineas) - 1, 2):
        nombres = lineas[i].split()
        valores = lineas[i + 1].split()
        if nombres[0] == valores[0]:
            tablas[nombres[0].rstrip(":")] = dict(zip(nombres[1:], [int(v) for v in valores[1:]]))
    udp, tcp = tablas.get("Udp", {}), tablas.get("Tcp", {})
    return (udp.get("InDatagrams"), udp.get("InErrors"), udp.get("RcvbufErrors"), udp.get("SndbufErrors"),
            tcp.get("RetransSegs"), tcp.get("OutSegs"))


def leer_iperf3():
    """Procesos iperf3 y su tiempo de CPU acumulado (jiffies utime+stime)."""
    n, jiffies = 0, 0
    try:
        carpetas = [d for d in os.listdir("/proc") if d.isdigit()]
    except OSError:
        return None, None
    for pid in carpetas:
        comm = leer("/proc/%s/comm" % pid)
        if comm is None or comm.strip() != "iperf3":
            continue
        stat = leer("/proc/%s/stat" % pid)
        if not stat:
            continue
        resto = stat.rsplit(")", 1)[-1].split()
        try:
            jiffies += int(resto[11]) + int(resto[12])
            n += 1
        except (IndexError, ValueError):
            continue
    return n, jiffies


def leer_wg(tun):
    """Número de peers y cuántos tuvieron handshake en los últimos 180 s."""
    try:
        salida = subprocess.run(["wg", "show", tun, "latest-handshakes"], capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None, None
    if salida.returncode != 0:
        return None, None
    ahora = time.time()
    peers = recientes = 0
    for linea in salida.stdout.splitlines():
        partes = linea.split()
        if len(partes) != 2:
            continue
        peers += 1
        if int(partes[1]) > 0 and ahora - int(partes[1]) <= 180:
            recientes += 1
    return peers, recientes


def leer_proceso_vpn():
    """Nombre y memoria residente (kB) del proceso VPN. WireGuard vive en el núcleo: NA."""
    try:
        carpetas = [d for d in os.listdir("/proc") if d.isdigit()]
    except OSError:
        return None, None
    for pid in carpetas:
        comm = (leer("/proc/%s/comm" % pid) or "").strip()
        if comm in ("openvpn", "charon", "charon-systemd"):
            for linea in (leer("/proc/%s/status" % pid) or "").splitlines():
                if linea.startswith("VmRSS:"):
                    return comm, int(linea.split()[1])
    return None, None


def filas_crudas(t, cpu, mem, nic, tun, snmp):
    """Dos filas con los contadores tal como los entrega el núcleo."""
    x = lambda v: "NA" if v is None else v
    kb = (None, None) if not mem else (int(mem[0] * 1024), int(mem[2] * 1024))
    vpn = leer_proceso_vpn()
    retrans = snmp[4] if snmp else None
    rec = ([int(t)] + [x(v) for v in (cpu or [None] * 8)] + [x(v) for v in kb + vpn] + [x(retrans)] +
           [x(i[k] if i else None) for i in (nic, tun) for k in (0, 3)])
    red = ([int(t)] + [x(i[k] if i else None) for i in (nic, tun) for k in (1, 2, 6, 4, 5, 7, 8)] +
           [x(snmp[k] if snmp else None) for k in (0, 1, 2, 3, 4)])
    return rec, red


def abrir_csv(ruta, columnas):
    nuevo = not os.path.exists(ruta) or os.path.getsize(ruta) == 0
    fh = open(ruta, "a", encoding="utf-8", newline="")
    w = csv.writer(fh, lineterminator="\n")
    if nuevo:
        w.writerow(columnas)
        fh.flush()
    return fh, w


def na(valor, formato="%.3f"):
    return "NA" if valor is None else formato % valor


def tasa(actual, previo, dt):
    if actual is None or previo is None or dt <= 0:
        return None
    return (actual - previo) / dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rol", choices=["servidor", "cliente"], required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--nic", default="")
    ap.add_argument("--tun", default="wg0")
    ap.add_argument("--periodo", type=float, default=1.0)
    a = ap.parse_args()

    signal.signal(signal.SIGINT, _parar)
    signal.signal(signal.SIGTERM, _parar)

    fh, w = abrir_csv(a.salida, COLUMNAS)
    carpeta = os.path.dirname(os.path.abspath(a.salida))
    fh_rec, w_rec = abrir_csv(os.path.join(carpeta, "recursos_1hz_%s.csv" % a.rol), CRUDO_REC)
    fh_red, w_red = abrir_csv(os.path.join(carpeta, "contadores_red_1hz_%s.csv" % a.rol), CRUDO_RED)

    previo = None
    siguiente = time.monotonic()
    t_prev = None
    while not PARAR:
        t = time.time()
        cpu, ctx, intr = leer_cpu()
        nic = leer_interfaz(a.nic)
        tun = leer_interfaz(a.tun)
        snmp = leer_snmp()
        n_ip, j_ip = leer_iperf3()
        mem = leer_memoria()
        peers, rec = leer_wg(a.tun) if a.rol == "servidor" else (None, None)
        try:
            carga = os.getloadavg()[0]
        except OSError:
            carga = None

        rec_crudo, red_crudo = filas_crudas(t, cpu, mem, nic, tun, snmp)
        w_rec.writerow(rec_crudo)
        w_red.writerow(red_crudo)
        fh_rec.flush()
        fh_red.flush()

        if previo is not None and t_prev is not None:
            dt = t - t_prev
            p = previo
            fila = {"ts_utc": datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                    "epoch_ms": int(t * 1000), "dt_s": "%.3f" % dt}
            if cpu and p["cpu"]:
                d = [x - y for x, y in zip(cpu, p["cpu"])]
                total = sum(d) or 1
                user, nice, sistema, idle, iow, irq, soft, steal = d
                fila.update(cpu_total_pct=na(100.0 * (total - idle - iow) / total), cpu_user_pct=na(100.0 * (user + nice) / total),
                            cpu_system_pct=na(100.0 * sistema / total), cpu_idle_pct=na(100.0 * idle / total),
                            cpu_iowait_pct=na(100.0 * iow / total), cpu_irq_pct=na(100.0 * irq / total),
                            cpu_softirq_pct=na(100.0 * soft / total), cpu_steal_pct=na(100.0 * steal / total))
                if j_ip is not None and p["j_ip"] is not None:
                    fila["iperf3_cpu_pct_del_total"] = na(100.0 * max(0, j_ip - p["j_ip"]) / total)
            if mem:
                fila.update(ram_total_mb=na(mem[0], "%.1f"), ram_usada_mb=na(mem[1], "%.1f"),
                            ram_disponible_mb=na(mem[2], "%.1f"), swap_usada_mb=na(mem[3], "%.1f"))
            fila["carga_1min"] = na(carga, "%.2f")
            fila["ctx_cambios_s"] = na(tasa(ctx, p["ctx"], dt), "%.0f")
            fila["interrupciones_s"] = na(tasa(intr, p["intr"], dt), "%.0f")
            for pref, act, ant in (("nic", nic, p["nic"]), ("tun", tun, p["tun"])):
                if act and ant:
                    fila[pref + "_rx_mbps"] = na((act[0] - ant[0]) * 8 / dt / 1e6)
                    fila[pref + "_tx_mbps"] = na((act[3] - ant[3]) * 8 / dt / 1e6)
                    fila[pref + "_rx_err_s"] = na((act[1] - ant[1]) / dt, "%.2f")
                    fila[pref + "_rx_drop_s"] = na((act[2] - ant[2]) / dt, "%.2f")
                    fila[pref + "_tx_err_s"] = na((act[4] - ant[4]) / dt, "%.2f")
                    fila[pref + "_tx_drop_s"] = na((act[5] - ant[5]) / dt, "%.2f")
            if snmp and p["snmp"]:
                nombres = ["udp_entrada_s", "udp_errores_s", "udp_rcvbuf_err_s", "udp_sndbuf_err_s", "tcp_retrans_s", "tcp_segs_salida_s"]
                for nombre, x, y in zip(nombres, snmp, p["snmp"]):
                    fila[nombre] = na(tasa(x, y, dt), "%.1f")
            fila["iperf3_procesos"] = "NA" if n_ip is None else n_ip
            fila["wg_peers"] = "NA" if peers is None else peers
            fila["wg_peers_handshake_reciente"] = "NA" if rec is None else rec
            w.writerow([fila.get(c, "NA") for c in COLUMNAS])
            fh.flush()

        previo = {"cpu": cpu, "ctx": ctx, "intr": intr, "nic": nic, "tun": tun, "snmp": snmp, "j_ip": j_ip}
        t_prev = t
        siguiente += a.periodo
        espera = siguiente - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        else:
            siguiente = time.monotonic()
    for archivo in (fh, fh_rec, fh_red):
        archivo.close()


if __name__ == "__main__":
    sys.exit(main())
