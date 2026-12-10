#!/usr/bin/env python3
"""Copia una sesión validada al repositorio, quitando rutas con el usuario y rechazando llaves.

Uso: python herramientas/publicar_datos.py <wireguard|openvpn|ipsec> <carpeta de la sesión>
"""
import re
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
vpn, sesion = sys.argv[1], Path(sys.argv[2])
if vpn not in ("wireguard", "openvpn", "ipsec"):
    sys.exit("VPN no válida")
validacion = sesion / "validacion.txt"
if not validacion.exists() or "APROBADA" not in validacion.read_text(encoding="utf-8", errors="replace"):
    sys.exit("La sesión no está APROBADA: no se publica")

USUARIO = re.compile(r"((?:[A-Za-z]:|/[a-z])?[\\/]+Users[\\/]+)[^\\/\s\"',]+", re.I)
LLAVE = re.compile(r"BEGIN [A-Z ]*PRIVATE KEY|(?:PrivateKey|PresharedKey)\s*=\s*[A-Za-z0-9+/]{42,}=")

archivos = [f for f in sesion.rglob("*") if f.is_file() and "__pycache__" not in f.parts]
extra = sesion.parent.parent / "logs" / "comandos_ejecutados.csv"
textos = {}
for f in archivos + ([extra] if extra.exists() else []):
    if f.suffix in (".key", ".pem") or "claves" in f.parts:
        sys.exit(f"Archivo de claves dentro de la sesión: {f.name}")
    texto = f.read_bytes().decode("utf-8", errors="surrogateescape")
    if LLAVE.search(texto):
        sys.exit(f"Posible llave privada en {f.name}: no se publica nada")
    rel = f.relative_to(sesion) if f in archivos else Path("logs") / f.name
    textos[rel] = USUARIO.sub(r"\1usuario", texto)

destino = RAIZ / "datos" / vpn
if destino.exists():
    sys.exit(f"{destino} ya existe: renómbralo antes de publicar otra sesión")
for rel, texto in textos.items():
    ruta = destino / rel if rel.parts[0] == "variables" else destino / "sesion" / rel
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(texto.encode("utf-8", errors="surrogateescape"))
if (destino / "variables").exists():
    paquete = shutil.make_archive(str(destino / f"sesion_{vpn}"), "zip", destino / "sesion")
    print("Paquete:", Path(paquete).name)
print(f"{len(textos)} archivos publicados en {destino}")
