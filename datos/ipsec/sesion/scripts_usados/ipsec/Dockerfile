# Imagen del cliente IPsec. Construir desde /srv/lab:  docker build -t ipsec-cli:lab -f ipsec/Dockerfile .
FROM alpine:3.20
RUN apk add --no-cache strongswan iperf3 iproute2 iputils bash
COPY docker/carga_cliente.sh /usr/local/bin/carga_cliente.sh
COPY ipsec/entrada.sh /usr/local/bin/entrada.sh
RUN chmod 0755 /usr/local/bin/carga_cliente.sh /usr/local/bin/entrada.sh
CMD ["/usr/local/bin/entrada.sh"]
