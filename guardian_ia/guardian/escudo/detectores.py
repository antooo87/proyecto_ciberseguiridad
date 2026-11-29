"""Detector de datos sensibles con expresiones regulares + validación.

Cada Regla dice:
  - qué tipo de dato busca (DNI, EMAIL...)
  - el molde (expresión regular) con la forma del dato
  - un validador opcional que comprueba que el dato cuadra de verdad
  - una prioridad, para decidir qué gana cuando dos reglas pillan el mismo trozo
"""

import re
from dataclasses import dataclass
from typing import Callable, Optional

from . import nombres
from . import validadores as v


@dataclass(frozen=True)
class Hallazgo:
    """Un dato sensible encontrado en el texto."""

    tipo: str
    inicio: int  # posición del primer carácter
    fin: int  # posición justo después del último carácter
    valor: str
    origen: str = "regex"  # "regex" o "ia"
    prioridad: int = 5

    @property
    def longitud(self) -> int:
        return self.fin - self.inicio


@dataclass
class Regla:
    tipo: str
    patron: re.Pattern
    validador: Optional[Callable[[str], bool]] = None
    prioridad: int = 5
    grupo: int = 0  # 0 = todo el trozo; 1 = solo lo que hay entre paréntesis
    recortar: bool = False  # si no valida, probar quitando bloques del final


# Separador permitido dentro de un número: espacio, guion o punto
SEP = r"[ .-]?"

PALABRAS_CLAVE = r"contraseña|contrasena|password|passwd|pwd|clave de acceso|clave|pin"

