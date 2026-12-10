#!/usr/bin/env bash
# generar_clientes_wg.sh — corre en vm-cliente. Crea N identidades WireGuard (una por contenedor).
# Las LLAVES PRIVADAS se quedan en vm-cliente (carpeta claves/, permisos 600). Nunca se copian a Windows ni a los anexos.
# Salidas:
#   $DIR/claves/clienteNN.key       llave privada (solo en esta VM)
#   $DIR/configs/clienteNN.conf     configuración del contenedor NN
#   $DIR/peers_servidor.conf        bloques [Peer] (solo claves PÚBLICAS) para pegar en el servidor
#   $DIR/mapa_clientes.csv          cliente, ip_tunel, huella corta de la llave pública (sha256, 12 caracteres)
set -euo pipefail

N=30
ENDPOINT=""
SRV_PUB=""
DIR="/srv/lab"
IP_BASE="10.0.0."
PRIMERA=11

while [[ $# -gt 0 ]]; do
  case "$1" in
    --n) N="$2"; shift 2 ;;
    --endpoint) ENDPOINT="$2"; shift 2 ;;
    --srv-pub) SRV_PUB="$2"; shift 2 ;;
    --dir) DIR="$2"; shift 2 ;;
    *) echo "ERROR: argumento desconocido: $1" >&2; exit 2 ;;
  esac
done
if [[ -z "$ENDPOINT" || -z "$SRV_PUB" ]]; then
  echo "Uso: generar_clientes_wg.sh --endpoint <IP_servidor>:51820 --srv-pub <llave publica del servidor> [--n 30] [--dir /srv/lab]" >&2
  exit 2
fi
command -v wg >/dev/null || { echo "ERROR: falta wireguard-tools (wg)" >&2; exit 3; }

mkdir -p "$DIR/claves" "$DIR/configs" "$DIR/salida"
chmod 700 "$DIR/claves"
umask 077
: > "$DIR/peers_servidor.conf"
echo "cliente,ip_tunel,huella_llave_publica" > "$DIR/mapa_clientes.csv"
echo "# BEGIN LAB_CONCURRENCIA (generado por generar_clientes_wg.sh)" >> "$DIR/peers_servidor.conf"

for i in $(seq 1 "$N"); do
  nn=$(printf '%02d' "$i")
  ip="${IP_BASE}$((PRIMERA + i - 1))"
  clave_priv="$DIR/claves/cliente${nn}.key"
  if [[ -s "$clave_priv" ]]; then
    echo "AVISO: ya existe $clave_priv, no se regenera" >&2
  else
    wg genkey > "$clave_priv"
  fi
  pub=$(wg pubkey < "$clave_priv")
  cat > "$DIR/configs/cliente${nn}.conf" <<EOF
[Interface]
PrivateKey = $(cat "$clave_priv")
Address = ${ip}/32

[Peer]
PublicKey = ${SRV_PUB}
Endpoint = ${ENDPOINT}
AllowedIPs = ${IP_BASE}0/24
PersistentKeepalive = 25
EOF
  cat >> "$DIR/peers_servidor.conf" <<EOF

[Peer]
# cliente${nn}
PublicKey = ${pub}
AllowedIPs = ${ip}/32
EOF
  huella=$(printf '%s' "$pub" | sha256sum | cut -c1-12)
  echo "cliente${nn},${ip},${huella}" >> "$DIR/mapa_clientes.csv"
done
echo "# END LAB_CONCURRENCIA" >> "$DIR/peers_servidor.conf"
chmod 600 "$DIR"/configs/*.conf
echo "OK: ${N} identidades en $DIR (configs/, claves/, peers_servidor.conf, mapa_clientes.csv)"
