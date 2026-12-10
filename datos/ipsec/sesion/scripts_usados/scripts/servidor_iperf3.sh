#!/usr/bin/env bash
# servidor_iperf3.sh — corre en la VM del servidor VPN. Levanta N servidores iperf3 (un puerto por cliente).
#   servidor_iperf3.sh iniciar N       puertos PUERTO_BASE+1 .. PUERTO_BASE+N
#   servidor_iperf3.sh detener         cierra SOLO los iperf3 que levantó este script
#   servidor_iperf3.sh estado
set -uo pipefail

PUERTO_BASE="${PUERTO_BASE:-5200}"
CARPETA="${CARPETA_LOGS:-/tmp/lab_iperf3}"
accion="${1:-}"
mkdir -p "$CARPETA"

case "$accion" in
  iniciar)
    N="${2:?uso: servidor_iperf3.sh iniciar N}"
    "$0" detener >/dev/null 2>&1
    for i in $(seq 1 "$N"); do
      p=$((PUERTO_BASE + i))
      iperf3 -s -p "$p" -D -J -I "$CARPETA/iperf3_$p.pid" --logfile "$CARPETA/iperf3_servidor_$p.json"
    done
    sleep 1
    "$0" estado
    ;;
  detener)
    for pidf in "$CARPETA"/iperf3_*.pid; do
      [[ -f "$pidf" ]] || continue
      kill "$(cat "$pidf")" 2>/dev/null || true
      rm -f "$pidf"
    done
    echo "servidores iperf3 del laboratorio detenidos"
    ;;
  estado)
    n=0
    for pidf in "$CARPETA"/iperf3_*.pid; do
      [[ -f "$pidf" ]] || continue
      kill -0 "$(cat "$pidf")" 2>/dev/null && n=$((n + 1))
    done
    echo "iperf3_servidores_activos=$n"
    ;;
  *)
    echo "Uso: servidor_iperf3.sh iniciar N | detener | estado" >&2
    exit 2
    ;;
esac
