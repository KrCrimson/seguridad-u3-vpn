#!/bin/sh
# carga_cliente.sh — corre DENTRO de cada contenedor. Genera una sola prueba y deja su salida cruda en un archivo.
# Uso:
#   carga_cliente.sh tcp  <ip_servidor> <puerto> <duracion_s> <omitir_s> <tasa_udp_por_cliente> <t0_epoch> <archivo_salida>
#   carga_cliente.sh udp  <ip_servidor> <puerto> <duracion_s> <omitir_s> <tasa_udp_por_cliente> <t0_epoch> <archivo_salida>
#   carga_cliente.sh ping <ip_servidor> <cantidad_paquetes> <intervalo_s> <t0_epoch> <archivo_salida>
# Todos esperan al instante t0 (segundos Unix) para arrancar a la vez. Sin claves ni contraseñas.

prueba="$1"

esperar_t0() {
    while [ "$(date +%s)" -lt "$1" ]; do sleep 0.05; done
}

case "$prueba" in
    tcp)
        srv="$2"; puerto="$3"; dur="$4"; omitir="$5"; t0="$7"; salida="$8"
        esperar_t0 "$t0"
        iperf3 -c "$srv" -p "$puerto" -t "$dur" -O "$omitir" -J > "$salida" 2> "$salida.err"
        ;;
    udp)
        srv="$2"; puerto="$3"; dur="$4"; omitir="$5"; tasa="$6"; t0="$7"; salida="$8"
        esperar_t0 "$t0"
        iperf3 -c "$srv" -p "$puerto" -u -b "$tasa" -t "$dur" -O "$omitir" -J > "$salida" 2> "$salida.err"
        ;;
    ping)
        srv="$2"; cuenta="$3"; intervalo="$4"; t0="$5"; salida="$6"
        esperar_t0 "$t0"
        ping -D -i "$intervalo" -c "$cuenta" "$srv" > "$salida" 2> "$salida.err"
        ;;
    *)
        echo "ERROR: prueba desconocida: $prueba" >&2
        exit 2
        ;;
esac
