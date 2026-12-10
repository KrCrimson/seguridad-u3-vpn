# Corrida 30 — IPsec (30 conexiones concurrentes)

Carpeta: `<carpeta del proyecto>\corrida_30\`
Valen las reglas, los parámetros (15 s + 5 s, ronda 0 + 10 rondas, NIVELES=30) y el cierre de `PLAN_30.md`.

## 1. Cambio de servidor
1. Cliente: `sudo /srv/lab/openvpn/ovpn_clientes.sh bajar`. Servidor: `sudo /srv/lab/openvpn/ovpn_servidor.sh detener`.
2. Apaga `vm-openvpn` y enciende `vm-ipsec` (solo esa y `vm-cliente`).
3. Sin `disable`, y anotándolo: en vm-cliente detén el strongSwan del propio host si está activo
   (`strongswan-starter` / `ipsec stop`) y en las dos VMs los `openvpn*`; en vm-ipsec además `iperf3.service`.

## 2. Montaje (todo bajo `/srv/lab`)
1. Copia `corrida_30\ipsec\` a `/srv/lab/ipsec/` en las dos VMs, y `scripts/`, `docker/` a ambas. Verifica SHA-256 y LF.
2. Servidor: `sudo /srv/lab/ipsec/ipsec_servidor.sh pki`
3. Cliente: `sudo /srv/lab/ipsec/ipsec_clientes.sh solicitudes`
4. `csr/*.csr` del cliente al servidor (públicos). Servidor: `... ipsec_servidor.sh firmar` → 30.
5. `ca.crt` y `certs/*.crt` del servidor al cliente (públicos). **No copies ninguna `.key`.**
6. Cliente: `... ipsec_clientes.sh configurar 192.168.1.140`
7. Cliente: `cd /srv/lab && sudo docker build -t ipsec-cli:lab -f ipsec/Dockerfile .`
8. Servidor: `... ipsec_servidor.sh iniciar` (respalda `/etc/ipsec.conf` e `ipsec.secrets`).
9. Cliente: `... ipsec_clientes.sh subir` → 30 corriendo y 30 respondiendo. Si no, revisa en un contenedor
   `/tmp/swanctl.log` y `/tmp/charon.log` y en el servidor `journalctl -u strongswan-starter -n 50`.
10. Servidor: `... ipsec_servidor.sh estado` → `clientes_conectados=30`.
11. Marcas: en vm-ipsec nginx debe responder `/marca/` en `192.168.1.140:80` (misma forma que en las otras VMs,
    escribiendo en `/var/log/nginx/vpn_medicion_acceso.log`; respalda el archivo si lo cambias).
    Desde el host cliente: `curl -s -o /dev/null -w '%{http_code}' http://192.168.1.140/marca/prueba` → 204.

Puedes corregir errores de **montaje** (rutas de binarios, paquetes, sintaxis de strongSwan) explicando cada cambio
y guardando el archivo original. No cambies el cifrado (AES-256-GCM) ni los parámetros de la sesión.

## 3. Sesión
Igual que los pasos 3 a 8 de `PLAN_30.md`, con estas diferencias:
- `config_sesion.env`: usa `config_ipsec.env`. `SESION=ipsec_AAAAMMDD_HHMM`.
- `registrador.py` en ambas VMs con `--tun ninguno` (IPsec no crea interfaz de túnel; esos contadores saldrán `NA`).
- Ping del servidor: `ping -I 10.9.0.1 -D -i 0.2 10.9.0.11`.
- En `scripts_usados/` incluye la carpeta `ipsec/` (sin llaves).

## 4. Al terminar
Muestra `validacion.txt` y las filas de `variables\`. Luego `sudo /srv/lab/ipsec/ipsec_servidor.sh detener`
(restaura la configuración anterior). No apagues las VMs.
