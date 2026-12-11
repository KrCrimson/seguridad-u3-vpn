# Código

[← Volver al inicio](../README.md)

## `corrida_30/` — lo que produjo los resultados

| Parte | Archivos |
|---|---|
| Orden de la prueba | [PLAN_30.md](corrida_30/PLAN_30.md) · [PLAN_OPENVPN.md](corrida_30/PLAN_OPENVPN.md) · [PLAN_IPSEC.md](corrida_30/PLAN_IPSEC.md) |
| Cliente (30 contenedores) | [docker/](corrida_30/docker/) · [correr_sesion.sh](corrida_30/scripts/correr_sesion.sh) |
| Servidor | [servidor_iperf3.sh](corrida_30/scripts/servidor_iperf3.sh) · [registrador.py](corrida_30/scripts/registrador.py) |
| OpenVPN e IPsec | [openvpn/](corrida_30/openvpn/) · [ipsec/](corrida_30/ipsec/) |
| Procesar los datos | [extraer](corrida_30/scripts/extraer_concurrencia.py) · [validar](corrida_30/scripts/validar_sesion.py) · [por variable](corrida_30/por_variable.py) |

## `prototipo/`

Primera versión de la plataforma. **No se usó para los resultados.**
