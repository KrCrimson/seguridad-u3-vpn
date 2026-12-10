"""Contenido de los documentos en markdown (formato de los informes del curso). Las cifras salen de datos/."""
import statistics

import base as b

FIG = (b.RAIZ / "documentos" / "figuras").as_posix()


def M(vpn, clave):
    return b.fmt(b.med(vpn, clave))


def fig(nombre, pie):
    return f"![{pie}]({FIG}/{nombre}.png)\n"


def ev(ancla, texto="Evidencia de este resultado"):
    return f"**{texto}:** [{b.EVID}#{ancla}]({b.EVID}#{ancla})\n"


def tabla(filas):
    out = ["| " + " | ".join(str(c) for c in filas[0]) + " |", "|" + "---|" * len(filas[0])]
    out += ["| " + " | ".join(str(c) for c in f) + " |" for f in filas[1:]]
    return "\n".join(out) + "\n"


def portada(clase, titulo):
    return f"""PORTADA
UNIVERSIDAD PRIVADA DE TACNA
FACULTAD DE INGENIERÍA
ESCUELA PROFESIONAL DE INGENIERÍA DE SISTEMAS

{clase}

"{titulo.upper()}"

Curso: SEGURIDAD DE TECNOLOGÍA DE INFORMACIÓN

Autores: {b.AUTORES[0]}
{b.AUTORES[1]}

Docente: Mag. Renzo Alberto Taco Coayla

TACNA – PERÚ
2026
FIN PORTADA
"""


def medianas(claves):
    filas = [["Medida (mediana)"] + list(b.VPN.values())]
    nombres = {"thr": "Velocidad total (Mbps)", "base": "Latencia sin carga (ms)", "latu": "Latencia con carga UDP (ms)",
               "lat": "Latencia con carga TCP (ms)", "jit": "Jitter (ms)", "per": "Pérdida por cliente (%)",
               "cpu": "CPU con carga TCP (%)", "cpuu": "CPU con carga UDP (%)", "ram": "RAM usada (MB)",
               "ret": "Retransmisiones por ronda"}
    for c in claves:
        filas.append([nombres[c]] + [M(v, c) for v in b.VPN])
    return tabla(filas)


REFERENCIAS = """## REFERENCIAS

Anyam, J., Singh, R. R., Larijani, H., & Philip, A. (2025). Empirical performance analysis of WireGuard vs. OpenVPN in cloud and virtualised environments under simulated network conditions. *Computers, 14*(8), Artículo 326. <https://doi.org/10.3390/computers14080326>

Dekker, E., & Spaans, P. (2020). *Performance comparison of VPN implementations WireGuard, strongSwan, and OpenVPN in a 1 Gbit/s environment*. Universiteit van Amsterdam. <https://rp.os3.nl/2019-2020/p71/report.pdf>

Donenfeld, J. A. (2017). WireGuard: Next generation kernel network tunnel. En *Proceedings 2017 Network and Distributed System Security Symposium*. <https://doi.org/10.14722/ndss.2017.23160>

Hussein, S. G., & Rehman, S. M. F. U. (2025). Protocol efficiency and resource utilization in VPN technologies: A comparative analysis of OpenVPN and WireGuard. *Journal of Techniques, 7*(4), 37–42. <https://doi.org/10.51173/jt.v7i4.2768>

Kaufman, C., Hoffman, P., Nir, Y., Eronen, P., & Kivinen, T. (2014). *Internet key exchange protocol version 2 (IKEv2)* (RFC 7296). <https://doi.org/10.17487/RFC7296>

Kent, S., & Seo, K. (2005). *Security architecture for the Internet protocol* (RFC 4301). <https://doi.org/10.17487/RFC4301>
"""

LIMITES = [
    "Todo se ejecutó en una sola PC con máquinas virtuales. Las cifras sirven para comparar las tres VPN entre sí, no para predecir lo que dará un servidor físico.",
    "El programa que genera la carga en el servidor (iperf3) comparte procesador con la VPN, así que parte del uso de CPU es suyo.",
    "Cada VPN se midió en su propia sesión, una después de otra, no intercaladas.",
    "Cada VPN usó su cifrado habitual: ChaCha20-Poly1305 en WireGuard y AES-256-GCM en OpenVPN e IPsec. El tamaño de paquete tampoco es igual.",
    "Los 30 clientes salen por el NAT de Docker. En esas condiciones IKEv2 encapsula el tráfico IPsec en UDP; no se capturó el tráfico para confirmarlo.",
    "En IPsec no hay interfaz de túnel, por lo que sus contadores de túnel quedan sin dato y las marcas de tiempo viajan por la red normal.",
    "El uso de CPU se registró en total, no núcleo por núcleo.",
    "Durante la sesión de WireGuard la máquina cliente tenía además un cliente OpenVPN antiguo en segundo plano, sin servidor al que conectarse (se ve en sus registros).",
]


def comunes():
    maxr = b.med("wireguard", "thr") / b.med("openvpn", "thr")
    ripsec = b.med("wireguard", "thr") / b.med("ipsec", "thr")
    cli = sorted(b.por_cliente("wireguard"), reverse=True)
    rapidos = [x for x in cli if x > 45]
    lentos = [x for x in cli if x <= 45]
    return maxr, ripsec, rapidos, lentos


def veces(x):
    return f"{x:.1f}".replace(".", ",")


