"""Crea el .zip de la extensión para subirlo a la Chrome Web Store (o a la tienda de Edge).

    python extension/tienda/empaquetar.py

Deja fuera lo que solo sirve para probar (pruebas/, prueba.html, prueba.js) y esta carpeta.
El zip sale en extension/tienda/guardian_ia_extension_<versión>.zip.
"""

import json
import zipfile
from pathlib import Path

EXTENSION = Path(__file__).resolve().parent.parent
FUERA = {"pruebas", "tienda", "prueba.html", "prueba.js", "LEEME.md"}


def empaquetar() -> Path:
    version = json.loads((EXTENSION / "manifest.json").read_text(encoding="utf-8"))["version"]
    destino = EXTENSION / "tienda" / f"guardian_ia_extension_{version}.zip"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for ruta in sorted(EXTENSION.rglob("*")):
            relativa = ruta.relative_to(EXTENSION)
            if ruta.is_file() and not set(relativa.parts) & FUERA:
                z.write(ruta, relativa.as_posix())
    return destino


if __name__ == "__main__":
    print(f"Creado {empaquetar()}")
