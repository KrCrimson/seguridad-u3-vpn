#!/usr/bin/env bash
# ovpn_servidor.sh — en vm-openvpn (con sudo). Instancia OpenVPN PROPIA del laboratorio; no toca /etc/openvpn.
#   pki            crea la CA y el certificado del servidor
#   firmar         firma las solicitudes de $DIR/csr y asigna 10.8.0.10 (host) y 10.8.0.11-40 (contenedores)
#   iniciar | detener | estado
set -euo pipefail
DIR="${OVPN_DIR:-/srv/lab/openvpn}"
PID=/run/ovpn-lab30.pid
umask 077
mkdir -p "$DIR/csr" "$DIR/certs" "$DIR/ccd"

llave() { openssl ecparam -name prime256v1 -genkey -noout -out "$1"; }
firma() {  # csr crt uso
  printf 'keyUsage=digitalSignature,keyAgreement\nextendedKeyUsage=%s\n' "$3" > "$DIR/ext.cnf"
  openssl x509 -req -in "$1" -CA "$DIR/ca.crt" -CAkey "$DIR/ca.key" -CAcreateserial -days 30 -sha256 \
    -extfile "$DIR/ext.cnf" -out "$2"
}

case "${1:-}" in
  pki)
    [[ -s "$DIR/ca.key" ]] && { echo "AVISO: la CA ya existe, no se regenera"; exit 0; }
    llave "$DIR/ca.key"
    openssl req -x509 -new -key "$DIR/ca.key" -days 30 -subj "/CN=lab30-ca" -out "$DIR/ca.crt"
    llave "$DIR/server.key"
    openssl req -new -key "$DIR/server.key" -subj "/CN=lab30-servidor" -out "$DIR/server.csr"
    firma "$DIR/server.csr" "$DIR/server.crt" serverAuth
    echo "pki creada; certificado de la CA en $DIR/ca.crt"
    ;;
  firmar)
    n=0
    for csr in "$DIR"/csr/cliente*.csr; do
      cn=$(basename "$csr" .csr); i=$((10#${cn#cliente}))
      firma "$csr" "$DIR/certs/$cn.crt" clientAuth
      echo "ifconfig-push 10.8.0.$((10 + i)) 255.255.255.0" > "$DIR/ccd/$cn"
      n=$((n + 1))
    done
    echo "certificados_firmados=$n"
    ;;
  iniciar)
    cat > "$DIR/servidor.conf" <<EOF
port 1194
proto udp4
dev tun0
dev-type tun
topology subnet
server 10.8.0.0 255.255.255.0
client-config-dir $DIR/ccd
ccd-exclusive
ca $DIR/ca.crt
cert $DIR/server.crt
key $DIR/server.key
dh none
data-ciphers AES-256-GCM
cipher AES-256-GCM
disable-dco
keepalive 10 60
status /run/ovpn-lab30.status 5
status-version 2
log-append /var/log/ovpn-lab30.log
verb 3
EOF
    openvpn --daemon ovpn-lab30 --writepid "$PID" --config "$DIR/servidor.conf"
    sleep 3
    ip -br a show tun0
    ;;
  detener)
    [[ -f "$PID" ]] && kill "$(cat "$PID")" 2>/dev/null || true
    rm -f "$PID"
    echo "openvpn del laboratorio detenido"
    ;;
  estado)
    echo "clientes_conectados=$(grep -c '^CLIENT_LIST' /run/ovpn-lab30.status 2>/dev/null || echo 0)"
    ;;
  *) echo "Uso: ovpn_servidor.sh pki | firmar | iniciar | detener | estado" >&2; exit 2 ;;
esac
