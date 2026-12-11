# Datos medidos

[← Volver al inicio](../README.md)

Una carpeta por VPN: [wireguard/](wireguard/) · [openvpn/](openvpn/) · [ipsec/](ipsec/)

Dentro de cada una:

| Qué | Para qué |
|---|---|
| `variables/` | **Empiece aquí.** Un archivo por variable, sin promediar |
| `sesion/` | La corrida completa: registros, salidas de iperf3, validación y programas usados |
| `sesion_<vpn>.zip` | Lo mismo, para descargar de una vez |

| Archivo de `variables/` | Variable |
|---|---|
| `1.1_throughput.csv` | Velocidad |
| `1.2_latencia.csv` | Latencia |
| `1.3_jitter.csv` | Jitter |
| `1.4_perdida.csv` | Pérdida de paquetes |
| `2.1_cpu_servidor.csv` | CPU del servidor |
| `2.2_ram_servidor.csv` | Memoria del servidor |
| `apoyo_retransmisiones_tcp.csv` | Retransmisiones |
| `apoyo_errores_red.csv` | Errores de red |
