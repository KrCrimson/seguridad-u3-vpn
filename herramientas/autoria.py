"""Pone como autores a los integrantes en las propiedades de Word y PowerPoint (Word guarda el usuario del equipo)."""
from docx import Document
from pptx import Presentation

import base as b

AUTOR = "S. Arce Bracamonte; M. Flores Ramos"
carpeta = b.RAIZ / "documentos" / "u3"
for ruta in sorted(carpeta.glob("*.docx")) + [carpeta / "Presentacion_U3.pptx"]:
    d = (Document if ruta.suffix == ".docx" else Presentation)(ruta)
    p = d.core_properties
    p.author = p.last_modified_by = AUTOR
    p.title = ruta.stem.replace("_", " ")
    p.comments = ""
    d.save(ruta)
    print(ruta.name, "ok")
