#!/usr/bin/env bash
# correr_sesion.sh — orquestador en vm-cliente. Ejecuta toda la sesión de concurrencia de UN protocolo.
# Requisitos ya cumplidos antes de llamarlo: contenedores wgc01..wgc30 arriba y respondiendo, servidores iperf3
# en el servidor, nginx con /marca/ en el servidor, registrador.py corriendo en ambas VMs, scripts congelados.
#
# Por cada ronda R (0 = calentamiento, se conserva) y por cada nivel N de concurrencia (N flujos activos a la vez):
#   1) ping base desde wgc01 (sin carga)           2) TCP de N clientes a la vez
#   3) UDP de N clientes a la vez, con ping de wgc01 durante la carga
# Cada fase deja una marca en el nginx del servidor (/marca/ini_rR_NN_prueba y /marca/fin_...), que es la
# referencia de tiempo para etiquetar las series de CPU/RAM del servidor. Dato faltante = NA, nunca 0.
set -uo pipefail

CONFIG="${1:?uso: correr_sesion.sh config_sesion.env}"
# shellcheck disable=SC1090
source "$CONFIG"

SAL="$DIR_LAB/salida/$SESION"
JSON="$SAL/json/cliente"
LOGS="$SAL/logs/cliente"
mkdir -p "$JSON" "$LOGS"
BIT="$SAL/bitacora_cliente.csv"
echo "sesion,ronda,nivel,prueba,hora_inicio_utc,hora_fin_utc,clientes_lanzados,salidas_completas,estado" > "$BIT"
ESTADO="$SAL/estado_sesion.txt"
echo "EN_CURSO" > "$ESTADO"

ahora() { date -u +%Y-%m-%dT%H:%M:%S.%3NZ; }
nombre() { printf 'wgc%02d' "$1"; }
marca() { curl -s -m 3 -o /dev/null "http://${IP_MARCA:-$IP_SRV_TUN}/marca/$1" || echo "$(ahora) FALLO marca $1" >> "$LOGS/marcas_fallidas.txt"; }
tasa_por_cliente() { awk -v t="$TASA_UDP_TOTAL_MBPS" -v n="$1" 'BEGIN { printf "%.3fM", t / n }'; }
soft_lockups() { dmesg 2>/dev/null | grep -ci "soft lockup" || true; }

# Espera a que existan y tengan contenido los archivos esperados (iperf3 solo escribe el JSON al terminar).
esperar_archivos() {
  local patron="$1" esperados="$2" limite="$3" t_ini ok
  t_ini=$(date +%s)
  while true; do
    ok=$(find "$JSON" -maxdepth 1 -name "$patron" -size +0c | wc -l)
    [[ "$ok" -ge "$esperados" ]] && break
    [[ $(( $(date +%s) - t_ini )) -ge "$limite" ]] && break
    sleep 1
  done
  echo "$ok"
}

lanzar_iperf() {  # prueba N ronda t0
  local prueba="$1" N="$2" r="$3" t0="$4" dur tasa=""
  if [[ "$prueba" == "tcp" ]]; then dur="$DUR_TCP_S"; else dur="$DUR_UDP_S"; tasa=$(tasa_por_cliente "$N"); fi
  for i in $(seq 1 "$N"); do
    docker exec -d "$(nombre "$i")" /usr/local/bin/carga_cliente.sh "$prueba" "$IP_SRV_TUN" "$((PUERTO_BASE + i))" \
      "$dur" "$OMITIR_S" "${tasa:-0}" "$t0" "/salida/$SESION/json/cliente/${prueba}_r${r}_N${N}_c$(printf '%02d' "$i").json"
  done
}

lanzar_ping() {  # tipo(base|carga) ronda N cuenta t0
  docker exec -d "$(nombre 1)" /usr/local/bin/carga_cliente.sh ping "$IP_SRV_TUN" "$4" "$PING_INTERVALO_S" "$5" \
    "/salida/$SESION/json/cliente/ping_${1}_r${2}_N${3}.txt"
}

fase() {  # prueba ronda N
  local prueba="$1" r="$2" N="$3" t0 ini fin esperados completos dur cuenta estado="OK"
  t0=$(( $(date +%s) + 4 ))
  ini=$(ahora)
  marca "ini_r${r}_N${N}_${prueba}"
  case "$prueba" in
    pingbase)
      lanzar_ping base "$r" "$N" "$PING_BASE_PAQUETES" "$t0"
      esperados=1
      completos=$(esperar_archivos "ping_base_r${r}_N${N}.txt" 1 $(( PING_BASE_PAQUETES / 5 + 15 )))
      ;;
    tcp)
      lanzar_iperf tcp "$N" "$r" "$t0"
      esperados="$N"
      completos=$(esperar_archivos "tcp_r${r}_N${N}_c*.json" "$N" $(( DUR_TCP_S + OMITIR_S + 25 )))
      ;;
    udp)
      dur="$DUR_UDP_S"; cuenta=$(( (dur + OMITIR_S) * 5 ))
      lanzar_iperf udp "$N" "$r" "$t0"
      lanzar_ping carga "$r" "$N" "$cuenta" "$t0"
      esperados=$(( N + 1 ))
      completos=$(( $(esperar_archivos "udp_r${r}_N${N}_c*.json" "$N" $(( DUR_UDP_S + OMITIR_S + 25 ))) + $(esperar_archivos "ping_carga_r${r}_N${N}.txt" 1 10) ))
      ;;
  esac
  fin=$(ahora)
  marca "fin_r${r}_N${N}_${prueba}"
  [[ "$completos" -lt "$esperados" ]] && estado="INCOMPLETA"
  echo "$SESION,$r,$N,$prueba,$ini,$fin,$N,$completos,$estado" >> "$BIT"
  echo "$(ahora) ronda=$r N=$N $prueba salidas=$completos/$esperados $estado"
  [[ "$estado" == "OK" ]]
}

SL0=$(soft_lockups)
IFS=',' read -r -a NIVELES_ARR <<< "$NIVELES"

for r in $(seq 0 "$RONDAS"); do
  for N in "${NIVELES_ARR[@]}"; do
    if [[ "$(soft_lockups)" -gt "$SL0" ]]; then
      echo "INCOMPLETA_soft_lockup_ronda_${r}_N_${N}" > "$ESTADO"
      echo "DETENIDO: soft lockup en el cliente"; exit 4
    fi
    if [[ "$r" == "0" && "${DOCKER_STATS_SOLO_RONDA0:-1}" == "1" && "$N" == "30" ]]; then
      docker stats --no-stream --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}}' > "$LOGS/docker_stats_ronda0_N30.csv" 2>/dev/null || true
    fi
    fase pingbase "$r" "$N" || true
    sleep "$REPOSO_S"
    fase tcp "$r" "$N" || true
    sleep "$REPOSO_S"
    fase udp "$r" "$N" || true
    sleep "$REPOSO_S"
  done
done
echo "COMPLETA" > "$ESTADO"
echo "Sesión $SESION terminada. Estado: COMPLETA"
