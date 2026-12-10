#!/usr/bin/env bash
# ovpn_clientes.sh — en vm-cliente (con sudo). 30 contenedores (wgc01..wgc30, mismos nombres que usa el orquestador)
# y un cliente en el propio host (cliente00) para las marcas de tiempo. Las llaves privadas no salen de esta VM.
#   solicitudes              crea 31 llaves y sus solicitudes en $DIR/csr
#   configurar IP_SERVIDOR   necesita $DIR/ca.crt y $DIR/certs/*.crt (firmados en el servidor)
#   subir | estado | bajar
set -euo pipefail
DIR="${OVPN_DIR:-/srv/lab/openvpn}"
SALIDA="${SALIDA_DIR:-/srv/lab/salida}"
PID=/run/ovpn-lab30-host.pid
umask 077
mkdir -p "$DIR/claves" "$DIR/csr" "$DIR/certs" "$DIR/configs"
todos() { seq -f 'cliente%02g' 0 30; }

case "${1:-}" in
  solicitudes)
    for cn in $(todos); do
      [[ -s "$DIR/claves/$cn.key" ]] || openssl ecparam -name prime256v1 -genkey -noout -out "$DIR/claves/$cn.key"
      openssl req -new -key "$DIR/claves/$cn.key" -subj "/CN=$cn" -out "$DIR/csr/$cn.csr"
    done
    echo "solicitudes=$(ls "$DIR"/csr/*.csr | wc -l)"
    ;;
  configurar)
    srv="${2:?uso: ovpn_clientes.sh configurar IP_SERVIDOR}"
    for cn in $(todos); do
      {
        printf 'client\ndev tun\nproto udp4\nremote %s 1194\nnobind\nremote-cert-tls server\n' "$srv"
        printf 'data-ciphers AES-256-GCM\ncipher AES-256-GCM\ndisable-dco\nverb 3\n'
        echo '<ca>'; cat "$DIR/ca.crt"; echo '</ca>'
        echo '<cert>'; cat "$DIR/certs/$cn.crt"; echo '</cert>'
        echo '<key>'; cat "$DIR/claves/$cn.key"; echo '</key>'
      } > "$DIR/configs/$cn.conf"
    done
    echo "configuraciones=$(ls "$DIR"/configs/*.conf | wc -l)"
    ;;
  subir)
    docker ps -a --filter name=wgc --format '{{.Names}}' | xargs -r docker rm -f >/dev/null   # quita los de WireGuard
    for i in $(seq 1 30); do
      nn=$(printf '%02d' "$i")
      docker run -d --name "wgc$nn" --hostname "wgc$nn" --cap-add NET_ADMIN --device /dev/net/tun \
        -v "$DIR/configs/cliente$nn.conf:/etc/openvpn/client.conf:ro" -v "$SALIDA:/salida" ovpn-cli:lab >/dev/null
    done
    openvpn --daemon ovpn-lab30-host --writepid "$PID" --config "$DIR/configs/cliente00.conf" --log "$DIR/host.log"
    sleep 15
    "$0" estado
    ;;
  estado)
    ok=0
    for i in $(seq 1 30); do
      docker exec "wgc$(printf '%02d' "$i")" ping -c1 -W2 10.8.0.1 >/dev/null 2>&1 && ok=$((ok + 1))
    done
    echo "contenedores_corriendo=$(docker ps --filter name=wgc -q | wc -l) responden_al_servidor=$ok"
    ping -c1 -W2 10.8.0.1 >/dev/null 2>&1 && echo "host=responde" || echo "host=SIN_RESPUESTA"
    ;;
  bajar)
    docker ps -a --filter name=wgc --format '{{.Names}}' | xargs -r docker rm -f >/dev/null
    [[ -f "$PID" ]] && kill "$(cat "$PID")" 2>/dev/null || true
    rm -f "$PID"
    echo "clientes OpenVPN detenidos"
    ;;
  *) echo "Uso: ovpn_clientes.sh solicitudes | configurar IP | subir | estado | bajar" >&2; exit 2 ;;
esac
