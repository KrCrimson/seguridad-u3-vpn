# WireGuard, OpenVPN e IPsec con 30 clientes a la vez

**Proyecto de Unidad III** · Seguridad de Tecnología de Información · Universidad Privada de Tacna · 2026
Sebastian Rodrigo Arce Bracamonte · Mario Antonio Flores Ramos · Brian Danilo Chite Quispe · Docente: Mag. Renzo Alberto Taco Coayla

## 👉 Empiece aquí: [https://krcrimson.github.io/seguridad-u3-vpn/](https://krcrimson.github.io/seguridad-u3-vpn/)

## Ruta de revisión

```mermaid
flowchart LR
    A[1. Informe] --> B[2. Dashboard] --> C[3. Evidencias] --> D[4. Manuales] --> E[5. Código y datos] --> F[6. Laboratorios]
```

| Paso | Qué va a ver | Abrir |
|---|---|---|
| **1** | El informe del proyecto: qué se hizo y qué salió | [Informe (PDF)](documentos/u3/Informe_U3.pdf) · [Word](documentos/u3/Informe_U3.docx) |
| **2** | Las tres VPN comparadas en gráficas | [Dashboard](https://krcrimson.github.io/seguridad-u3-vpn/dashboard/) |
| **3** | La prueba de cada resultado, por métrica y por máquina virtual | [Evidencias](https://krcrimson.github.io/seguridad-u3-vpn/evidencias/) · [Anexo (PDF)](documentos/u3/Anexo_Evidencias.pdf) |
| **4** | Cómo montarlo y cómo usarlo, paso a paso | [Despliegue](documentos/u3/Manual_Despliegue.pdf) · [Usuario](documentos/u3/Manual_Usuario.pdf) |
| **5** | Los programas y los datos crudos | [codigo/](codigo/) · [datos/](datos/) |
| **6** | Los laboratorios del curso | [laboratorios/](laboratorios/) |

## Resultado en una tabla (30 clientes, medianas)

| | WireGuard | OpenVPN | IPsec |
|---|---|---|---|
| Velocidad total | **1 899 Mbps** | 439 Mbps | 994 Mbps |
| Latencia con carga TCP | **3,5 ms** | 25 ms | 4,0 ms |
| CPU del servidor | 92 % | 59 % | 50 % |

WireGuard fue el más rápido, IPsec el más equilibrado y OpenVPN quedó último. Detalles y límites en el informe.

## Lo que pide la entrega y dónde está

| Entregable | Dónde |
|---|---|
| Informe en PDF y Word con enlace a GitHub Pages | [PDF](documentos/u3/Informe_U3.pdf) · [Word](documentos/u3/Informe_U3.docx) |
| Sitio en GitHub Pages | [https://krcrimson.github.io/seguridad-u3-vpn/](https://krcrimson.github.io/seguridad-u3-vpn/) |
| Artículo IMRD | [PDF](documentos/u3/Articulo_IMRD.pdf) · [Word](documentos/u3/Articulo_IMRD.docx) |
| Manual de despliegue | [PDF](documentos/u3/Manual_Despliegue.pdf) · [Word](documentos/u3/Manual_Despliegue.docx) |
| Manual de usuario | [PDF](documentos/u3/Manual_Usuario.pdf) · [Word](documentos/u3/Manual_Usuario.docx) |
| Presentación | [PowerPoint](documentos/u3/Presentacion_U3.pptx) · [PDF](documentos/u3/Presentacion_U3.pdf) |
| Mínimo 80 PDF | [referencias/](referencias/) (82 PDF) |
| Evidencias del proyecto | [Evidencias](https://krcrimson.github.io/seguridad-u3-vpn/evidencias/) · [datos/](datos/) |
| Resumen en una hoja | [PDF](documentos/u3/Resumen_3_VPN.pdf) |

## Qué hay en cada carpeta

| Carpeta | Contenido |
|---|---|
| [documentos/](documentos/) | Informe, artículo, manuales, anexo y presentación |
| [dashboard/](dashboard/) | Página que compara las tres VPN |
| [evidencias/](evidencias/) | Página de evidencias |
| [datos/](datos/) | Mediciones crudas de cada VPN |
| [codigo/](codigo/) | Programas de las corridas |
| [herramientas/](herramientas/) | Programas que generan los documentos |
| [referencias/](referencias/) | Fuentes bibliográficas |
| [laboratorios/](laboratorios/) | Laboratorios del curso, uno por integrante |
