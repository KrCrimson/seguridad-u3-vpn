#!/usr/bin/env bash
# ipsec_servidor.sh — en vm-ipsec (con sudo). strongSwan IKEv2 para 31 identidades (cliente00..cliente30).
#   pki | firmar | config | iniciar | detener | estado
# "iniciar" respalda /etc/ipsec.conf e ipsec.secrets y "detener" los restaura.
set -euo pipefail
DIR="${IPSEC_DIR:-/srv/lab/ipsec}"
SRV_IP="${SRV_IP:-192.168.1.140}"
umask 077
mkdir -p "$DIR/csr" "$DIR/certs"

firma() {  # csr crt uso
  printf 'keyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=%s\n' "$3" > "$DIR/ext.cnf"
  openssl x509 -req -in "$1" -CA "$DIR/ca.crt" -CAkey "$DIR/ca.key" -CAcreateserial -days 30 -sha256 \
    -extfile "$DIR/ext.cnf" -out "$2"
}
reiniciar() { systemctl restart strongswan-starter 2>/dev/null || ipsec restart; sleep 3; }

case "${1:-}" in
  pki)
    [[ -s "$DIR/ca.key" ]] && { echo "AVISO: la CA ya existe, no se regenera"; exit 0; }
    openssl genrsa -out "$DIR/ca.key" 2048
    openssl req -x509 -new -key "$DIR/ca.key" -days 30 -subj "/CN=lab30-ca" -out "$DIR/ca.crt"
    openssl genrsa -out "$DIR/server.key" 2048
    openssl req -new -key "$DIR/server.key" -subj "/CN=lab30-ipsec" -out "$DIR/server.csr"
    firma "$DIR/server.csr" "$DIR/server.crt" serverAuth
    echo "pki creada; certificado de la CA en $DIR/ca.crt"
    ;;
  firmar)
    n=0
    for csr in "$DIR"/csr/cliente*.csr; do
      firma "$csr" "$DIR/certs/$(basename "$csr" .csr).crt" clientAuth
      n=$((n + 1))
    done
    echo "certificados_firmados=$n"
    ;;
  config)
    {
      cat <<EOF
config setup
    uniqueids=no

conn %default
    keyexchange=ikev2
    ike=aes256gcm16-prfsha256-modp2048!
    esp=aes256gcm16!
    left=$SRV_IP
    leftid="CN=lab30-ipsec"
    leftcert=lab30-server.crt
    leftauth=pubkey
    leftsendcert=always
    leftsubnet=10.9.0.1/32
    right=%any
    rightauth=pubkey
EOF
      for i in $(seq 0 30); do
        printf '\nconn cliente%02d\n    rightid="CN=cliente%02d"\n    rightsourceip=10.9.0.%d/32\n    auto=add\n' "$i" "$i" $((10 + i))
      done
    } > "$DIR/ipsec.conf"
    echo "conexiones=$(grep -c '^conn cliente' "$DIR/ipsec.conf")"
    ;;
  iniciar)
    "$0" config
    for f in ipsec.conf ipsec.secrets; do
      [[ -e /etc/$f.bak_lab30 ]] || cp -p /etc/$f /etc/$f.bak_lab30
    done
    install -m 644 "$DIR/ca.crt" /etc/ipsec.d/cacerts/lab30-ca.crt
    install -m 644 "$DIR/server.crt" /etc/ipsec.d/certs/lab30-server.crt
    install -m 600 "$DIR/server.key" /etc/ipsec.d/private/lab30-server.key
    install -m 644 "$DIR/ipsec.conf" /etc/ipsec.conf
    echo ': RSA lab30-server.key' > /etc/ipsec.secrets
    chmod 600 /etc/ipsec.secrets
    ip addr show dev lo | grep -q '10\.9\.0\.1/32' || ip addr add 10.9.0.1/32 dev lo
    reiniciar
    ipsec statusall | head -5
    ;;
  detener)
    for f in ipsec.conf ipsec.secrets; do
      [[ -e /etc/$f.bak_lab30 ]] && cp -p /etc/$f.bak_lab30 /etc/$f
    done
    rm -f /etc/ipsec.d/cacerts/lab30-ca.crt /etc/ipsec.d/certs/lab30-server.crt /etc/ipsec.d/private/lab30-server.key
    reiniciar
    echo "configuración anterior de IPsec restaurada"
    ;;
  estado)
    echo "clientes_conectados=$(ipsec status | grep -c 'ESTABLISHED' || true)"
    ;;
  *) echo "Uso: ipsec_servidor.sh pki | firmar | config | iniciar | detener | estado" >&2; exit 2 ;;
esac