def informe():
    maxr, ripsec, rapidos, lentos = comunes()
    perd = {v: b.pings_perdidos(v) for v in b.VPN}
    md = portada("Informe del Proyecto de Unidad III", b.TITULO)
    md += f"""
## 1. INTRODUCCIÓN

### 1.1. El problema

Cuando una empresa permite que su personal trabaje desde fuera, usa una VPN: un túnel cifrado entre cada equipo y la red de la organización. Hay varias tecnologías para hacerlo y la pregunta práctica es cuál responde mejor cuando muchas personas se conectan al mismo tiempo.

Los estudios publicados comparan estas tecnologías en entornos y con métricas distintas (Anyam et al., 2025; Dekker y Spaans, 2020; Hussein y Rehman, 2025). Por eso decidimos medirlas nosotros, en las mismas condiciones.

### 1.2. Objetivo

Comparar el rendimiento de red y el consumo del servidor de **WireGuard**, **OpenVPN** e **IPsec** cuando **30 clientes** usan la VPN a la vez.

### 1.3. Las tres tecnologías en pocas palabras

**WireGuard** es la más reciente. Funciona dentro del núcleo de Linux y tiene muy pocas opciones de configuración (Donenfeld, 2017).

**OpenVPN** trabaja como un programa normal del sistema, fuera del núcleo, y usa certificados y TLS. Es muy conocida y funciona en casi cualquier red.

**IPsec** es un conjunto de normas para proteger el tráfico IP (Kent y Seo, 2005). Las claves se negocian con IKEv2 (Kaufman et al., 2014). Aquí se usó la implementación strongSwan.

## 2. CÓMO SE HIZO LA PRUEBA

### 2.1. Las máquinas

Se usaron cuatro máquinas virtuales con Ubuntu 24.04. La máquina cliente aloja 30 contenedores Docker, y cada uno actúa como una persona distinta, con su propia identidad y su propia dirección dentro del túnel. Los servidores se encendieron de uno en uno.

{fig("arquitectura", "Figura 1. Arquitectura del laboratorio")}
### 2.2. Qué ocurre en cada ronda

{fig("ronda", "Figura 2. Pasos de una ronda")}
En la prueba TCP los 30 clientes envían datos al servidor tan rápido como pueden. En la prueba UDP envían entre todos 200 Mbps, una carga ligera que sirve para medir la estabilidad. De cada prueba se descartan los primeros 5 segundos.

### 2.3. Qué se midió

{tabla([["Variable", "Qué significa", "Cómo se obtuvo"],
        ["Velocidad (throughput)", "Cuántos datos pasan por segundo", "iperf3, cliente por cliente"],
        ["Latencia", "Cuánto tarda un paquete en ir y volver", "ping desde el servidor"],
        ["Jitter", "Cuánto varía ese tiempo", "iperf3 en UDP"],
        ["Pérdida", "Paquetes que no llegan", "iperf3 en UDP"],
        ["CPU del servidor", "Cuánto trabaja el procesador", "Contadores de Linux, cada segundo"],
        ["RAM del servidor", "Cuánta memoria se ocupa", "Contadores de Linux, cada segundo"]])}
### 2.4. Cómo se cuidaron los datos

- Antes de cada sesión se guardó una huella (SHA-256) de los programas usados, para poder demostrar que no cambiaron.
- Al terminar, un programa revisó que no faltara ningún archivo ni hubiera saltos en los registros. Las tres sesiones quedaron **aprobadas**.
- Se conservan los datos crudos. Los resúmenes de este informe usan la **mediana**, que es el valor central y no se altera por unos pocos valores extremos.

## 3. RESULTADOS

### 3.1. Velocidad

WireGuard fue el más rápido: movió {M("wireguard", "thr")} Mbps entre los 30 clientes, unas {veces(ripsec)} veces lo de IPsec ({M("ipsec", "thr")}) y {veces(maxr)} veces lo de OpenVPN ({M("openvpn", "thr")}).

{fig("thr", "Figura 3. Velocidad total, mediana de los segundos medidos")}
{fig("thr_tiempo", "Figura 4. Velocidad total segundo a segundo")}
Las tres se mantienen estables a lo largo de las rondas. Hay algunas caídas al empezar cada ronda y picos aislados cuya causa no se determinó; no cambian la mediana. En una ronda, OpenVPN subió durante unos segundos a cerca de 1 100 Mbps con el procesador casi lleno, algo que tampoco se pudo explicar.

{ev("m-thr")}
### 3.2. Reparto entre los 30 clientes

Que el total sea alto no significa que todos reciban lo mismo. En IPsec y OpenVPN el reparto fue parejo. En WireGuard se formaron dos grupos: {len(rapidos)} clientes alcanzaron entre {b.fmt(min(rapidos))} y {b.fmt(max(rapidos))} Mbps, y {len(lentos)} se quedaron entre {b.fmt(min(lentos))} y {b.fmt(max(lentos))} Mbps. No se determinó la causa.

{fig("clientes", "Figura 5. Velocidad media de cada cliente, de mayor a menor")}
{ev("m-thr")}
### 3.3. Latencia

Sin carga, las tres responden en menos de un milisegundo. La diferencia aparece cuando el túnel está saturado con TCP: OpenVPN llega a {M("openvpn", "lat")} ms, mientras WireGuard ({M("wireguard", "lat")}) e IPsec ({M("ipsec", "lat")}) casi no se alejan entre sí.

{fig("lat", "Figura 6. Latencia en tres situaciones")}
{fig("lat_caja", "Figura 7. Cómo se repartió la latencia con carga TCP")}
Con carga TCP no respondieron {perd["openvpn"][0]} de {perd["openvpn"][1]} pings en OpenVPN, {perd["wireguard"][0]} de {perd["wireguard"][1]} en WireGuard y {perd["ipsec"][0]} de {perd["ipsec"][1]} en IPsec.

{ev("m-lat")}
### 3.4. Jitter y pérdida de paquetes

WireGuard e IPsec quedaron empatados en estabilidad. OpenVPN tuvo un retardo más variable y fue la única con pérdida de paquetes apreciable.

{fig("jit", "Figura 8. Jitter con carga UDP")}
{fig("per", "Figura 9. Paquetes UDP perdidos por cliente")}
{ev("m-jit")}
### 3.5. Procesador del servidor

WireGuard usó el {M("wireguard", "cpu")} % de la CPU con carga TCP, es decir, estuvo cerca de su límite. IPsec usó {M("ipsec", "cpu")} % y OpenVPN {M("openvpn", "cpu")} %.

Aquí hay que tener cuidado: **usar menos CPU no significa ser mejor**. OpenVPN gasta menos porque mueve mucho menos tráfico.

{fig("cpu", "Figura 10. Uso de CPU del servidor")}
{fig("cpu_tiempo", "Figura 11. CPU segundo a segundo con carga TCP")}
{ev("m-cpu")}
### 3.6. Memoria del servidor

Las tres ocuparon alrededor de 400 MB de los 4 GB disponibles. La memoria no limitó ninguna prueba.

{fig("ram", "Figura 12. Memoria ocupada con carga TCP")}
{ev("m-ram")}
### 3.7. Retransmisiones TCP

Cuando un segmento no llega bien, TCP lo vuelve a enviar. IPsec necesitó repetir muchos menos que las otras dos: {M("ipsec", "ret")} por ronda, frente a {M("openvpn", "ret")} de OpenVPN y {M("wireguard", "ret")} de WireGuard. Parte de la diferencia se debe a que WireGuard envía muchos más datos.

{fig("ret", "Figura 13. Retransmisiones por ronda")}
{ev("m-ret")}
## 4. ¿CUÁL CONVIENE?

{medianas(["thr", "base", "lat", "latu", "jit", "per", "cpu", "ram", "ret"])}
{tabla([["Si lo que importa es…", "Elegiríamos", "Porque"],
        ["Velocidad con muchas personas conectadas", "WireGuard", "Fue la que más datos movió"],
        ["Estabilidad y dejar CPU libre", "IPsec", "Poca pérdida, pocas retransmisiones y la mitad de CPU"],
        ["Reparto parejo entre usuarios", "IPsec", "Todos los clientes recibieron casi lo mismo"],
        ["Compatibilidad con redes restrictivas", "Evaluar OpenVPN", "Puede usarse por TCP 443, aunque aquí no se midió"]])}
En este laboratorio OpenVPN quedó detrás en velocidad, latencia, jitter y pérdida. Una explicación posible, que no comprobamos, es que OpenVPN 2 procesa el tráfico en un solo hilo y fuera del núcleo.

## 5. LIMITACIONES

""" + "".join(f"- {x}\n" for x in LIMITES) + f"""
## 6. CONCLUSIONES

1. Con 30 clientes simultáneos, **WireGuard dio la mayor velocidad**, pero llevó el procesador del servidor casi al límite y no repartió por igual entre los clientes.
2. **IPsec fue la más equilibrada**: la mitad de la velocidad de WireGuard, con la mitad de CPU, latencia baja, sin pérdida y con muchas menos retransmisiones.
3. **OpenVPN tuvo el rendimiento más bajo** y fue la única con pérdida de paquetes y latencia alta bajo carga.
4. La memoria del servidor no fue un factor de decisión.
5. Estas conclusiones valen para el laboratorio descrito. Antes de elegir para una organización real conviene repetir la medición sobre su propio hardware y enlace.

## 7. EVIDENCIAS

Todo lo medido está publicado y se puede descargar. La página de evidencias está organizada por métrica y por máquina virtual.

{tabla([["Qué buscar", "Dirección"]] + [[n, f"<{b.EVID}#{a}>"] for n, a in
        (("Velocidad", "m-thr"), ("Latencia", "m-lat"), ("Jitter y pérdida", "m-jit"), ("CPU", "m-cpu"), ("Memoria", "m-ram"),
         ("Retransmisiones", "m-ret"), ("Máquina cliente", "vm-cliente"), ("Servidor WireGuard", "vm-wireguard"),
         ("Servidor OpenVPN", "vm-openvpn"), ("Servidor IPsec", "vm-ipsec"))])}
**Dashboard interactivo:** <{b.SITIO}dashboard/>

**Repositorio:** <{b.REPO}>

"""
    return md + REFERENCIAS


