"""Verificador con fuentes locales: ¿lo que dice la IA está en TUS documentos?

Le das al Guardián una carpeta con las fuentes de verdad (el convenio, el manual de
la empresa, tus apuntes) y, para cada frase de la respuesta de la IA, busca el trozo
de tus documentos que más se le parece:

  - si lo encuentra, te dice de qué archivo sale (la «cita»), para que lo compruebes;
  - si la frase da un número distinto del que pone el documento («25 días» cuando el
    convenio dice «23 días»), avisa de que lo CONTRADICE;
  - si ningún documento habla de eso, lo marca como «sin fuente»: puede ser cierto,
    pero no está en tus documentos;
  - con --ia, además, la IA local lee los trozos encontrados y decide frase a frase.

La búsqueda es como la de un buscador clásico (BM25): sin IA, sin Internet y en
milisegundos. Todo se queda en tu PC.
"""

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .respaldo import afirmaciones
from .salida import HallazgoVerificacion

VACIAS = set("""a al algo algun alguna algunas alguno algunos ante antes aqui asi aun bajo bien cada como con contra
cual cuales cuando de del desde donde dos el ella ellas ellos en entre era es esa esas ese eso esos esta estan estas este
esto estos fue ha hace hacia han hasta hay la las le les lo los mas me mi mis mucho muy nada ni no nos o otra otras otro
otros para pero poco por porque puede pueden que quien se segun ser si sin sobre son su sus tambien tanto te tiene tienen
todo todos tu tus un una unas uno unos usted y ya the of and to in is are for on with that this be by as at or it""".split())
MAX_ARCHIVOS = 300
LARGO_TROZO = 400
UMBRAL = 0.35  # parecido mínimo (0 a 1) para decir que una frase sale de un trozo
NUMERO_Y_PALABRA = re.compile(r"(\d+(?:[.,]\d+)?)\s*(%|€|euros?|[a-záéíóúñ]{3,})", re.IGNORECASE)


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def _palabras(texto: str) -> list[str]:
    return [p for p in re.findall(r"[a-z0-9ñ]+", _sin_tildes(texto)) if p not in VACIAS and len(p) > 1]


@dataclass
class Trozo:
    archivo: str
    texto: str
    palabras: Counter = field(default_factory=Counter)


@dataclass
class Cita:
    frase: str
    archivo: Optional[str]
    trozo: str
    parecido: float


class Fuentes:
    """Los trozos de tus documentos, listos para buscar en ellos."""

    def __init__(self, trozos: list[Trozo], avisos: Optional[list[str]] = None):
        self.trozos = trozos
        self.avisos = avisos or []
        documentos = Counter()
        for t in trozos:
            documentos.update(set(t.palabras))
        n = max(1, len(trozos))
        self.idf = {p: math.log(1 + (n - d + 0.5) / (d + 0.5)) for p, d in documentos.items()}
        self.largo_medio = sum(sum(t.palabras.values()) for t in trozos) / n if trozos else 1

    @classmethod
    def de_carpeta(cls, carpeta: str, excluir: tuple = ()) -> "Fuentes":
        """excluir: archivos que no cuentan como fuente (por ejemplo, la propia respuesta de la IA)."""
        from ..aduana import ErrorLectura, leer
        from ..escaner import CARPETAS_IGNORADAS, EXTENSIONES
        raiz = Path(carpeta)
        if not raiz.is_dir():
            raise NotADirectoryError(f"{carpeta} no es una carpeta")
        trozos, avisos = [], []
        fuera = {Path(e).resolve() for e in excluir if e}
        archivos = sorted(r for r in raiz.rglob("*") if r.is_file() and r.suffix.lower() in EXTENSIONES
                          and not set(r.relative_to(raiz).parts) & CARPETAS_IGNORADAS and r.resolve() not in fuera)
        for ruta in archivos[:MAX_ARCHIVOS]:
            try:
                texto = leer(ruta).visible  # solo lo que se ve: el texto escondido no es una fuente fiable
            except (ErrorLectura, OSError) as e:
                avisos.append(f"{ruta.relative_to(raiz)}: {e}")
                continue
            trozos += cls._partir(str(ruta.relative_to(raiz)), texto)
        return cls(trozos, avisos)

    @classmethod
    def de_textos(cls, textos: dict[str, str]) -> "Fuentes":
        return cls([t for archivo, texto in textos.items() for t in cls._partir(archivo, texto)])

    @staticmethod
    def _partir(archivo: str, texto: str) -> list[Trozo]:
        """Por párrafos, juntando los cortos hasta unos 400 caracteres."""
        trozos, actual = [], ""
        for parrafo in re.split(r"\n\s*\n|\n(?=[-*•\d])", texto):
            parrafo = " ".join(parrafo.split())
            if not parrafo:
                continue
            if actual and len(actual) + len(parrafo) > LARGO_TROZO:
                trozos.append(actual)
                actual = ""
            actual = f"{actual} {parrafo}".strip()
        if actual:
            trozos.append(actual)
        return [Trozo(archivo, t, Counter(_palabras(t))) for t in trozos]

    def buscar(self, frase: str) -> tuple[Optional[Trozo], float]:
        """El trozo que más se parece a la frase (BM25) y cuánto de la frase cubre (0 a 1)."""
        pregunta = set(_palabras(frase))
        if not pregunta or not self.trozos:
            return None, 0.0
        mejor, puntos_mejor = None, 0.0
        for t in self.trozos:
            largo = sum(t.palabras.values())
            puntos = sum(self.idf.get(p, 0) * t.palabras[p] * 2.2 / (t.palabras[p] + 1.2 * (0.25 + 0.75 * largo / self.largo_medio))
                         for p in pregunta if p in t.palabras)
            if puntos > puntos_mejor:
                mejor, puntos_mejor = t, puntos
        if mejor is None:
            return None, 0.0
        cubierto = sum(self.idf.get(p, 0) for p in pregunta if p in mejor.palabras)
        total = sum(self.idf.get(p, max(self.idf.values(), default=1)) for p in pregunta)
        return mejor, round(cubierto / total, 2) if total else 0.0