REGLAS = [
    # --- Secretos (máxima prioridad: si se filtran, el daño es inmediato) ---
    Regla("CLAVE_PRIVADA", re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----"),
        prioridad=10),
    Regla("JWT", re.compile(
        r"\beyJ[A-Za-z0-9_-]{5,}\.eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}"), prioridad=10),
    Regla("CLAVE_API", re.compile(
        r"\b(?:"
        r"(?:AKIA|ASIA)[0-9A-Z]{16}"  # Amazon AWS
        r"|gh[pousr]_[A-Za-z0-9]{36,}"  # GitHub
        r"|github_pat_[A-Za-z0-9_]{22,}"  # GitHub (nuevo formato)
        r"|sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}"  # OpenAI / Anthropic
        r"|AIza[0-9A-Za-z_-]{35}"  # Google
        r"|xox[abprs]-[A-Za-z0-9-]{10,}"  # Slack
        r"|(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{16,}"  # Stripe
        r")"), prioridad=9),
    # "contraseña: Verano2024" -> lo de después de los dos puntos
    Regla("CONTRASENA", re.compile(
        r"(?i)\b(?:" + PALABRAS_CLAVE + r")\s*[:=]\s*[\"']?([^\s\"',;]{3,})"),
        prioridad=8, grupo=1),
    # Contraseña dentro de una dirección: postgres://usuario:CONTRASEÑA@servidor, https://usuario:CONTRASEÑA@web...
    # (las cadenas de conexión a bases de datos se pegan mucho en los chats al pedir ayuda con un programa)
    Regla("CONTRASENA", re.compile(r"\b[a-z][a-z0-9+.-]{1,20}://[^\s:/@\[\]]+:([^\s@/\[\]]{3,})@[\w.-]+"),
          lambda valor: valor not in ("password", "contraseña", "****", "xxx"), prioridad=8, grupo=1),
    # "mi contraseña es perro123" -> solo si tiene algún número o símbolo,
    # para no tapar frases normales como "la clave es practicar"
    Regla("CONTRASENA", re.compile(
        r"(?i)\b(?:" + PALABRAS_CLAVE + r")\s+(?:es|is)\s+[\"']?([^\s\"',;]{2,}[^\s\"',;.?])"),
        lambda valor: not valor.isalpha(), prioridad=8, grupo=1),

    # --- Identidad ---
    Regla("DNI", re.compile(r"\b\d{8}[ -]?[A-Za-z]\b"), v.dni_valido, prioridad=7),
    Regla("NIE", re.compile(r"\b[XYZxyz][ -]?\d{7}[ -]?[A-Za-z]\b"), v.nie_valido, prioridad=7),
    # CIF de empresas: B12345674, B-12345674 o B-12.345.674 (en mayúsculas, para no confundirlo con códigos)
    Regla("CIF", re.compile(r"\b[ABCDEFGHJNPQRSUVW]-?\d{2}\.?\d{3}\.?\d{2}-?[0-9A-J]\b"), v.cif_valido,
          prioridad=7),
    # Estos tres no tienen una forma única, así que solo se tapan si el texto dice qué son
    Regla("NSS", re.compile(
        r"(?i)(?:seguridad social|\bnu?ss\b|\bnaf\b|afiliaci[oó]n|\bs\.\s?s\.)[^\d\n]{0,30}?"
        r"\b(\d{2}[ /-]?\d{8}[ /-]?\d{2})(?!\d)"), v.nss_valido, prioridad=7, grupo=1),
    Regla("PASAPORTE", re.compile(
        r"(?i)\b(?:pasaporte|passport)\b[^\d\n]{0,25}?\b([A-Z]{2,3}[ -]?\d{6})\b"), prioridad=7, grupo=1),
    Regla("FECHA_NACIMIENTO", re.compile(
        r"(?i)\b(?:(?:fecha|f\.) ?(?:de )?nac(?:imiento)?\b\.?|nac[ií]d[oa] el|nac[ií] el|"
        r"date of birth|birth ?date|d\.?o\.?b\.?)[^\d\n]{0,15}?"
        r"(\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)?\d{2}|\d{1,2} de (?:enero|febrero|marzo|abril|mayo|junio|julio|"
        r"agosto|se?ptiembre|octubre|noviembre|diciembre)(?: de)? \d{4})\b"), v.fecha_valida, prioridad=6, grupo=1),

    # --- Dinero ---
    Regla("IBAN", re.compile(
        # También en minúsculas ("es91 2100 ..."): el validador lo pasa a mayúsculas antes de comprobarlo
        r"\b[A-Za-z]{2}\d{2}(?:[ -]?[A-Za-z0-9]{4}){3,7}(?:[ -]?[A-Za-z0-9]{1,3})?\b"),
        v.iban_valido, prioridad=7, recortar=True),
    Regla("TARJETA", re.compile(
        r"(?<!\d)(?:(?:\d{4}[ -]?){3}\d{1,7}|\d{4}[ -]?\d{6}[ -]?\d{5})(?!\d)"),
        v.luhn_valido, prioridad=6),

    # --- Contacto ---
    # Prioridad 8, por encima del DNI: en "12345678z@gmail.com" gana el correo entero (que ya tapa el DNI de dentro)
    # en vez de tapar solo el DNI y dejar "[DNI_1]@gmail.com", que rompe el correo.
    Regla("EMAIL", re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), prioridad=8),
    Regla("TELEFONO", re.compile(
        r"(?<![\w+.-])(?:(?:\+|00)34" + SEP + r")?[6789](?:" + SEP + r"\d){8}(?![.-]?\d)"),
        prioridad=5),

    # --- Otros datos personales o técnicos ---
    Regla("IP", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), v.ip_valida, prioridad=6),
    # Matrículas españolas desde 2000: 4 números y 3 consonantes (sin vocales, Ñ ni Q)
    Regla("MATRICULA", re.compile(r"\b\d{4}[ -]?[BCDFGHJKLMNPRSTVWXYZ]{3}\b"), prioridad=4),

    # --- Nombres y direcciones sin IA (listas públicas de nombres y tipos de vía; ver nombres.py) ---
    Regla("PERSONA", nombres.NOMBRE_COMPLETO, nombres._apellidos_validos, prioridad=3, grupo=1),
    Regla("PERSONA", nombres.TRATAMIENTO, prioridad=3, grupo=1),
    Regla("PERSONA", nombres.ME_LLAMO, lambda v: v.split()[0] not in nombres.NO_APELLIDOS, prioridad=3, grupo=1),
    Regla("DIRECCION", nombres.DIRECCION, prioridad=3, grupo=1),
]


def _validar_recortando(regla: Regla, texto_trozo: str) -> Optional[str]:
    """Si el trozo no valida, prueba a quitar bloques del final.

    Ejemplo: 'ES91 2100 0418 4502 0005 1332 PARA' no es un IBAN válido,
    pero quitando 'PARA' sí lo es.
    """
    if regla.validador is None or regla.validador(texto_trozo):
        return texto_trozo
    if not regla.recortar:
        return None
    partes = re.split(r"([ -])", texto_trozo)
    while len(partes) > 2:
        partes = partes[:-2]  # quita el último bloque y su separador
        candidato = "".join(partes)
        if regla.validador(candidato):
            return candidato
    return None