def imrd():
    maxr, ripsec, rapidos, lentos = comunes()
    md = portada("Artículo científico (estructura IMRD)", b.TITULO)
    md += f"""
## RESUMEN

Se compararon WireGuard, OpenVPN e IPsec (strongSwan) con 30 clientes concurrentes simulados en contenedores Docker, en un laboratorio virtualizado, con 10 rondas de análisis por tecnología. WireGuard alcanzó la mayor velocidad total ({M("wireguard", "thr")} Mbps), seguida de IPsec ({M("ipsec", "thr")}) y OpenVPN ({M("openvpn", "thr")}). La latencia con carga TCP fue de {M("wireguard", "lat")}, {M("ipsec", "lat")} y {M("openvpn", "lat")} ms respectivamente. IPsec usó cerca de la mitad de CPU que WireGuard y registró muchas menos retransmisiones. Los resultados valen para el laboratorio descrito.

**Palabras clave:** VPN, WireGuard, OpenVPN, IPsec, rendimiento, concurrencia.

**Abstract.** WireGuard, OpenVPN and IPsec (strongSwan) were compared with 30 concurrent clients running in Docker containers on a virtualised testbed, with 10 analysis rounds each. WireGuard reached the highest aggregate throughput, followed by IPsec and OpenVPN. IPsec used about half the server CPU of WireGuard and showed far fewer TCP retransmissions. Results apply to the described testbed.

## 1. INTRODUCCIÓN

Elegir una tecnología de VPN para acceso remoto exige datos comparables, y los estudios publicados miden en entornos, con métricas y sobre servidores distintos (Anyam et al., 2025; Dekker y Spaans, 2020; Hussein y Rehman, 2025). WireGuard se implementa en el núcleo de Linux (Donenfeld, 2017); IPsec protege el tráfico IP (Kent y Seo, 2005) y negocia sus claves con IKEv2 (Kaufman et al., 2014).

La pregunta de este trabajo es cómo se comportan las tres cuando 30 clientes las usan a la vez, en velocidad, latencia, jitter, pérdida y consumo de CPU y memoria del servidor.

## 2. MÉTODOS

Estudio experimental en una sola PC (Intel Core i5-12400, 16 GB, Windows 10 sin hipervisor, VirtualBox 7.2.14). La máquina cliente (4 vCPU, 4 GB) alojó 30 contenedores, cada uno con identidad propia. Cada servidor (2 vCPU, 4 GB) se midió por separado.

{fig("arquitectura", "Figura 1. Arquitectura del laboratorio")}
Cada ronda incluyó un ping sin carga, una prueba TCP y una prueba UDP (200 Mbps en total) de 15 segundos más 5 descartados. Se ejecutó una ronda de calentamiento, excluida del análisis, y 10 rondas.

La velocidad total es la suma de los 30 clientes en cada segundo medido. La CPU y la memoria se toman solo en segundos con carga TCP. Cada sesión se validó automáticamente (archivos completos, series sin huecos, programas sin cambios). Se reporta la mediana. No se hicieron pruebas de hipótesis.

## 3. RESULTADOS

{medianas(["thr", "base", "lat", "latu", "jit", "per", "cpu", "cpuu", "ram", "ret"])}
{fig("thr", "Figura 2. Velocidad total")}
{fig("lat", "Figura 3. Latencia en tres situaciones")}
{fig("cpu", "Figura 4. CPU del servidor")}
En WireGuard, {len(rapidos)} clientes obtuvieron entre {b.fmt(min(rapidos))} y {b.fmt(max(rapidos))} Mbps y {len(lentos)} entre {b.fmt(min(lentos))} y {b.fmt(max(lentos))} Mbps. En IPsec y OpenVPN el reparto fue parejo.

{ev("m-thr", "Datos y figuras")}
## 4. DISCUSIÓN

WireGuard movió casi el doble que IPsec y más de cuatro veces lo que OpenVPN, con el procesador del servidor casi lleno: en este laboratorio su límite fue la CPU. IPsec ofreció la mitad de esa velocidad con la mitad de CPU y con una conducta más regular.

OpenVPN mostró el menor rendimiento y su servidor descartó paquetes. Que usara menos CPU que WireGuard no indica mayor eficiencia, porque transportó mucho menos tráfico. Como hipótesis, no comprobada, el procesamiento en un solo hilo y en espacio de usuario limitaría su rendimiento.

### Limitaciones

""" + "".join(f"- {x}\n" for x in LIMITES) + """
## 5. CONCLUSIONES

Para priorizar velocidad con muchos usuarios, WireGuard fue la mejor opción del laboratorio; para un comportamiento más estable con menos CPU, IPsec. OpenVPN quedó detrás en las métricas de red. Queda como trabajo futuro repetir la medición en hardware físico y medir la CPU por núcleo.

""" + REFERENCIAS
    return md


