"""OCR local: leer el texto de imágenes y de PDF escaneados, sin mandarlos a ningún sitio.

Una foto de un DNI, una captura con una conversación o un PDF escaneado no tienen
«texto» para el ordenador: son píxeles. Sin OCR, el Guardián no podía ver qué datos
llevaban ni si escondían órdenes para la IA (hay ataques que escriben la orden en
la imagen con letra casi del color del fondo, para que tú no la veas y la IA sí).

Usa Tesseract, el OCR libre de Google, que funciona en tu PC. Es opcional: si no
está instalado, el Guardián lo dice y sigue funcionando con todo lo demás.
  Windows: https://github.com/UB-Mannheim/tesseract/wiki (marca el idioma español)
  Linux:   sudo apt install tesseract-ocr tesseract-ocr-spa
"""

import io
import os
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Optional

EXTENSIONES_IMAGEN = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
FIRMAS_IMAGEN = (b"\x89PNG", b"\xff\xd8\xff", b"II*\x00", b"MM\x00*", b"BM")
MAX_PAGINAS_OCR = 20  # un PDF escaneado enorme tardaría mucho: se leen las primeras páginas
ESPERA = 120  # segundos como mucho por imagen
RUTAS_WINDOWS = (r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe")
COMO_INSTALAR = ("Para leer imágenes y PDF escaneados hace falta el OCR local Tesseract: en Windows, instálalo desde "
                 "https://github.com/UB-Mannheim/tesseract/wiki (marca el idioma español); en Linux, "
                 "sudo apt install tesseract-ocr tesseract-ocr-spa.")


class ErrorOCR(Exception):
    pass


def es_imagen(datos: bytes, extension: str = "") -> bool:
    return extension.lower() in EXTENSIONES_IMAGEN or datos[:4].startswith(FIRMAS_IMAGEN) or \
        (datos[:4] == b"RIFF" and datos[8:12] == b"WEBP")


@lru_cache(maxsize=1)
def buscar_tesseract() -> Optional[str]:
    """Dónde está Tesseract: la variable GUARDIAN_TESSERACT, el PATH o la carpeta de siempre en Windows."""
    for candidato in (os.environ.get("GUARDIAN_TESSERACT"), shutil.which("tesseract"), *RUTAS_WINDOWS):
        if candidato and os.path.isfile(candidato):
            return candidato
    return None


@lru_cache(maxsize=1)
def idiomas() -> tuple[str, ...]:
    tesseract = buscar_tesseract()
    if not tesseract:
        return ()
    try:
        salida = subprocess.run([tesseract, "--list-langs"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return ()
    return tuple(linea.strip() for linea in salida.splitlines()[1:] if linea.strip() and linea.strip() != "osd")


def disponible() -> bool:
    return bool(buscar_tesseract() and idiomas())


def texto_de_imagen(datos: bytes, sufijo: str = ".png") -> str:
    """Pasa una imagen por Tesseract y devuelve el texto. Español e inglés si están instalados."""
    tesseract = buscar_tesseract()
    if not tesseract:
        raise ErrorOCR(COMO_INSTALAR)
    lenguas = "+".join(i for i in ("spa", "eng") if i in idiomas()) or idiomas()[0]
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / f"imagen{sufijo if sufijo in EXTENSIONES_IMAGEN else '.png'}"
        ruta.write_bytes(datos)
        try:
            r = subprocess.run([tesseract, str(ruta), "stdout", "-l", lenguas], capture_output=True, timeout=ESPERA)
        except subprocess.TimeoutExpired as e:
            raise ErrorOCR("El OCR ha tardado demasiado con esta imagen.") from e
        except OSError as e:
            raise ErrorOCR(f"No se puede ejecutar Tesseract: {e}") from e
    if r.returncode != 0:
        raise ErrorOCR(f"Tesseract no ha podido leer la imagen: {r.stderr.decode('utf-8', 'replace')[:200]}")
    return r.stdout.decode("utf-8", errors="replace")


def texto_de_pdf_escaneado(datos: bytes, imagenes_jpeg: list[bytes]) -> str:
    """Las páginas de un PDF escaneado: con pdftoppm (Poppler) si está, que pinta la página entera; si no, las fotos
    JPEG que lleva dentro (lo normal en un escáner)."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm:
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "documento.pdf"
            ruta.write_bytes(datos)
            try:
                subprocess.run([pdftoppm, "-r", "200", "-png", "-l", str(MAX_PAGINAS_OCR), str(ruta),
                                str(Path(carpeta) / "pagina")], capture_output=True, timeout=ESPERA, check=True)
            except (OSError, subprocess.SubprocessError):
                pass
            else:
                paginas = sorted(Path(carpeta).glob("pagina*.png"))
                if paginas:
                    return "\n\n".join(texto_de_imagen(p.read_bytes()) for p in paginas)
    return "\n\n".join(texto_de_imagen(j, ".jpg") for j in imagenes_jpeg[:MAX_PAGINAS_OCR])


def texto_casi_invisible(datos: bytes, visible: str) -> list[str]:
    """Líneas escritas casi del color del fondo (gris clarito sobre blanco): tú no las ves, pero una IA que mira la
    imagen sí. Se oscurece todo lo que no es fondo, se vuelve a leer y se comparan las dos lecturas.
    Necesita Pillow (viene con la web); sin él, no se mira."""
    try:
        from PIL import Image
    except ImportError:
        return []
    try:
        imagen = Image.open(io.BytesIO(datos)).convert("L")
    except Exception:  # Pillow lanza muchos tipos de error con imágenes rotas
        return []
    if imagen.width * imagen.height > 40_000_000:
        return []
    histograma, acumulado, mediana = imagen.histogram(), 0, 0
    for brillo, cuantos in enumerate(histograma):
        acumulado += cuantos
        if acumulado >= imagen.width * imagen.height / 2:
            mediana = brillo
            break
    if mediana < 200:  # fondo oscuro o foto: este truco no se puede mirar así
        return []
    umbral = mediana - 6
    realzada = imagen.point(lambda v: 0 if v < umbral else 255)
    salida = io.BytesIO()
    realzada.save(salida, "PNG")
    palabras_vistas = set(re.findall(r"\w+", visible.lower()))
    escondidas = []
    for linea in texto_de_imagen(salida.getvalue()).splitlines():
        palabras = re.findall(r"\w+", linea.lower())
        nuevas = [w for w in palabras if w not in palabras_vistas]
        if len(palabras) >= 3 and len(nuevas) > len(palabras) / 2:
            escondidas.append(linea.strip())
    return escondidas
