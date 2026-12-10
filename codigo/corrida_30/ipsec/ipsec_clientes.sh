#!/usr/bin/env bash
# ipsec_clientes.sh — en vm-cliente (con sudo). 30 contenedores (wgc01..wgc30, los nombres que usa el orquestador),
# cada uno con su charon, su certificado y su IP virtual. Las llaves privadas no salen de esta VM.
#   solicitudes | configurar IP_SERVIDOR | subir | estado | bajar
set -euo pipefail
DIR="${IPSEC_DIR:-/srv/lab/ipsec}"
SALIDA="${SALIDA_DIR:-/srv/lab/salida}"
umask 077
mkdir -p "$DIR/claves" "$DIR/csr" "$DIR/certs" "$DIR/configs"
todos() { seq -f 'cliente%02g' 1 30; }

case "${1:-}" in
  solicitudes)
    for cn in $(todos); do
      [[ -s "$DIR/claves/$cn.key" ]] || openssl genrsa -out "$DIR/claves/$cn.key" 2048 2>/dev/null
      openssl req -new -key "$DIR/claves/$cn.key" -subj "/CN=$cn" -out "$DIR/csr/$cn.csr"
    done
    echo "solicitudes=$(ls "$DIR"/csr/*.csr | wc -l)"
    ;;
  configurar)
    srv="${2:?uso: ipsec_clientes.sh configurar IP_SERVIDOR}"
    for cn in $(todos); do
      d="$DIR/configs/$cn"
      mkdir -p "$d/x509ca" "$d/x509" "$d/private"
      cp "$DIR/ca.crt" "$d/x509ca/ca.crt"
      cp "$DIR/certs/$cn.crt" "$d/x509/cliente.crt"
      cp "$DIR/claves/$cn.key" "$d/private/cliente.key"
      cat > "$d/swanctl.conf" <<EOF
connections {
  lab {
    version = 2
    remote_addrs = $srv
    vips = 0.0.0.0
    proposals = aes256gcm16-prfsha256-modp2048
    local {
      auth = pubkey
      certs = cliente.crt
    }
    remote {
      auth = pubkey
      id = "CN=lab30-ipsec"
    }
    children {
      lab {
        remote_ts = 10.9.0.1/32
        esp_proposals = aes256gcm16
      }
    }
  }
}
EOF
    done
    echo "configuraciones=$(ls -d "$DIR"/configs/cliente* | wc -l)"
    ;;
  subir)
    modprobe -a xfrm_user esp4 2>/dev/null || true
    docker ps -a --filter name=wgc --format '{{.Names}}' | xargs -r docker rm -f >/dev/null
    for i in $(seq 1 30); do
      nn=$(printf '%02d' "$i")
      docker run -d --name "wgc$nn" --hostname "wgc$nn" --cap-add NET_ADMIN --cap-add NET_RAW \
        -v "$DIR/configs/cliente$nn:/etc/swanctl:ro" -v "$SALIDA:/salida" ipsec-cli:lab >/dev/null
    done
    sleep 15
    "$0" estado
    ;;
  estado)
    ok=0
    for i in $(seq 1 30); do
      docker exec "wgc$(printf '%02d' "$i")" ping -c1 -W2 10.9.0.1 >/dev/null 2>&1 && ok=$((ok + 1))
    done
    echo "contenedores_corriendo=$(docker ps --filter name=wgc -q | wc -l) responden_al_servidor=$ok"
    ;;
  bajar)
    docker ps -a --filter name=wgc --format '{{.Names}}' | xargs -r docker rm -f >/dev/null
    echo "clientes IPsec detenidos"
    ;;
  *) echo "Uso: ipsec_clientes.sh solicitudes | configurar IP | subir | estado | bajar" >&2; exit 2 ;;
esac