NGINX = r"""```
log_format vpn_medicion '$time_iso8601\t$remote_addr\t$request_uri\t$status\t$bytes_sent\t$request_time';
server {
    listen IP_DE_ESCUCHA:80;
    keepalive_timeout 0;
    location /marca/ {
        access_log /var/log/nginx/vpn_medicion_acceso.log vpn_medicion;
        return 204;
    }
}
```"""


def bloque(texto):
    return "```\n" + texto.strip("\n") + "\n```\n"


def paso(n, titulo, texto="", comandos="", esperado=""):
    out = f"#### Paso {n}. {titulo}\n\n"
    if texto:
        out += texto + "\n\n"
    if comandos:
        out += bloque(comandos) + "\n"
    if esperado:
        out += f"**Debes ver:** {esperado}\n\n"
    return out


def manual_despliegue():
    md = portada("Manual de Despliegue", "Cómo montar el laboratorio de las tres VPN, paso a paso")
    md += f"""
## 1. ANTES DE EMPEZAR

Esta guía arma el mismo laboratorio con el que se hicieron las mediciones. Sigue los capítulos en orden. Cada paso indica qué escribir y qué deberías ver.

Los pasos de instalación desde cero se reconstruyeron a partir de la configuración de las máquinas usadas; no se repitieron sobre máquinas nuevas. Los comandos de las corridas sí son los que se ejecutaron.

### 1.1. Qué necesitas

- Una PC con al menos 16 GB de RAM, procesador con virtualización (VT-x) activada en la BIOS y unos 60 GB libres.
- VirtualBox 7.2 y la imagen de **Ubuntu Server 24.04 LTS**.
- El repositorio del proyecto: <{b.REPO}> (carpeta `codigo/corrida_30`).
- Git para Windows (trae `ssh`, `scp` y Git Bash) y Python 3.12.

### 1.2. Qué vas a construir

{tabla([["Máquina", "vCPU", "RAM", "Disco", "IP en la red", "IP en el túnel"],
        ["vm-cliente", "4", "4 GB", "20 GB", "192.168.1.110", "30 clientes"],
        ["vm-wireguard", "2", "4 GB", "15 GB", "192.168.1.120", "10.0.0.1"],
        ["vm-openvpn", "2", "4 GB", "15 GB", "192.168.1.130", "10.8.0.1"],
        ["vm-ipsec", "2", "4 GB", "15 GB", "192.168.1.140", "10.9.0.1"]])}
Las direcciones `192.168.1.x` corresponden a la red donde se hizo la prueba. Si tu router usa otro rango, cámbialas en todos los comandos.

**Regla de memoria:** con 16 GB se encienden solo dos máquinas a la vez, la cliente y un servidor.

## 2. CREAR LAS MÁQUINAS VIRTUALES

### 2.1. Máquina cliente

""" + paso(1, "Crear la máquina", "En VirtualBox pulsa **Nueva**. Nombre: `vm-cliente`. Elige la ISO de Ubuntu Server y **desmarca la instalación desatendida**.") \
        + paso(2, "Asignar recursos", "Memoria: 4048 MB. Procesadores: 4. Disco: 20 GB (dinámico).") \
        + paso(3, "Configurar la red", "En **Configuración → Red**: Adaptador 1 en **Adaptador puente** (tu tarjeta de red activa), tipo Intel PRO/1000 MT Desktop. Adaptador 2 en **Red interna** con el nombre `vpn-lab`.") + f"""
### 2.2. Los tres servidores

Repite los pasos anteriores para `vm-wireguard`, `vm-openvpn` y `vm-ipsec`, con 4096 MB de RAM, 2 procesadores y 15 GB de disco.

## 3. INSTALAR UBUNTU SERVER

Haz esto en cada una de las cuatro máquinas.

""" + paso(1, "Arrancar el instalador", "Enciende la máquina y elige **Try or Install Ubuntu Server**.") \
        + paso(2, "Idioma y teclado", "Elige el idioma y la distribución de teclado que uses.") \
        + paso(3, "Tipo de instalación", "Selecciona **Ubuntu Server** (la opción por defecto). Deja red, proxy y espejo como están.") \
        + paso(4, "Disco", "Usa **todo el disco** y desmarca **Set up this disk as an LVM group**. Confirma el formateo del disco virtual.") \
        + paso(5, "Usuario", "Nombre de usuario: `labuser`. Nombre del servidor: el de la máquina (por ejemplo `vm-cliente`). Pon una contraseña propia y no la anotes en el proyecto.") \
        + paso(6, "SSH", "Marca **Install OpenSSH server**. No instales snaps adicionales.") \
        + paso(7, "Reiniciar", "Cuando aparezca **Reboot Now**, pulsa Enter.", "", "la pantalla de inicio de sesión con el nombre de la máquina.") + f"""
## 4. CONFIGURAR LA RED

""" + paso(1, "Evitar que se reescriba la configuración", "En cada máquina:",
           "echo 'network: {config: disabled}' | sudo tee /etc/cloud/cloud.cfg.d/99-disable-network-config.cfg") \
        + paso(2, "Poner la IP fija", "Edita `/etc/netplan/50-cloud-init.yaml`. Este es el ejemplo para `vm-cliente`; en cada servidor cambia las dos direcciones.", """
network:
  version: 2
  ethernets:
    enp0s3:
      addresses: [192.168.1.110/24]
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [8.8.8.8]
    enp0s8:
      addresses: [192.168.100.10/24]""") \
        + paso(3, "Aplicar y comprobar", "", "sudo netplan apply\nip -br a", "`enp0s3` con la dirección que escribiste.") \
        + paso(4, "Entrar desde Windows", "En PowerShell:", "ssh labuser@192.168.1.110", "el indicador `labuser@vm-cliente`.") + f"""
## 5. PREPARAR LA MÁQUINA CLIENTE

""" + paso(1, "Instalar programas", "En `vm-cliente`:", """
sudo apt update
sudo apt install -y docker.io wireguard-tools openvpn strongswan iperf3 python3 curl
sudo systemctl start docker""") \
        + paso(2, "Copiar el código", "En Windows, dentro de la carpeta del repositorio:", """
scp -r codigo/corrida_30/scripts codigo/corrida_30/docker codigo/corrida_30/openvpn codigo/corrida_30/ipsec codigo/corrida_30/config_*.env codigo/corrida_30/config_sesion.env labuser@192.168.1.110:/tmp/""") \
        + paso(3, "Colocarlo en su sitio", "En `vm-cliente`:", """
sudo mkdir -p /srv/lab/salida
cd /tmp && sudo cp -r scripts docker openvpn ipsec config_*.env /srv/lab/
sudo chmod +x /srv/lab/scripts/*.sh /srv/lab/openvpn/*.sh /srv/lab/ipsec/*.sh""",
               "`ls /srv/lab` muestra `docker ipsec openvpn salida scripts` y los archivos de configuración.") \
        + paso(4, "Preparar los servidores", "En cada servidor instala lo común y copia `scripts` y la carpeta de su VPN a `/srv/lab` de la misma forma:",
               "sudo apt install -y iperf3 nginx python3\nsudo systemctl disable --now iperf3.service") + f"""
## 6. SERVIDOR WIREGUARD

""" + paso(1, "Instalar y crear la llave del servidor", "En `vm-wireguard`:", """
sudo apt install -y wireguard
sudo sh -c 'umask 077; wg genkey | tee /etc/wireguard/srv.key | wg pubkey > /etc/wireguard/srv.pub'
sudo cat /etc/wireguard/srv.pub""", "una línea de 44 caracteres. Es la llave **pública**; anótala.") \
        + paso(2, "Crear wg0.conf", "Edita `/etc/wireguard/wg0.conf`. La llave privada es el contenido de `srv.key` y nunca se publica.", """
[Interface]
Address = 10.0.0.1/24
ListenPort = 51820
PrivateKey = <contenido de srv.key>""") \
        + paso(3, "Levantar el túnel", "", "sudo systemctl enable --now wg-quick@wg0\nsudo wg show wg0", "`listening port: 51820`.") \
        + paso(4, "Crear las 30 identidades", "En `vm-cliente`:", """
sudo /srv/lab/scripts/generar_clientes_wg.sh --endpoint 192.168.1.120:51820 --srv-pub <llave pública del servidor>
sudo cp /srv/lab/peers_servidor.conf /tmp/ && sudo chmod 644 /tmp/peers_servidor.conf
scp /tmp/peers_servidor.conf labuser@192.168.1.120:/tmp/""", "30 archivos en `/srv/lab/configs`. El archivo que se copia solo tiene llaves públicas.") \
        + paso(5, "Registrar los clientes en el servidor", "En `vm-wireguard`:", """
sudo sh -c 'cat /tmp/peers_servidor.conf >> /etc/wireguard/wg0.conf'
sudo wg addconf wg0 /tmp/peers_servidor.conf
sudo wg show wg0 | grep -c '^peer'""", "`30`.") \
        + paso(6, "Dar túnel a la propia máquina cliente", "El programa que dirige la prueba corre fuera de los contenedores y necesita llegar a `10.0.0.1`. En `vm-cliente`:", """
sudo sh -c 'umask 077; wg genkey | tee /etc/wireguard/host.key | wg pubkey > /etc/wireguard/host.pub'
# /etc/wireguard/wg0.conf
[Interface]
Address = 10.0.0.2/24
PrivateKey = <contenido de host.key>
[Peer]
PublicKey = <llave pública del servidor>
Endpoint = 192.168.1.120:51820
AllowedIPs = 10.0.0.0/24""") \
        + paso(7, "Registrar ese cliente y encender", "En `vm-wireguard` y luego en `vm-cliente`:", """
sudo wg set wg0 peer <llave de host.pub> allowed-ips 10.0.0.2/32     # en el servidor
sudo systemctl start wg-quick@wg0                                    # en el cliente
ping -c 3 10.0.0.1                                                   # en el cliente""", "3 respuestas, 0 % de pérdida.") \
        + paso(8, "Levantar los 30 contenedores", "En `vm-cliente`:", """
sudo /srv/lab/scripts/contenedores.sh construir
sudo /srv/lab/scripts/contenedores.sh subir 30
sudo /srv/lab/scripts/contenedores.sh estado""", "`contenedores_corriendo=30` y `responden_al_servidor=30`.") + f"""
## 7. SERVIDOR OPENVPN

Se usa una instancia propia del laboratorio, que no modifica `/etc/openvpn`.

""" + paso(1, "Instalar", "En `vm-openvpn` y en `vm-cliente`:", "sudo apt install -y openvpn") \
        + paso(2, "Crear la autoridad y el certificado del servidor", "En el servidor:", "sudo /srv/lab/openvpn/ovpn_servidor.sh pki") \
        + paso(3, "Pedir los 31 certificados", "En el cliente (30 contenedores más la propia máquina):", """
sudo /srv/lab/openvpn/ovpn_clientes.sh solicitudes
sudo sh -c 'mkdir -p /tmp/csr && cp /srv/lab/openvpn/csr/*.csr /tmp/csr/ && chmod -R 755 /tmp/csr'
scp /tmp/csr/*.csr labuser@192.168.1.130:/tmp/""", "`solicitudes=31`. Las solicitudes son públicas.") \
        + paso(4, "Firmarlos", "En el servidor:", """
sudo cp /tmp/*.csr /srv/lab/openvpn/csr/
sudo /srv/lab/openvpn/ovpn_servidor.sh firmar""", "`certificados_firmados=31`.") \
        + paso(5, "Devolver los certificados", "Copia **solo** `ca.crt` y la carpeta `certs` del servidor al cliente. Las llaves `.key` no se copian nunca.", """
sudo sh -c 'mkdir -p /tmp/pub && cp /srv/lab/openvpn/ca.crt /srv/lab/openvpn/certs/*.crt /tmp/pub/ && chmod -R 755 /tmp/pub'
scp /tmp/pub/* labuser@192.168.1.110:/tmp/          # desde el servidor
sudo cp /tmp/ca.crt /srv/lab/openvpn/               # en el cliente
sudo cp /tmp/cliente*.crt /srv/lab/openvpn/certs/""") \
        + paso(6, "Configurar los clientes y construir la imagen", "En el cliente:", """
sudo /srv/lab/openvpn/ovpn_clientes.sh configurar 192.168.1.130
cd /srv/lab && sudo docker build -f openvpn/Dockerfile -t ovpn-cli:lab docker/""") \
        + paso(7, "Encender", "Primero el servidor, luego los clientes. Esto reemplaza los contenedores de WireGuard.", """
sudo /srv/lab/openvpn/ovpn_servidor.sh iniciar      # en el servidor
sudo /srv/lab/openvpn/ovpn_clientes.sh subir        # en el cliente
sudo /srv/lab/openvpn/ovpn_servidor.sh estado       # en el servidor""",
               "30 contenedores respondiendo, `host=responde` y `clientes_conectados=31`.") + f"""
## 8. SERVIDOR IPSEC

""" + paso(1, "Instalar", "En `vm-ipsec` y en `vm-cliente`:", "sudo apt install -y strongswan") \
        + paso(2, "Detener el IPsec de la máquina cliente", "Los contenedores usan su propio strongSwan:", "sudo systemctl stop strongswan-starter") \
        + paso(3, "Certificados", "Igual que en OpenVPN, con 30 solicitudes:", """
sudo /srv/lab/ipsec/ipsec_servidor.sh pki             # servidor
sudo /srv/lab/ipsec/ipsec_clientes.sh solicitudes     # cliente; copia csr/*.csr al servidor
sudo /srv/lab/ipsec/ipsec_servidor.sh firmar          # servidor; devuelve ca.crt y certs/*.crt""",
               "`solicitudes=30` y `certificados_firmados=30`.") \
        + paso(4, "Configurar y construir", "En el cliente:", """
sudo /srv/lab/ipsec/ipsec_clientes.sh configurar 192.168.1.140
cd /srv/lab && sudo docker build -t ipsec-cli:lab -f ipsec/Dockerfile .""") \
        + paso(5, "Encender", "El script del servidor respalda `/etc/ipsec.conf` e `ipsec.secrets` antes de cambiarlos.", """
sudo /srv/lab/ipsec/ipsec_servidor.sh iniciar        # servidor
sudo /srv/lab/ipsec/ipsec_clientes.sh subir          # cliente
sudo /srv/lab/ipsec/ipsec_servidor.sh estado         # servidor""",
               "30 contenedores respondiendo y `clientes_conectados=30`.") \
        + "Al terminar, `sudo /srv/lab/ipsec/ipsec_servidor.sh detener` devuelve la configuración original.\n" + f"""
## 9. MARCAS DE TIEMPO CON NGINX

Nginx se usa únicamente para anotar cuándo empieza y termina cada prueba, con el reloj del servidor.

""" + paso(1, "Crear el archivo", "En cada servidor, crea `/etc/nginx/conf.d/vpn_medicion.conf` con este contenido:") + NGINX + "\n\n" + tabla(
        [["Servidor", "IP_DE_ESCUCHA"], ["vm-wireguard", "10.0.0.1"], ["vm-openvpn", "10.8.0.1"], ["vm-ipsec", "192.168.1.140"]]) + "\n" \
        + paso(2, "Aplicar", "El túnel debe estar encendido antes.", "sudo nginx -t && sudo systemctl restart nginx") \
        + paso(3, "Comprobar", "Desde `vm-cliente`, con la IP de la tabla:",
               "curl -s -o /dev/null -w '%{http_code}\\n' http://10.0.0.1/marca/prueba", "`204`.") + f"""
## 10. ARRANCAR WINDOWS SIN HIPERVISOR

Con el hipervisor de Windows activo, VirtualBox funciona de otra manera y las mediciones no son comparables.

""" + paso(1, "Crear una entrada de arranque", "En PowerShell **como administrador**, una sola vez:", """
bcdedit /copy "{current}" /d "Windows sin hipervisor"
bcdedit /set "{identificador que devolvió el comando}" hypervisorlaunchtype off""") \
        + paso(2, "Reiniciar y elegir esa entrada", "Después comprueba:",
               "(Get-CimInstance Win32_ComputerSystem).HypervisorPresent", "`False`.") + f"""
## 11. PROBLEMAS QUE APARECIERON Y CÓMO SE RESOLVIERON

{tabla([["Síntoma", "Causa", "Solución"],
        ["Solo arrancan 29 servidores iperf3", "El servicio iperf3 del sistema ocupa el puerto 5201", "`sudo systemctl stop iperf3.service`"],
        ["No se encuentra el socket de Docker", "El servicio estaba apagado", "`sudo systemctl start docker`"],
        ["Las pruebas terminan sin ningún archivo", "Se cambió la carpeta `salida` con los contenedores encendidos", "`docker restart` de los 30 contenedores"],
        ["`/marca/` devuelve 404 en IPsec", "nginx no escuchaba en 192.168.1.140", "Agregar `listen 192.168.1.140:80;`"],
        ["Aparece un contenedor ajeno consumiendo CPU", "Otro laboratorio arrancaba solo con Docker", "`docker stop` del contenedor ajeno"],
        ["Menos de 9 GB libres antes de encender", "Navegador y otras aplicaciones abiertas", "Cerrarlas antes de medir"]])}
## 12. SEGURIDAD Y EVIDENCIAS

- Las llaves privadas se quedan en las máquinas virtuales. No se copian a Windows ni al repositorio.
- Antes de publicar, el programa `publicar_datos.py` rechaza archivos con llaves y quita las rutas con nombres de usuario.

{ev("vm-cliente", "Evidencia de cada máquina")}
"""
    return md