# --- Tablas (CSV, Excel, tablas de Word) ---
# El NSS, la fecha de nacimiento, el pasaporte o la contraseña no tienen una forma propia, así que las reglas de arriba
# necesitan la palabra al lado ("Seguridad Social: 50/..."). En una tabla esa palabra está en la CABECERA de la
# columna y el dato, filas más abajo: se busca la cabecera y se revisa la columna entera, con el mismo validador.
COLUMNAS = [  # (tipo, cabecera, molde del valor, validador, prioridad)
    ("NSS", re.compile(r"(?i)seguridad social|\bnu?ss\b|\bnaf\b|afiliaci[oó]n|\bs\.\s?s\."),
     re.compile(r"\d{2}[ /-]?\d{8}[ /-]?\d{2}"), v.nss_valido, 7),
    ("FECHA_NACIMIENTO", re.compile(r"(?i)nacimiento|\bf(?:echa)?\.?\s?(?:de\s+)?nac\b|birth|\bdob\b"),
     re.compile(r"\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)?\d{2}"), v.fecha_valida, 6),
    ("PASAPORTE", re.compile(r"(?i)pasaporte|passport"), re.compile(r"[A-Z]{2,3}[ -]?\d{6}"), None, 7),
    ("CONTRASENA", re.compile(r"(?i)contrase[ñn]a|password|passwd|\bpwd\b|clave de acceso|\bpin\b"),
     re.compile(r"[^\s\[\]]{3,64}"), None, 8),
]
SEPARADORES = ("\t", ";", "|", ",")
MAX_CABECERA = 40  # una celda de cabecera es corta ("Nº afiliación S.S."), no una frase


def detectar_en_columnas(texto: str) -> list[Hallazgo]:
    """Datos de las columnas cuya cabecera dice qué son. Una tabla acaba en la primera fila con otro número de celdas."""
    hallazgos = []
    lineas, posicion = [], 0
    for linea in texto.splitlines(keepends=True):
        lineas.append((posicion, linea.rstrip("\r\n")))
        posicion += len(linea)
    i = 0
    while i < len(lineas):
        _, cabecera = lineas[i]
        i += 1
        for sep in SEPARADORES:
            celdas = cabecera.split(sep)
            if len(celdas) < 2 or any(len(c.strip()) > MAX_CABECERA for c in celdas):
                continue
            columnas = {n: regla for n, c in enumerate(celdas) for regla in COLUMNAS
                        if c.strip() and not any(x.isdigit() for x in c) and regla[1].search(c)}
            if not columnas:
                continue
            while i < len(lineas) and len(lineas[i][1].split(sep)) == len(celdas):
                inicio_linea, linea = lineas[i]
                desplazamiento = 0
                for n, celda in enumerate(linea.split(sep)):
                    if n in columnas:
                        tipo, _, molde, validador, prioridad = columnas[n]
                        valor = celda.strip()
                        if valor and molde.fullmatch(valor) and (validador is None or validador(valor)):
                            inicio = inicio_linea + desplazamiento + celda.index(valor)
                            hallazgos.append(Hallazgo(tipo, inicio, inicio + len(valor), valor, "regex", prioridad))
                    desplazamiento += len(celda) + len(sep)
                i += 1
            break
    return hallazgos


class DetectorRegex:
    """Busca datos sensibles usando las reglas de arriba."""

    def __init__(self, reglas=None, tipos_ignorados=()):
        self.reglas = [r for r in (reglas or REGLAS) if r.tipo not in tipos_ignorados]
        self.tipos_ignorados = set(tipos_ignorados)
        self.columnas = reglas is None  # con reglas a medida (pruebas), solo esas

    def detectar(self, texto: str) -> list[Hallazgo]:
        candidatos = []
        if self.columnas:
            candidatos += [h for h in detectar_en_columnas(texto) if h.tipo not in self.tipos_ignorados]
        for regla in self.reglas:
            for m in regla.patron.finditer(texto):
                inicio, fin = m.span(regla.grupo)
                valor = _validar_recortando(regla, texto[inicio:fin])
                if valor is None:
                    continue
                candidatos.append(Hallazgo(
                    regla.tipo, inicio, inicio + len(valor), valor, "regex", regla.prioridad))
        return resolver_solapes(candidatos)


def resolver_solapes(hallazgos: list[Hallazgo]) -> list[Hallazgo]:
    """Si dos hallazgos se pisan, se queda el de más prioridad (y, si empatan, el más largo)."""
    ordenados = sorted(hallazgos, key=lambda h: (-h.prioridad, -h.longitud, h.inicio))
    elegidos: list[Hallazgo] = []
    for h in ordenados:
        if all(h.fin <= e.inicio or h.inicio >= e.fin for e in elegidos):
            elegidos.append(h)
    return sorted(elegidos, key=lambda h: h.inicio)
