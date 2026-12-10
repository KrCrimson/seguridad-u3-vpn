# Manual de Despliegue — Plataforma de Comparación de VPN (30 Clientes Docker × 100 Conexiones)

## 1. Requisitos del Entorno
- **Host (PC/Laptop Windows):**
  - Oracle VirtualBox.
  - Node.js (`v24+` con módulo nativo `node:sqlite` / `npm`) y OpenSSH Client (`ssh`, `scp`).
  - RAM recomendada en el host: 12–16 GB (para ejecutar las 4 VMs simultáneamente con fluidez).
- **Red VirtualBox:**
  - **Adaptador 1 (Adaptador Puente / Bridged):** para acceso SSH/SCP desde Windows (`192.168.1.110`–`.140`).
  - **Adaptador 2 (Red Interna `enp0s8`):** subred `192.168.100.0/24` aislada para todo el tráfico VPN.

---

## 2. Arquitectura e Inventario de Máquinas Virtuales

| Máquina Virtual | IP Gestión (Puente) | IP Red Interna (`enp0s8`) | IP Túnel Servidor | Rol y Servicios Activos |
| :--- | :--- | :--- | :--- | :--- |
| **`vm-cliente`** | `192.168.1.110` | `192.168.100.10` | Clientes (`10.0.0.11–40`, `10.8.0.x`, `10.9.0.64/26`) | `docker.service`, imagen `vpn-client:latest` (Alpine 3.20), `/home/labuser/docker_vpn/docker_30_clientes.py` (`asyncio`, ~4 GB RAM, 2+ vCPUs) |
| **`vm-wireguard`** | `192.168.1.120` | `192.168.100.20:51820` | `10.0.0.1/24` | `wg-quick@wg0` (30 peers), `nginx` (`worker_connections 4096`, `/var/www/html/stream.bin`), `sysstat` (~2 GB RAM, 2 vCPUs) |
| **`vm-openvpn`** | `192.168.1.130` | `192.168.100.30:1194` | `10.8.0.1/24` | `openvpn-server@server` (`duplicate-cn`, `max-clients 60`), `nginx` (`worker_connections 4096`, `/stream.bin`), `sysstat` (~2 GB RAM, 2 vCPUs) |
| **`vm-ipsec`** | `192.168.1.140` | `192.168.100.40` | `10.9.0.1/24` | StrongSwan (`ikev2-docker`, pool `10.9.0.64/26`), `nginx` (`worker_connections 4096`, `/stream.bin`), `sysstat` (~2 GB RAM, 2 vCPUs) |

---

## 3. Estructura del Proyecto en Windows
Ubicación principal: `COMPARACION VPN\`

- `dashboard/`
  - `package.json` — Dependencia única: `express` (usa `node:sqlite` nativo de Node 24 para persistencia).
  - `server.js` — Backend Express, control SSH/SCP, telemetría en vivo cada `1.5 s` (`enp0s8` + `/proc/<pid>/net/dev` de los 30 contenedores) por SSE, cálculo de Ganador Global, métricas en `Mbps` y API SQLite (`/api/runs`, `/api/results`, `/api/raw`).
  - `vpn_metrics.db` — Base de datos SQLite con historial de corridas (`runs`) y registros crudos por conexión (`measurements`).
  - `askpass.bat` — Credencial desatendida para SSH/SCP hacia `vm-cliente`.
  - `public/index.html` — Interfaz web con Monitor de Red en Vivo (global y por cada uno de los 30 clientes), Ganador Global, KPIs, Matriz de 30 clientes, Detalle por Ronda, Registros Crudos (14 columnas) e Historial SQLite.
- `resultados_30docker_100conexiones.csv` — Último CSV crudo sincronizado desde `vm-cliente`.

---

## 4. Pasos de Despliegue

### 4.1 Despliegue inicial (en un equipo nuevo)
1. Importar las 4 VMs (`.ova`) en **Oracle VirtualBox**.
2. Instalar **Node.js v24+** en Windows (requerido para `node:sqlite`).
3. Instalar dependencias del dashboard:
   ```powershell
   cd "COMPARACION VPN\dashboard"
   npm install
   ```
4. *(Solo si el router del nuevo lugar usa otro rango distinto a `192.168.1.x`)*: verificar la IP puente de `vm-cliente` con `ip a` y actualizar `VM_HOST` en `dashboard/server.js`.

### 4.2 Arranque del sistema
1. Enciende las 4 VMs (`vm-wireguard`, `vm-openvpn`, `vm-ipsec`, `vm-cliente`) en **Oracle VirtualBox**.
2. Espera ~25 segundos a que levanten `sshd`, `docker`, `wg0`, `openvpn`, `strongswan` y `nginx`.
3. Inicia el dashboard Express en PowerShell y abre **`http://localhost:4000`**:
   ```powershell
   cd "COMPARACION VPN\dashboard"
   npm start
   ```

### 4.3 Apagado ordenado
- Presiona `Ctrl + C` en la ventana del dashboard y apaga las 4 VMs desde VirtualBox.

---

## 5. Checklist de Evidencias para Presentación / Informe
1. **Topología y VMs activas:** captura de VirtualBox mostrando las 4 VMs encendidas.
2. **Contenedores concurrentes:** captura de `docker ps` en `vm-cliente` mostrando los 30 contenedores (`vpn-c01` a `vpn-c30`) activos.
3. **Tráfico real en servidor VPN:** captura de `/var/log/nginx/access.log` mostrando peticiones `/stream.bin` desde las 30 IPs de túnel y `sudo wg show wg0` / `sudo iptraf-ng -i enp0s8`.
4. **Dashboard en vivo:** captura del **Monitor de Red en Vivo** (curva Rx/Tx Mbps + 30 tarjetas por cliente), **Ganador Global**, **Tarjetas KPI** y **Registros Crudos Línea por Línea (14 columnas)**.
5. **Base de datos e historial:** archivo `dashboard/vpn_metrics.db` (SQLite por fecha/hora) y `resultados_30docker_100conexiones.csv` (sin promedios).
