# Manual de Usuario — Dashboard Comparativo VPN (30 Clientes Docker × 100 Conexiones)

## 1. Inicio Rápido
1. Enciende tus **4 máquinas virtuales** (`vm-wireguard`, `vm-openvpn`, `vm-ipsec`, `vm-cliente`) en **Oracle VirtualBox**.
2. Abre PowerShell en `COMPARACION VPN\dashboard\` y ejecuta:
   ```powershell
   npm start
   ```
3. Abre **`http://localhost:4000`** en tu navegador *(usa una sola pestaña)*.

---

## 2. Secciones de la Interfaz Web

### A. Barra de Control Superior
- **Estado:** muestra `Inactivo` o `Generando tráfico...` (en verde mientras hay una prueba activa).
- **Historial (SQLite):** permite elegir entre las corridas guardadas por fecha y hora. Por defecto carga automáticamente la última corrida ejecutada.
- **VPN:** elige `Todas (3 VPNs)`, `WireGuard`, `OpenVPN` o `IPsec`.
- **Rondas:** número de repeticiones por protocolo (`1`–`20`).
  - *Demostración rápida en clase:* **`1` ronda** (~3–4 minutos para las 3 VPNs).
  - *Recolección completa:* **`10` rondas**.
- **Duración (s):** tiempo de saturación continua por ronda (por defecto **`15` s**).
- **Conns / cliente:** conexiones `asyncio` simultáneas dentro de cada contenedor (por defecto **`100`**, es decir `30 × 100 = 3,000` conexiones simultáneas por ronda).
- **Botón `Generar Tráfico`:** ordena a `vm-cliente` levantar los 30 contenedores Docker, lanzar las conexiones simultáneas contra `/stream.bin` y registrar las métricas.
- **Botón `Detener`:** cancela la prueba en curso y limpia los contenedores activos en `vm-cliente`.
- **Botón `Actualizar`:** recarga los datos desde SQLite.

### B. Monitor de Red en Vivo
- **Curva global:** muestra segundo a segundo **Descarga (`Rx Mbps`)**, **Subida (`Tx Mbps`)** y **paquetes por segundo (`pps`)** en `enp0s8`.
- **Tráfico en vivo por cliente (`vpn-c01`–`vpn-c30`):** muestra 30 tarjetas en tiempo real con el `Rx Mbps` y `Tx Mbps` de cada contenedor mientras corre la prueba.
- Botón **`Monitor: EN VIVO / Pausado`** para pausar o reanudar la lectura en vivo.

### C. Consola de Ejecución en Vivo
- Muestra en tiempo real los mensajes de `vm-cliente` conforme levanta los 30 contenedores y termina cada ronda (`HTTP 200`, `Lat`, `CPU`, `Agregado Mbps`).
- **Actualización automática por ronda:** cada vez que termina una ronda, el dashboard sincroniza los datos, los guarda en SQLite y actualiza todas las tablas y gráficos sin esperar al final.

### D. Ganador Global y Tarjetas KPI
- **Ganador Global:** calcula un puntaje ponderado entre los protocolos evaluados y muestra qué VPN lideró en **Mayor Throughput (`Mbps`)**, **Menor Latencia (`ms`)**, **Mayor Estabilidad (`% HTTP 200`)** y **Menor CPU Servidor (`%`)**.
- **Tarjetas KPI:** resumen comparativo de `WireGuard`, `OpenVPN` e `IPsec`.

### E. Matriz por Cliente (`vpn-c01` a `vpn-c30`) y Detalle por Ronda
- **Matriz y tabla de 30 clientes:** pestañas por protocolo con código de color (`100%` verde, `80–99%` ámbar, `<80%` rojo), tasa de éxito, `Throughput Ind. Medio (Mbps)`, `MiB` y errores (`ERR:Timeout`).
- **Detalle por Ronda:** tabla con todos los indicadores de cada ronda (`HTTP 200`, `Throughput Ind.`, `Agregado`, `Latencia`, `Jitter`, `Pérdida`, `CPU`, `RAM`).

### F. Registros Crudos Línea por Línea (SQLite · Sin Promedios)
- Muestra las **14 columnas completas** de cada conexión individual (`Ronda`, `Cliente Docker`, `Conexión #`, `Protocolo`, `Bytes`, `Tiempo (ms)`, `Throughput (Mbps)`, `HTTP`, `Latencia (ms)`, `Jitter (ms)`, `Pérdida (%)`, `CPU (%)`, `RAM (%)`, `Agregado (Mbps)`), con filtro por VPN y paginación.

### G. Historial de Pruebas Guardadas (SQLite por Fecha y Hora)
- Lista todas las corridas almacenadas en `dashboard/vpn_metrics.db` con su `ID`, `Fecha y Hora`, `VPN`, `Rondas`, `Duración`, `Conns/cliente` y `Total Filas`. Pulsa **`Ver resultados`** en cualquier fila para consultar esa prueba histórica en toda la pantalla.

---

## 3. Archivos de Datos y Evidencias
- **Base histórica:** `COMPARACION VPN\dashboard\vpn_metrics.db` (SQLite).
- **Exportación CSV de la última corrida:** `COMPARACION VPN\resultados_30docker_100conexiones.csv`.

---

## 4. Apagado al Terminar
1. Cierra la consola del dashboard con `Ctrl + C`.
2. Apaga las 4 VMs desde VirtualBox.
