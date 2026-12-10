#!/usr/bin/env bash
# contenedores.sh — corre en vm-cliente. Administra los contenedores wgc01..wgcNN.
#   contenedores.sh construir            construye la imagen wgc:lab desde docker/Dockerfile
#   contenedores.sh subir N              crea y arranca wgc01..wgcN (los que ya existen no se tocan)
#   contenedores.sh estado               cuántos corren y si responden al servidor
#   contenedores.sh bajar                detiene y elimina SOLO los contenedores wgc*
set -uo pipefail

DIR_LAB="${DIR_LAB:-/srv/lab}"
IP_SRV_TUN="${IP_SRV_TUN:-10.0.0.1}"
IMAGEN="wgc:lab"
accion="${1:-}"

nombre() { printf 'wgc%02d' "$1"; }

case "$accion" in
  construir)
    docker build -t "$IMAGEN" "$DIR_LAB/docker"
    ;;
  subir)
    N="${2:?uso: contenedores.sh subir N}"
    for i in $(seq 1 "$N"); do
      n=$(nombre "$i"); nn=$(printf '%02d' "$i")
      if docker ps -a --format '{{.Names}}' | grep -qx "$n"; then
        docker start "$n" >/dev/null 2>&1 || true
        continue
      fi
      docker run -d --name "$n" --hostname "$n" --cap-add NET_ADMIN \
        -v "$DIR_LAB/configs/cliente${nn}.conf:/etc/wireguard/wg0.conf:ro" \
        -v "$DIR_LAB/salida:/salida" "$IMAGEN" >/dev/null || echo "FALLO al crear $n"
    done
    docker ps --filter "name=wgc" --format '{{.Names}}' | wc -l
    ;;
  estado)
    corriendo=$(docker ps --filter "name=wgc" --format '{{.Names}}' | wc -l)
    echo "contenedores_corriendo=$corriendo"
    ok=0
    for n in $(docker ps --filter "name=wgc" --format '{{.Names}}' | sort); do
      if docker exec "$n" ping -c1 -W2 "$IP_SRV_TUN" >/dev/null 2>&1; then
        ok=$((ok + 1))
      else
        echo "SIN_RESPUESTA $n"
      fi
    done
    echo "responden_al_servidor=$ok"
    ;;
  bajar)
    docker ps -a --filter "name=wgc" --format '{{.Names}}' | xargs -r docker rm -f >/dev/null
    echo "contenedores wgc* eliminados"
    ;;
  *)
    echo "Uso: contenedores.sh construir | subir N | estado | bajar" >&2
    exit 2
    ;;
esac
