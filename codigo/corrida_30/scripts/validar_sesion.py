#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validar_sesion.py — valida una sesión de concurrencia ANTES de analizarla. Solo biblioteca estándar.

Revisa completitud, integridad y coherencia; no interpreta resultados. Escribe validacion.txt en la carpeta de la
sesión y termina con código 0 (APROBADA) o 1 (RECHAZADA). Los hallazgos "AVISO" no rechazan, pero deben declararse.
Uso: python validar_sesion.py --sesion <carpeta> [--tolerancia-hueco 2.5]
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import re
import sys

from extraer_concurrencia import leer_env


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def leer_csv(ruta):
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sesion", required=True)
    ap.add_argument("--tolerancia-hueco", type=float, default=2.5)
    a = ap.parse_args()
    base = a.sesion
    errores, avisos, ok = [], [], []

    ruta_cfg = os.path.join(base, "config_sesion.env")
    if not os.path.exists(ruta_cfg):
        print("RECHAZADA: falta config_sesion.env")
        return 1
    cfg = leer_env(ruta_cfg)
    niveles = [int(x) for x in cfg["NIVELES"].split(",")]
    rondas = int(cfg["RONDAS"])
    tasa_total = float(cfg["TASA_UDP_TOTAL_MBPS"])
    json_dir = os.path.join(base, "json", "cliente")
    csv_dir = os.path.join(base, "csv")

    # 1) Evidencia de entorno y scripts congelados
    if cfg.get("EVIDENCIA_HIPERVISOR", "PENDIENTE") in ("PENDIENTE", "NA", ""):
        errores.append("EVIDENCIA_HIPERVISOR sin registrar en config_sesion.env")
    elif "False" not in cfg["EVIDENCIA_HIPERVISOR"] and "NEM" in cfg["EVIDENCIA_HIPERVISOR"].upper():
        errores.append("el entorno indica NEM/hipervisor activo: corrida no comparable con las validadas")
    else:
        ok.append("evidencia de hipervisor registrada")
    sums = os.path.join(base, "scripts_usados", "SHA256SUMS.txt")
    if os.path.exists(sums):
        malos = 0
        with open(sums, encoding="utf-8") as fh:
            for linea in fh:
                partes = linea.split()
                if len(partes) == 2:
                    archivo = os.path.join(base, "scripts_usados", partes[1].lstrip("*"))
                    if not os.path.exists(archivo) or sha256(archivo) != partes[0]:
                        malos += 1
        (errores if malos else ok).append("scripts congelados: %s" % ("%d no coinciden con su SHA-256" % malos if malos else "SHA-256 coincide"))
    else:
        errores.append("falta scripts_usados/SHA256SUMS.txt (scripts no congelados)")

    # 2) Completitud de archivos crudos
    faltan = []
    for r in range(0, rondas + 1):
        for n in niveles:
            for prueba in ("tcp", "udp"):
                for c in range(1, n + 1):
                    ruta = os.path.join(json_dir, "%s_r%d_N%d_c%02d.json" % (prueba, r, n, c))
                    if not os.path.exists(ruta) or os.path.getsize(ruta) == 0:
                        faltan.append(os.path.basename(ruta))
            for tipo in ("base", "carga"):
                ruta = os.path.join(json_dir, "ping_%s_r%d_N%d.txt" % (tipo, r, n))
                if not os.path.exists(ruta) or os.path.getsize(ruta) == 0:
                    faltan.append(os.path.basename(ruta))
    if faltan:
        errores.append("faltan %d archivos crudos (ej. %s)" % (len(faltan), ", ".join(faltan[:3])))
    else:
        ok.append("todos los archivos crudos esperados existen")

    # 3) Integridad de cada JSON de iperf3
    ilegibles, con_error, udp_raros, mbps_total = [], [], [], {}
    for ruta in glob.glob(os.path.join(json_dir, "*_r*_N*_c*.json")):
        nombre = os.path.basename(ruta)
        m = re.match(r"(tcp|udp)_r(\d+)_N(\d+)_c(\d+)\.json$", nombre)
        if not m:
            continue
        try:
            with open(ruta, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, json.JSONDecodeError):
            ilegibles.append(nombre)
            continue
        if "error" in d:
            con_error.append(nombre)
            continue
        if m.group(1) == "udp":
            s = d.get("end", {}).get("sum", {})
            pct, jit = s.get("lost_percent"), s.get("jitter_ms")
            if (pct is not None and not 0 <= pct <= 100) or (jit is not None and jit < 0):
                udp_raros.append(nombre)
            bps = s.get("bits_per_second")
            if bps is not None:
                clave = (int(m.group(2)), int(m.group(3)))
                mbps_total[clave] = mbps_total.get(clave, 0) + bps / 1e6
    if ilegibles:
        errores.append("%d JSON ilegibles (ej. %s)" % (len(ilegibles), ilegibles[0]))
    if con_error:
        errores.append("%d pruebas iperf3 terminaron con error (ej. %s)" % (len(con_error), con_error[0]))
    if udp_raros:
        errores.append("%d UDP con pérdida fuera de 0-100 % o jitter negativo (ej. %s)" % (len(udp_raros), udp_raros[0]))
    if not (ilegibles or con_error or udp_raros):
        ok.append("JSON de iperf3 legibles, sin errores y con rangos válidos")
    # La carga ofrecida UDP debe ser ~constante entre niveles (se reparte el total entre N clientes)
    desviados = [(k, round(v, 1)) for k, v in mbps_total.items() if v > tasa_total * 1.15]
    if desviados:
        avisos.append("UDP: %d casos con total medido >115 %% de la tasa ofrecida (ej. %s)" % (len(desviados), desviados[0]))

    # 4) Series de 1 Hz: huecos y cobertura
    for rol in ("servidor", "cliente"):
        filas = leer_csv(os.path.join(csv_dir, "recursos_%s_1hz.csv" % rol))
        if not filas:
            errores.append("falta recursos_%s_1hz.csv o está vacío" % rol)
            continue
        huecos = [float(f["dt_s"]) for f in filas if f["dt_s"] != "NA" and float(f["dt_s"]) > a.tolerancia_hueco]
        na_cpu = sum(1 for f in filas if f["cpu_total_pct"] == "NA")
        if huecos:
            avisos.append("%s: %d huecos de más de %.1f s (máx %.1f s)" % (rol, len(huecos), a.tolerancia_hueco, max(huecos)))
        else:
            ok.append("%s: serie de 1 Hz sin huecos" % rol)
        if na_cpu:
            avisos.append("%s: %d filas sin CPU (NA)" % (rol, na_cpu))
        if rol == "servidor":
            minimo_peers = [int(f["wg_peers_handshake_reciente"]) for f in filas if f["wg_peers_handshake_reciente"] != "NA"]
            esperado = int(cfg.get("CLIENTES_TOTALES", "30"))
            if minimo_peers and min(minimo_peers) < esperado:
                avisos.append("servidor: hubo momentos con solo %d peers con handshake reciente (esperado >= %d)" % (min(minimo_peers), esperado))
            elif minimo_peers:
                ok.append("servidor: siempre >= %d peers con handshake reciente" % esperado)

    # 5) Marcas de tiempo y coherencia de totales
    marcas = leer_csv(os.path.join(csv_dir, "marcas.csv"))
    esperadas = (rondas + 1) * len(niveles) * 3 * 2
    if len(marcas) < esperadas:
        errores.append("marcas del servidor: %d de %d esperadas" % (len(marcas), esperadas))
    else:
        ok.append("marcas de inicio y fin completas")
    resumen = leer_csv(os.path.join(csv_dir, "resumen_por_nivel.csv"))
    if not resumen:
        errores.append("falta resumen_por_nivel.csv (ejecuta extraer_concurrencia.py)")
    ext = leer_csv(os.path.join(csv_dir, "errores_extraccion.csv"))
    if ext:
        errores.append("el extractor reportó %d archivos con problemas" % len(ext))

    # 6) Estado declarado por el orquestador
    estado_ruta = os.path.join(base, "estado_sesion.txt")
    if os.path.exists(estado_ruta):
        with open(estado_ruta, encoding="utf-8") as fh:
            estado = fh.read().strip()
        (ok if estado == "COMPLETA" else errores).append("estado de la sesión: %s" % estado)
    else:
        avisos.append("no hay estado_sesion.txt")

    veredicto = "RECHAZADA" if errores else "APROBADA"
    texto = ["VALIDACION DE SESION %s -> %s" % (cfg.get("SESION", "?"), veredicto), ""]
    texto += ["[OK] " + x for x in ok] + ["[AVISO] " + x for x in avisos] + ["[ERROR] " + x for x in errores]
    with open(os.path.join(base, "validacion.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(texto) + "\n")
    print("\n".join(texto))
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
