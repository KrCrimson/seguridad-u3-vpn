# Corrida 30 — OpenVPN (30 conexiones concurrentes)

Carpeta: `<carpeta del proyecto>\corrida_30\`
Valen las reglas, los parámetros (15 s + 5 s, ronda 0 + 10 rondas, NIVELES=30) y el cierre de `PLAN_30.md`.

## 1. Cambio de servidor
1. Apaga `vm-wireguard`. `vm-cliente` sigue encendida. Enciende `vm-openvpn` (solo esas dos).
2. En las dos VMs detén (sin `disable`) los servicios que estorben y anótalos: `openvpn@*`, `openvpn-server@*`,
   y en vm-openvpn además `iperf3.service`. Verifica que Docker siga activo y `juice-shop` detenido.

## 2. Montaje (todo bajo `/srv/lab`)
1. Copia `corrida_30\openvpn\` a `/srv/lab/openvpn/` en las dos VMs, y `scripts/`, `docker/` a `/srv/lab/` en vm-openvpn
   y vm-cliente. Verifica SHA-256 y finales de línea LF.
2. Servidor: `sudo /srv/lab/openvpn/ovpn_servidor.sh pki`
3. Cliente: `sudo /srv/lab/openvpn/ovpn_clientes.sh solicitudes`
4. Copia `csr/*.csr` del cliente al servidor (son públicos). Servidor: `... ovpn_servidor.sh firmar` → 31.
5. Copia `ca.crt` y `certs/*.crt` del servidor al cliente (públicos). **No copies ninguna `.key`.**
6. Cliente: `... ovpn_clientes.sh configurar 192.168.1.130`
7. Cliente: `cd /srv/lab && sudo docker build -f openvpn/Dockerfile -t ovpn-cli:lab docker/`
8. Servidor: `... ovpn_servidor.sh iniciar`
9. Cliente: `... ovpn_clientes.sh subir` → debe dar 30 corriendo, 30 respondiendo y `host=responde`.
10. Servidor: `... ovpn_servidor.sh estado` → `clientes_conectados=31`.
11. Marcas: desde el host cliente, `curl -s -o /dev/null -w '%{http_code}' http://10.8.0.1/marca/prueba` debe dar 204.
    Si no, en vm-openvpn deja `/etc/nginx/conf.d/vpn_medicion.conf` escuchando en `10.8.0.1:80` (misma forma que en
    vm-wireguard, con respaldo del archivo anterior), `sudo nginx -t` y `sudo systemctl restart nginx`.

Si algo falla, muestra el error exacto y detente.

## 3. Sesión
Igual que los pasos 3 a 8 de `PLAN_30.md`, con estas diferencias:
- `config_sesion.env`: usa `config_openvpn.env` (cópialo como `config_sesion.env` de la sesión). `SESION=ovpn_AAAAMMDD_HHMM`.
- `registrador.py` en ambas VMs con `--tun tun0`.
- Ping del servidor hacia `10.8.0.11`.
- En `scripts_usados/` incluye también la carpeta `openvpn/` (sin llaves).

Al final: `validacion.txt` y filas de `variables\`. No apagues las VMs ni empieces IPsec.
