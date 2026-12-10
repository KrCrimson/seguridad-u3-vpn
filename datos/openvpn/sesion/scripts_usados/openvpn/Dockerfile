# Imagen del cliente OpenVPN. Construir desde /srv/lab:  docker build -f openvpn/Dockerfile -t ovpn-cli:lab docker/
FROM alpine:3.20
RUN apk add --no-cache openvpn iperf3 iproute2 iputils bash
COPY carga_cliente.sh /usr/local/bin/carga_cliente.sh
RUN chmod 0755 /usr/local/bin/carga_cliente.sh
CMD ["openvpn", "--config", "/etc/openvpn/client.conf"]
