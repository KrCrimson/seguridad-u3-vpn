#!/usr/bin/env python3
"""Reparte los datos crudos de una sesión en un CSV por variable de la tesis, sin promediar nada.

Uso: python por_variable.py datos\\<SESION>     ->  datos\\<SESION>\\variables\\*.csv
Dato faltante = NA.
"""
import csv
import glob
import json
import os
import re
import sys

ses = os.path.normpath(sys.argv[1])
nombre = os.path.basename(ses)
sal = os.path.join(ses, "variables")
os.makedirs(sal, exist_ok=True)


def leer(rel):
    ruta = os.path.join(ses, rel)
    if not os.path.exists(ruta):
        print("FALTA", rel)
        return []
    with open(ruta, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def escribir(archivo, columnas, filas):
    with open(os.path.join(sal, archivo), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["sesion"] + columnas)
        for f in filas:
            w.writerow([nombre] + ["NA" if v is None else v for v in f])
    print(f"{archivo}: {len(filas)} filas")


def pruebas(tipo):
    for ruta in sorted(glob.glob(os.path.join(ses, "json", "cliente", tipo + "_r*_c*.json"))):
        r, n, c = map(int, re.search(r"_r(\d+)_N(\d+)_c(\d+)", os.path.basename(ruta)).groups())
        with open(ruta, encoding="utf-8") as fh:
            yield r, n, c, json.load(fh)


thr, ret = [], []
for r, n, c, d in pruebas("tcp"):
    k = 0
    for i in d.get("intervals", []):
        s = i["sum"]
        base = [r, n, c, round(s["start"], 3), round(s["seconds"], 6)]
        om = "SI" if s.get("omitted") else "NO"
        # la etiqueta "start" de iperf3 se corre cuando el primer intervalo medido dura 2 s: se numera por orden
        seg = None if om == "SI" else k
        k += om == "NO"
        thr.append(base + [s["bytes"], s["bits_per_second"], om, seg])
        ret.append(base + [s.get("retransmits"), om])
cab = ["ronda", "concurrencia", "cliente", "segundo_inicio", "duracion_s"]
escribir("1.1_throughput.csv", cab + ["bytes", "bits_por_segundo", "omitido", "segundo_medido"], thr)

jit, per = [], []
for r, n, c, d in pruebas("udp"):
    s = d.get("end", {}).get("sum", {})
    jit.append([r, n, c, s.get("jitter_ms")])
    per.append([r, n, c, s.get("packets"), s.get("lost_packets"), s.get("lost_percent")])

ventanas = []  # (epoch_s, ronda, prueba) según las marcas del servidor
etiq = {}
for f in leer("csv/recursos_servidor_etiquetado.csv"):
    etiq[int(f["epoch_ms"]) // 1000] = f

lat = [["cliente_a_servidor", f["ronda"], f["tipo"], f["seq"], f["ts_epoch"], f["rtt_ms"]] for f in leer("csv/ping.csv")]
ruta = os.path.join(ses, "logs", "servidor", "ping_servidor_cliente.txt")
if os.path.exists(ruta):
    previo = 0
    with open(ruta, encoding="utf-8") as fh:
        for linea in fh:
            m = re.match(r"\[([\d.]+)\].*icmp_seq=(\d+).*time=([\d.]+)", linea)
            if not m:
                continue
            ts, seq, rtt = float(m[1]), int(m[2]), m[3]
            e = etiq.get(int(ts), {})
            for perdido in range(previo + 1, seq):
                lat.append(["servidor_a_cliente", e.get("ronda"), e.get("prueba"), perdido, None, None])
            lat.append(["servidor_a_cliente", e.get("ronda"), e.get("prueba"), seq, m[1], rtt])
            previo = seq
else:
    print("FALTA el ping del servidor")
escribir("1.2_latencia.csv", ["sentido", "ronda", "momento", "secuencia", "epoch_s", "rtt_ms"], lat)
escribir("1.3_jitter.csv", ["ronda", "concurrencia", "cliente", "jitter_ms"], jit)
escribir("1.4_perdida.csv", ["ronda", "concurrencia", "cliente", "paquetes", "perdidos", "perdida_pct"], per)


def del_servidor(rel, archivo, columnas, extra=()):
    filas = []
    for f in leer(rel):
        e = etiq.get(int(f["epoch_s"]), {})
        filas.append([f["epoch_s"], e.get("ronda"), e.get("prueba")] + [f[c] for c in columnas] + [e.get(c) for c in extra])
    escribir(archivo, ["epoch_s", "ronda", "momento"] + list(columnas) + list(extra), filas)


del_servidor("csv/recursos_1hz_servidor.csv", "2.1_cpu_servidor.csv",
             ["cpu_user", "cpu_nice", "cpu_system", "cpu_idle", "cpu_iowait", "cpu_irq", "cpu_softirq", "cpu_steal"],
             ["cpu_total_pct"])
del_servidor("csv/recursos_1hz_servidor.csv", "2.2_ram_servidor.csv", ["ram_total_kb", "ram_disponible_kb"])
escribir("apoyo_retransmisiones_tcp.csv", cab + ["retransmisiones", "omitido"], ret)
red = leer("csv/contadores_red_1hz_servidor.csv")
if red:
    del_servidor("csv/contadores_red_1hz_servidor.csv", "apoyo_errores_red.csv", [c for c in red[0] if c != "epoch_s"])
