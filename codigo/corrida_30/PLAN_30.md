# Corrida 30: WireGuard, OpenVPN e IPsec con 30 conexiones concurrentes

## Variables de la tesis y su archivo (datos crudos, sin promedios)

| Variable de la tesis | Archivo | Una fila es |
|---|---|---|
| 1.1 Throughput | `1.1_throughput.csv` | un cliente en un segundo |
| 1.2 Latencia | `1.2_latencia.csv` | un ping |
| 1.3 Jitter | `1.3_jitter.csv` | un cliente en una prueba UDP |
| 1.4 Pérdida de paquetes | `1.4_perdida.csv` | un cliente en una prueba UDP |
| 2.1 CPU del servidor | `2.1_cpu_servidor.csv` | un segundo |
| 2.2 RAM del servidor | `2.2_ram_servidor.csv` | un segundo |
| Apoyo: retransmisiones TCP | `apoyo_retransmisiones_tcp.csv` | un cliente en un segundo |
| Apoyo: errores de red | `apoyo_errores_red.csv` | un segundo |

## Parámetros
Concurrencia **30 y solo 30** · 15 s por prueba iperf3 (+5 s iniciales que se descartan) · ronda 0 de
calentamiento + 10 rondas · una VPN a la vez. Unos 17 minutos por VPN.

## Instrucciones para Antigravity (ejecutor)

Carpeta de este plan: `<carpeta del proyecto>\corrida_30\`

### 0. Cancelar el plan anterior (archivar, no borrar)
1. Detén la sesión anterior si sigue corriendo: `correr_sesion.sh` en vm-cliente, ambos `registrador.py`
   y `servidor_iperf3.sh detener` en vm-wireguard.
2. En las dos VMs mueve `/srv/lab/salida` a `/srv/lab/salida_archivada` y crea `salida` vacía.
3. En Windows **no toques** la carpeta `...\tesis\lab_concurrencia\`: queda como archivo.
   No sigas sus prompts.

Se reutiliza lo ya montado: 30 identidades, 31 peers en el servidor, imagen `wgc:lab`, 30 contenedores.

### Reglas
Dato faltante = `NA`, nunca `0`. No imprimas ni copies llaves, contraseñas ni tokens. No cambies IPs.
No reinicies Windows. Registra cada comando en `logs\comandos_ejecutados.csv`. No arregles scripts a mitad
de sesión. Antes de borrar algo o cambiar configuración que aquí no se menciona, pregunta.

### 1. WireGuard
1. Verifica los SHA-256 de `SHA256SUMS.txt` (en esta carpeta) y copia `scripts/` y `config_sesion.env`
   a `/srv/lab/` (y `registrador.py` a las dos VMs).
2. Confirma: hipervisor `False`, solo `vm-cliente` y `vm-wireguard` encendidas, Docker activo,
   30 contenedores respondiendo, `juice-shop` e `iperf3.service` detenidos.
3. Pon `SESION=wg_AAAAMMDD_HHMM` y `EVIDENCIA_HIPERVISOR` real en `config_sesion.env`.
   Antes de empezar: copia `config_sesion.env`, `scripts/` y `docker/` a
   `corrida_30\datos\<SESION>\scripts_usados\` con su `SHA256SUMS.txt` (rutas relativas a esa carpeta), y anota
   cuántas líneas tiene en el servidor `/var/log/nginx/vpn_medicion_acceso.log` (`wc -l`).
4. Inicia `servidor_iperf3.sh iniciar 30` (PUERTO_BASE=5200), los dos `registrador.py` y, en el
   **servidor**, el ping crudo hacia el primer cliente, que corre toda la sesión:
   `nohup ping -D -i 0.2 10.0.0.11 > /srv/lab/salida/<SESION>/logs/servidor/ping_servidor_cliente.txt &`
5. Corre `correr_sesion.sh` (sin piloto aparte). A los 2 minutos comprueba que la ronda 0 tenga 30 JSON TCP,
   30 UDP y que existan `recursos_1hz_servidor.csv` y `contadores_red_1hz_servidor.csv` con filas.
   Si no, detente.
6. Al terminar, detén registradores, ping e iperf3. Copia el **contenido** de `/srv/lab/salida/<SESION>/` de las
   dos VMs a `corrida_30\datos\<SESION>\` (sin claves), más `config_sesion.env`. Guarda solo las líneas nuevas del
   log de nginx como `logs\servidor\nginx_marcas.log`. El ping queda en `logs\servidor\ping_servidor_cliente.txt`.
7. Ejecuta, desde la carpeta del plan:
   `python scripts\extraer_concurrencia.py --sesion datos\<SESION>`
   `python scripts\validar_sesion.py --sesion datos\<SESION>`
   `python por_variable.py datos\<SESION>`
8. Muestra `validacion.txt` y el número de filas de cada archivo de `variables\`. Detente.

### 2. OpenVPN e IPsec
**Todavía no.** Se entregan sus instrucciones cuando WireGuard esté validado.