def _numero(valor: str) -> float:
    return float(valor.replace(".", "").replace(",", ".") if "," in valor else valor)


def frase_mas_parecida(frase: str, trozo: str) -> str:
    """La frase del trozo que más palabras comparte con la de la IA: es la «cita» que se enseña."""
    palabras = set(_palabras(frase))
    candidatas = [f.strip() for f in re.split(r"(?<=[.!?;])\s+", trozo) if f.strip()]
    return max(candidatas, key=lambda f: len(palabras & set(_palabras(f))), default=trozo)


def numeros_distintos(frase: str, trozo: str) -> list[tuple[str, str]]:
    """(lo que dice la IA, lo que dice el documento) cuando hablan de lo mismo con otro número: «25 días» / «23 días».
    Si el documento da varios números con la misma palabra («23 días de vacaciones», «2 días de teletrabajo»), se
    compara con el que tiene alrededor las mismas palabras que la frase."""
    palabras_frase = set(_palabras(frase))
    del_documento: dict[str, list[tuple[float, int]]] = {}
    for m in NUMERO_Y_PALABRA.finditer(trozo):
        alrededor = set(_palabras(trozo[max(0, m.start() - 80):m.end() + 80]))
        del_documento.setdefault(_sin_tildes(m.group(2)).rstrip("s"), []).append(
            (_numero(m.group(1)), len(alrededor & palabras_frase)))
    distintos = []
    for valor, palabra in NUMERO_Y_PALABRA.findall(frase):
        clave = _sin_tildes(palabra).rstrip("s")
        if clave not in del_documento or _numero(valor) in {n for n, _ in del_documento[clave]}:
            continue
        otro = max(del_documento[clave], key=lambda par: par[1])[0]
        distintos.append((f"{valor} {palabra}", f"{otro:g} {palabra}"))
    return distintos


def revisar_con_fuentes(respuesta: str, fuentes: Fuentes, juez=None) -> tuple[list[HallazgoVerificacion], list[Cita]]:
    """Cada frase de la respuesta frente a tus documentos. Devuelve los avisos y la cita de cada frase."""
    hallazgos, citas = [], []
    for frase in afirmaciones(respuesta):
        trozo, parecido = fuentes.buscar(frase)
        if trozo is None or parecido < UMBRAL:
            citas.append(Cita(frase, None, "", parecido))
            hallazgos.append(HallazgoVerificacion("sin_fuente", "INFO", "Ninguno de tus documentos dice esto: puede "
                                                  "ser cierto, pero no sale de tus fuentes.", frase))
            continue
        citas.append(Cita(frase, trozo.archivo, frase_mas_parecida(frase, trozo.texto), parecido))
        for dice_ia, dice_doc in numeros_distintos(frase, trozo.texto):
            hallazgos.append(HallazgoVerificacion(
                "contradice_fuente", "AVISO", f"La IA dice «{dice_ia}», pero {trozo.archivo} dice «{dice_doc}».",
                frase))
    if juez is not None:  # la IA local lee los trozos encontrados y juzga cada frase
        trozos = {t.texto: t.archivo for c in citas if c.archivo for t in fuentes.trozos if c.trozo in t.texto}
        encontrados = "\n\n".join(f"[{archivo}] {texto}" for texto, archivo in trozos.items())
        if encontrados:
            veredicto = juez.juzgar(respuesta, encontrados)
            ya = {h.fragmento for h in hallazgos if h.tipo == "contradice_fuente"}
            for frase in veredicto["contradichas"]:
                if frase not in ya:
                    hallazgos.append(HallazgoVerificacion("contradice_fuente", "AVISO", "Según la IA local, tus "
                                                          "documentos dicen lo contrario.", frase))
    return hallazgos, citas
