"""Genera un código QR que apunta al catálogo digital de Calmira Distribuciones.

Uso:
    python scripts/generar_qr.py [URL]

Si no se pasa URL, usa la variable de entorno CATALOG_URL o, por defecto,
http://localhost:8080 (la dirección donde se sirva la carpeta `catalogo/`,
por ejemplo con `python -m http.server 8080` ejecutado dentro de esa carpeta).

Para que el QR funcione desde un celular, la URL debe apuntar a la IP de la
red local del equipo (no a localhost), por ejemplo http://192.168.1.50:8080.
Averiguar la IP con `ipconfig` (buscar "Dirección IPv4").

Requiere el paquete `qrcode` (ya instalado en este entorno):
    pip install qrcode[pil]
"""
import os
import sys

import qrcode

DEFAULT_URL = "http://localhost:8080"


def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CATALOG_URL", DEFAULT_URL)

    img = qrcode.make(url)
    out_path = os.path.join(os.path.dirname(__file__), "..", "catalogo", "qr_catalogo.png")
    out_path = os.path.abspath(out_path)
    img.save(out_path)

    print(f"QR generado para: {url}")
    print(f"Guardado en: {out_path}")
    if "localhost" in url or "127.0.0.1" in url:
        print()
        print("Aviso: esta URL solo funciona en este mismo equipo.")
        print("Para escanearlo desde un celular, usa la IP de la red local")
        print("(ver 'ipconfig') en lugar de localhost, por ejemplo:")
        print("  python scripts/generar_qr.py http://192.168.1.50:8080")


if __name__ == "__main__":
    main()
