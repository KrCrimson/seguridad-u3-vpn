#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extraer_concurrencia.py — convierte los datos CRUDOS de una sesión en tablas CSV por muestra. Solo biblioteca estándar.

Entrada (carpeta de la sesión, ya copiada a Windows):
  config_sesion.env
  json/cliente/tcp_rR_NN_cCC.json, udp_rR_NN_cCC.json, ping_base_rR_NN.txt, ping_carga_rR_NN.txt
  logs/servidor/nginx_marcas.log        (marcas /marca/ini_rR_NN_prueba y /marca/fin_...; reloj del SERVIDOR)
  csv/recursos_servidor_1hz.csv, csv/recursos_cliente_1hz.csv   (salida de registrador.py)
  bitacora_cliente.csv                  (reloj del CLIENTE)
Salida en csv/ (los datos crudos NO se editan; estas tablas se pueden regenerar siempre):
  tcp_por_cliente, udp_por_cliente, intervalos_1s, ping, marcas,
  recursos_servidor_etiquetado, recursos_cliente_etiquetado, resumen_por_nivel
Dato faltante = NA, nunca 0.
Uso: python extraer_concurrencia.py --sesion <carpeta>
"""
import argparse
import csv
import glob
import json
import os
import re
import statistics
import sys
from datetime import datetime, timezone


def leer_env(ruta):
    datos = {}
    with open(ruta, encoding="utf-8") as fh:
        for linea in fh:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            k, _, v = linea.partition("=")
            datos[k.strip()] = v.strip()
    return datos


def num(v, dec=3):
    if v is None or v == "":
        return "NA"
    if isinstance(v, float):
        return ("%." + str(dec) + "f") % v
    return str(v)


def escribir(ruta, cabecera, filas):
    with open(ruta, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cabecera)
        w.writerows(filas)


def a_epoch(texto):
    """ISO 8601 con o sin zona -> segundos Unix (UTC)."""
    t = texto.strip().replace("Z", "+00:00")
    d = datetime.fromisoformat(t)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def meta_archivo(nombre):
    m = re.match(r"(tcp|udp)_r(\d+)_N(\d+)_c(\d+)\.json$", nombre)
    return (m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))) if m else None


def tipo_ronda(r):
    return "calentamiento" if r == 0 else "analisis"


def procesar_iperf(sesion, carpeta, csv_dir):
    tcp, udp, intervalos, errores = [], [], [], []
    for ruta in sorted(glob.glob(os.path.join(carpeta, "*_r*_N*_c*.json"))):
        nombre = os.path.basename(ruta)
        meta = meta_archivo(nombre)
        if not meta:
            continue
        prueba, r, n, c = meta
        try:
            with open(ruta, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, json.JSONDecodeError) as e:
            errores.append((nombre, "JSON_ILEGIBLE:" + str(e)[:60]))
            continue
        if "error" in d:
            errores.append((nombre, "IPERF3_ERROR:" + str(d["error"])[:80]))
            continue
        fin = d.get("end", {})
        if prueba == "tcp":
            recibido = fin.get("sum_received", {})
            enviado = fin.get("sum_sent", {})
            flujo = (fin.get("streams") or [{}])[0].get("sender", {})
            tcp.append([sesion, r, tipo_ronda(r), n, c,
                        num(recibido.get("bits_per_second", None) and recibido["bits_per_second"] / 1e6),
                        num(enviado.get("bits_per_second", None) and enviado["bits_per_second"] / 1e6),
                        num(enviado.get("retransmits")), num(flujo.get("mean_rtt") and flujo["mean_rtt"] / 1000.0),
                        num(flujo.get("max_rtt") and flujo["max_rtt"] / 1000.0), num(recibido.get("seconds"))])
        else:
            s = fin.get("sum", {})
            udp.append([sesion, r, tipo_ronda(r), n, c,
                        num(s.get("bits_per_second", None) and s["bits_per_second"] / 1e6), num(s.get("jitter_ms")),
                        num(s.get("packets")), num(s.get("lost_packets")), num(s.get("lost_percent")),
                        num(s.get("seconds"))])
        for k, iv in enumerate(d.get("intervals", []), 1):
            sm = iv.get("sum", {})
            intervalos.append([sesion, prueba, r, n, c, k, num(sm.get("bits_per_second", None) and sm["bits_per_second"] / 1e6),
                               num(sm.get("retransmits")), num(sm.get("jitter_ms")), num(sm.get("lost_packets")),
                               "SI" if sm.get("omitted") else "NO"])
    escribir(os.path.join(csv_dir, "tcp_por_cliente.csv"),
             ["sesion", "ronda", "tipo_ronda", "nivel", "cliente", "mbps_recibido", "mbps_enviado", "retransmisiones",
              "rtt_medio_ms", "rtt_max_ms", "duracion_s"], tcp)
    escribir(os.path.join(csv_dir, "udp_por_cliente.csv"),
             ["sesion", "ronda", "tipo_ronda", "nivel", "cliente", "mbps", "jitter_ms", "paquetes", "perdidos",
              "perdida_pct", "duracion_s"], udp)
    escribir(os.path.join(csv_dir, "intervalos_1s.csv"),
             ["sesion", "prueba", "ronda", "nivel", "cliente", "segundo", "mbps", "retransmisiones", "jitter_ms",
              "perdidos", "omitido"], intervalos)
    escribir(os.path.join(csv_dir, "errores_extraccion.csv"), ["archivo", "problema"], errores)
    return tcp, udp, errores


def procesar_ping(sesion, carpeta, csv_dir):
    filas = []
    patron = re.compile(r"^\[(\d+\.\d+)\].*icmp_seq=(\d+).*time=([\d.]+) ms")
    for ruta in sorted(glob.glob(os.path.join(carpeta, "ping_*_r*_N*.txt"))):
        m = re.match(r"ping_(base|carga)_r(\d+)_N(\d+)\.txt$", os.path.basename(ruta))
        if not m:
            continue
        tipo, r, n = m.group(1), int(m.group(2)), int(m.group(3))
        with open(ruta, encoding="utf-8", errors="replace") as fh:
            for linea in fh:
                g = patron.match(linea)
                if g:
                    filas.append([sesion, tipo, r, n, int(g.group(2)), g.group(1), g.group(3)])
    escribir(os.path.join(csv_dir, "ping.csv"), ["sesion", "tipo", "ronda", "nivel", "seq", "ts_epoch", "rtt_ms"], filas)
    return filas


def procesar_marcas(sesion, log, csv_dir):
    """Una marca por línea de nginx: tiempo<TAB>ip<TAB>/marca/ini_r3_N10_tcp<TAB>estado<TAB>bytes<TAB>tiempo_peticion."""
    filas, ventanas = [], {}
    if os.path.exists(log):
        with open(log, encoding="utf-8", errors="replace") as fh:
            for linea in fh:
                partes = linea.rstrip("\n").split("\t")
                if len(partes) < 3:
                    continue
                m = re.search(r"/marca/(ini|fin)_r(\d+)_N(\d+)_(\w+)", partes[2])
                if not m:
                    continue
                ev, r, n, prueba = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
                t = a_epoch(partes[0])
                filas.append([sesion, ev, r, n, prueba, partes[0], "%.3f" % t])
                ventanas.setdefault((r, n, prueba), {})[ev] = t
    escribir(os.path.join(csv_dir, "marcas.csv"), ["sesion", "evento", "ronda", "nivel", "prueba", "hora_servidor", "epoch"], filas)
    return {k: (v["ini"], v["fin"]) for k, v in ventanas.items() if "ini" in v and "fin" in v}


def ventanas_cliente(ruta_bitacora):
    ventanas = {}
    if os.path.exists(ruta_bitacora):
        with open(ruta_bitacora, encoding="utf-8") as fh:
            for fila in csv.DictReader(fh):
                ventanas[(int(fila["ronda"]), int(fila["nivel"]), fila["prueba"])] = (
                    a_epoch(fila["hora_inicio_utc"]), a_epoch(fila["hora_fin_utc"]))
    return ventanas


def etiquetar(ruta_entrada, ruta_salida, ventanas):
    """Agrega ronda, nivel y prueba a cada fila de 1 Hz según la ventana en la que cae; fuera de ventana = reposo."""
    if not os.path.exists(ruta_entrada):
        return []
    ordenadas = sorted(ventanas.items(), key=lambda kv: kv[1][0])
    salida = []
    with open(ruta_entrada, encoding="utf-8") as fh:
        lector = csv.reader(fh)
        cab = next(lector)
        i_ms = cab.index("epoch_ms")
        for fila in lector:
            t = int(fila[i_ms]) / 1000.0
            etiqueta = ("NA", "NA", "reposo")
            for (r, n, prueba), (ini, fin) in ordenadas:
                if ini <= t <= fin:
                    etiqueta = (r, n, prueba)
                    break
            salida.append(fila + [str(etiqueta[0]), str(etiqueta[1]), etiqueta[2]])
    escribir(ruta_salida, cab + ["ronda", "nivel", "prueba"], salida)
    return [dict(zip(cab + ["ronda", "nivel", "prueba"], f)) for f in salida]


def media(valores):
    v = [float(x) for x in valores if x not in ("NA", "", None)]
    return statistics.fmean(v) if v else None


def maximo(valores):
    v = [float(x) for x in valores if x not in ("NA", "", None)]
    return max(v) if v else None


def resumen_por_nivel(sesion, tcp, udp, srv, cli, csv_dir):
    """Tabla DERIVADA (una fila por ronda, nivel y prueba) para revisar rápido; la verdad está en los CSV por muestra."""
    filas = []
    grupos = {}
    for f in tcp:
        grupos.setdefault((f[1], f[3], "tcp"), []).append(f)
    for f in udp:
        grupos.setdefault((f[1], f[3], "udp"), []).append(f)
    for (r, n, prueba), fs in sorted(grupos.items()):
        if prueba == "tcp":
            mbps = [float(f[5]) for f in fs if f[5] != "NA"]
            retr = [float(f[7]) for f in fs if f[7] != "NA"]
            jit = perd = None
        else:
            mbps = [float(f[5]) for f in fs if f[5] != "NA"]
            jit = media([f[6] for f in fs])
            perd = media([f[9] for f in fs])
            retr = []
        en_srv = [x for x in srv if x["ronda"] == str(r) and x["nivel"] == str(n) and x["prueba"] == prueba]
        en_cli = [x for x in cli if x["ronda"] == str(r) and x["nivel"] == str(n) and x["prueba"] == prueba]
        filas.append([sesion, r, tipo_ronda(r), n, prueba, len(fs),
                      num(sum(mbps) if mbps else None), num(media(mbps)), num(min(mbps) if mbps else None),
                      num(max(mbps) if mbps else None), num(sum(retr) if retr else None), num(jit), num(perd),
                      num(media([x["cpu_total_pct"] for x in en_srv])), num(maximo([x["cpu_total_pct"] for x in en_srv])),
                      num(media([x["ram_usada_mb"] for x in en_srv]), 1),
                      num(media([x["iperf3_cpu_pct_del_total"] for x in en_srv])),
                      num(media([x["cpu_total_pct"] for x in en_cli])), num(maximo([x["cpu_total_pct"] for x in en_cli]))])
    escribir(os.path.join(csv_dir, "resumen_por_nivel.csv"),
             ["sesion", "ronda", "tipo_ronda", "nivel", "prueba", "clientes_con_dato", "mbps_total", "mbps_medio_por_cliente",
              "mbps_min_cliente", "mbps_max_cliente", "retransmisiones_total", "jitter_medio_ms", "perdida_media_pct",
              "cpu_servidor_media_pct", "cpu_servidor_max_pct", "ram_servidor_media_mb", "cpu_iperf3_servidor_media_pct",
              "cpu_cliente_media_pct", "cpu_cliente_max_pct"], filas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sesion", required=True)
    a = ap.parse_args()
    base = a.sesion
    cfg = leer_env(os.path.join(base, "config_sesion.env"))
    sesion = cfg.get("SESION", os.path.basename(os.path.normpath(base)))
    csv_dir = os.path.join(base, "csv")
    os.makedirs(csv_dir, exist_ok=True)
    tcp, udp, errores = procesar_iperf(sesion, os.path.join(base, "json", "cliente"), csv_dir)
    ping = procesar_ping(sesion, os.path.join(base, "json", "cliente"), csv_dir)
    v_srv = procesar_marcas(sesion, os.path.join(base, "logs", "servidor", "nginx_marcas.log"), csv_dir)
    v_cli = ventanas_cliente(os.path.join(base, "bitacora_cliente.csv"))
    srv = etiquetar(os.path.join(csv_dir, "recursos_servidor_1hz.csv"), os.path.join(csv_dir, "recursos_servidor_etiquetado.csv"), v_srv)
    cli = etiquetar(os.path.join(csv_dir, "recursos_cliente_1hz.csv"), os.path.join(csv_dir, "recursos_cliente_etiquetado.csv"), v_cli)
    resumen_por_nivel(sesion, tcp, udp, srv, cli, csv_dir)
    print("tcp=%d udp=%d ping=%d marcas_ventanas=%d filas_srv=%d filas_cli=%d errores=%d"
          % (len(tcp), len(udp), len(ping), len(v_srv), len(srv), len(cli), len(errores)))


if __name__ == "__main__":
    sys.exit(main())
