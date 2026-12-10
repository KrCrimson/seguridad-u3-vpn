# Imagen del cliente WireGuard para el laboratorio de concurrencia (Fase 1).
# Un contenedor = un cliente con identidad propia (llave e IP de túnel únicas).
# El módulo WireGuard lo aporta el kernel de la VM; el contenedor solo trae las herramientas.
FROM alpine:3.20

RUN apk add --no-cache wireguard-tools iperf3 iproute2 iputils bash

COPY carga_cliente.sh /usr/local/bin/carga_cliente.sh
RUN chmod 0755 /usr/local/bin/carga_cliente.sh

# El túnel se levanta al arrancar y el contenedor queda esperando órdenes por "docker exec".
CMD ["sh", "-c", "wg-quick up wg0 && exec sleep infinity"]
