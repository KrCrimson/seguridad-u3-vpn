#!/bin/sh
# Dentro del contenedor: levanta charon, carga la configuración y establece el túnel.
/usr/lib/strongswan/charon > /tmp/charon.log 2>&1 &
i=0
while [ ! -S /var/run/charon.vici ] && [ "$i" -lt 50 ]; do sleep 0.2; i=$((i + 1)); done
swanctl --load-all > /tmp/swanctl.log 2>&1
swanctl --initiate --child lab >> /tmp/swanctl.log 2>&1
exec sleep infinity