def manual_usuario():
    md = portada("Manual de Usuario", "Cómo hacer una corrida y leer los resultados")
    md += f"""
## 1. QUÉ HACE ESTE SISTEMA

Pone a 30 clientes a usar una VPN al mismo tiempo, mide lo que pasa en el servidor y presenta los resultados en una página web. Sirve para cualquiera de las tres VPN del laboratorio y se puede adaptar a otro.

Antes de usar este manual las máquinas deben estar montadas según el **Manual de Despliegue**.

{tabla([["Archivo", "Para qué sirve", "Dónde corre"],
        ["`config_sesion.env`", "Parámetros de la corrida", "vm-cliente"],
        ["`correr_sesion.sh`", "Dirige las rondas", "vm-cliente"],
        ["`servidor_iperf3.sh`", "Recibe el tráfico de los 30 clientes", "Servidor VPN"],
        ["`registrador.py`", "Anota CPU, RAM y red cada segundo", "Las dos máquinas"],
        ["`extraer_concurrencia.py`", "Convierte los registros en tablas", "Windows"],
        ["`validar_sesion.py`", "Aprueba o rechaza la sesión", "Windows"],
        ["`por_variable.py`", "Separa los datos por variable", "Windows"]])}
## 2. ANTES DE CADA CORRIDA

- Windows arrancado sin hipervisor (`HypervisorPresent` en `False`).
- Al menos 9 GB de RAM libres y ningún navegador abierto.
- Solo dos máquinas encendidas: `vm-cliente` y el servidor de la VPN que vas a medir.
- Los 30 contenedores respondiendo (último paso del capítulo de esa VPN en el Manual de Despliegue).

## 3. ELEGIR LA VPN

{tabla([["VPN", "Servidor", "Configuración", "IP en el túnel", "Interfaz (`--tun`)", "Ping del servidor a"],
        ["WireGuard", "192.168.1.120", "config_sesion.env", "10.0.0.1", "wg0", "10.0.0.11"],
        ["OpenVPN", "192.168.1.130", "config_openvpn.env", "10.8.0.1", "tun0", "10.8.0.11"],
        ["IPsec", "192.168.1.140", "config_ipsec.env", "10.9.0.1", "ninguno", "10.9.0.11"]])}
En los pasos siguientes se usa WireGuard como ejemplo. Para las otras, cambia esos cuatro valores.

## 4. HACER UNA CORRIDA

""" + paso(1, "Ponerle nombre a la sesión", "En las dos máquinas virtuales usa el mismo nombre:",
           "SES=wg_20261210_1607\nsudo mkdir -p /srv/lab/salida/$SES/csv /srv/lab/salida/$SES/logs/servidor\nsudo chown -R labuser /srv/lab/salida/$SES") \
        + paso(2, "Ajustar la configuración", "En `vm-cliente` edita `/srv/lab/config_sesion.env`: escribe el nombre en `SESION` y la evidencia del arranque en `EVIDENCIA_HIPERVISOR`.") + tabla(
        [["Parámetro", "Valor usado", "Qué hace"], ["NIVELES", "30", "Clientes que generan carga a la vez"],
         ["RONDAS", "10", "Rondas de análisis, además de la ronda 0"], ["DUR_TCP_S y DUR_UDP_S", "15", "Segundos medidos por prueba"],
         ["OMITIR_S", "5", "Segundos iniciales que se descartan"], ["TASA_UDP_TOTAL_MBPS", "200", "Carga UDP total entre todos"],
         ["IP_SRV_TUN", "10.0.0.1", "Servidor dentro del túnel"], ["IP_MARCA", "solo IPsec", "Dónde escucha nginx si no es el túnel"]]) + "\n" \
        + paso(3, "Encender los receptores y el registro en el servidor", "", """
PUERTO_BASE=5200 /srv/lab/scripts/servidor_iperf3.sh iniciar 30
cd /srv/lab/salida/$SES
sudo nohup python3 /srv/lab/scripts/registrador.py --rol servidor --salida $PWD/csv/recursos_servidor_1hz.csv --nic enp0s3 --tun wg0 > /tmp/registro.log 2>&1 &
nohup ping -D -i 0.2 10.0.0.11 > logs/servidor/ping_servidor_cliente.txt &
sudo wc -l /var/log/nginx/vpn_medicion_acceso.log""",
               "`iperf3_servidores_activos=30`. Anota el número de líneas del registro de nginx.") \
        + paso(4, "Encender el registro en el cliente y correr", "En `vm-cliente`:", """
sudo nohup python3 /srv/lab/scripts/registrador.py --rol cliente --salida /srv/lab/salida/$SES/csv/recursos_cliente_1hz.csv --nic enp0s3 --tun wg0 > /tmp/registro.log 2>&1 &
sudo /srv/lab/scripts/correr_sesion.sh /srv/lab/config_sesion.env""",
               "una línea por prueba terminada, con `salidas=30/30 OK`.") \
        + paso(5, "Comprobar a los dos minutos", "En otra ventana:",
               "ls /srv/lab/salida/$SES/json/cliente/tcp_r0_*.json | wc -l", "`30`. Si sale 0, detén la corrida y revisa el capítulo de problemas.") \
        + paso(6, "Detener al terminar", "La corrida dura unos 17 minutos. Después:", """
sudo pkill -TERM -f registrador.py        # en las dos máquinas
pkill ping                                # en el servidor
/srv/lab/scripts/servidor_iperf3.sh detener""") + f"""
## 5. COPIAR Y PROCESAR LOS DATOS

""" + paso(1, "Copiar a Windows", "Desde Git Bash, en la carpeta `codigo/corrida_30`:", """
mkdir -p datos/$SES/logs/servidor datos/$SES/scripts_usados
scp -r labuser@192.168.1.110:/srv/lab/salida/$SES/. datos/$SES/
scp labuser@192.168.1.120:/srv/lab/salida/$SES/csv/* datos/$SES/csv/
scp labuser@192.168.1.120:/srv/lab/salida/$SES/logs/servidor/* datos/$SES/logs/servidor/
cp config_sesion.env datos/$SES/""") \
        + paso(2, "Copiar el registro de nginx", "En el servidor guarda solo las líneas nuevas (N es el número anotado) y cópialas como `logs/servidor/nginx_marcas.log`:",
               "sudo tail -n +$((N+1)) /var/log/nginx/vpn_medicion_acceso.log > /tmp/nginx_marcas.log") \
        + paso(3, "Guardar la huella de los programas", "", """
cp -r scripts docker config_sesion.env datos/$SES/scripts_usados/
( cd datos/$SES/scripts_usados && find . -type f ! -name SHA256SUMS.txt -exec sha256sum {} + > SHA256SUMS.txt )""") \
        + paso(4, "Extraer, validar y separar por variable", "", """
python scripts/extraer_concurrencia.py --sesion datos/$SES
python scripts/validar_sesion.py --sesion datos/$SES
python por_variable.py datos/$SES""", "`-> APROBADA` y ocho archivos en `datos/<SESION>/variables`.") + f"""
## 6. PUBLICAR LOS RESULTADOS

""" + paso(1, "Pasarlos al repositorio", "Desde la raíz del repositorio. Solo acepta sesiones aprobadas; si ya hay una publicada de esa VPN, renombra antes su carpeta en `datos`:",
           "python herramientas/publicar_datos.py wireguard codigo/corrida_30/datos/$SES") \
        + paso(2, "Regenerar documentos y subir", "", """
python herramientas/generar_documentos.py
git add -A
git commit -m "Nueva corrida"
git push""") + f"""
## 7. LEER EL DASHBOARD

El dashboard está en <{b.SITIO}dashboard/>. No necesita instalar nada.

{fig("dash_general", "Figura 1. Pestaña General")}
En **General** se compara todo: un resumen por VPN, una tarjeta por métrica con la mejor marcada y las gráficas de velocidad por ronda y reparto entre clientes.

{fig("dash_wireguard", "Figura 2. Pestaña de una VPN")}
En la pestaña de cada VPN el número grande es la **mediana**. Debajo aparecen el mínimo, el máximo y el valor bajo el que queda el 95 % de las muestras. Al final se descargan los datos crudos.

### 7.1. Cómo interpretar cada número

{tabla([["Métrica", "Mejor si es", "Ojo con"],
        ["Velocidad total", "Alta", "Un total alto puede repartirse mal entre clientes"],
        ["Latencia", "Baja", "Compárala con y sin carga"],
        ["Jitter y pérdida", "Bajos", "Se miden con carga UDP ligera"],
        ["CPU", "No se compara sola", "Depende de cuánto tráfico se mueve"],
        ["RAM", "Baja", "Aquí no fue un límite"]])}
## 8. USARLO EN TU PROPIO SISTEMA

""" + paso(1, "Cambia las direcciones", "Sustituye las IP, la interfaz de red (`--nic`) y la del túnel (`--tun`) por las tuyas.") \
        + paso(2, "Cambia la cantidad de clientes", "Genera las identidades con `--n` y ajusta `NIVELES` y `CLIENTES_TOTALES`.") \
        + paso(3, "Cambia de VPN", "Solo necesitas una imagen de contenedor que levante tu túnel y copie `carga_cliente.sh`. El resto del proceso no depende del protocolo.") + f"""
{ev("m-thr", "Ejemplo de resultados y evidencias")}
"""
    return md
