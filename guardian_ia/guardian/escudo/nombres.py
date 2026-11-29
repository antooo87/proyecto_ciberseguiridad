"""Nombres de personas y direcciones postales SIN IA, con listas públicas.

Hasta ahora, los nombres y las direcciones solo se tapaban con la IA local (--ia),
porque no tienen un formato fijo como un DNI. Pero la mayoría siguen pistas claras:

  - Nombres: un nombre de pila de la lista de los más frecuentes en España (INE,
    estadística pública «Nombres y apellidos») seguido de uno o dos apellidos con
    mayúscula: «Ana García López», «José Luis Martín», «María del Carmen Ruiz».
    También «Sr./Sra./D./Dña. Apellido» y «me llamo ...».
  - Direcciones: un tipo de vía (calle, C/, avenida, plaza, paseo...) con su nombre
    y un número de portal: «C/ Mayor 12, 3º B», «Avda. de la Constitución, 45».

Un nombre de pila suelto («Ana») no se tapa: sin apellido hay demasiadas palabras
que coinciden (Rosa, Pilar, Luz). La IA local sigue siendo mejor para los casos
raros (nombres extranjeros, direcciones sin número); esto cubre los normales sin
esperar a ningún modelo.
"""

import re

# Los nombres de pila más frecuentes en España (INE). Sin tildes también, porque mucha gente escribe sin ellas.
_NOMBRES = """Antonio José Manuel Francisco David Juan Javier Daniel Carlos Jesús Alejandro Miguel Rafael Pedro Pablo
Ángel Sergio Fernando Jorge Luis Alberto Álvaro Adrián Diego Raúl Enrique Ramón Vicente Iván Rubén Óscar Andrés Joaquín
Santiago Eduardo Víctor Roberto Jaime Mario Ignacio Alfonso Salvador Ricardo Marcos Jordi Emilio Julián Julio Guillermo
Gabriel Tomás Agustín Marc Mohamed Gonzalo Félix Hugo Lucas Martín Nicolás Samuel Héctor Aitor Iker Unai Xavier Josep
Alfredo Cristian Arturo Lorenzo Sebastián Mateo Leo Thiago Gregorio Esteban Bernardo Felipe Ismael Marcelo Emilia
María Carmen Ana Isabel Laura Cristina Marta Lucía Francisca Antonia Dolores Sara Paula Elena Raquel Manuela Pilar
Concepción Mercedes Julia Beatriz Nuria Silvia Irene Alba Patricia Andrea Rosario Montserrat Encarnación Teresa Mónica
Sonia Sandra Alicia Inmaculada Marina Rocío Yolanda Sofía Ángela Margarita Claudia Susana Natalia Eva Noelia Esther
Verónica Carolina Josefa Amparo Inés Lorena Nerea Begoña Miriam Ainhoa Aurora Celia Victoria Lidia Gloria Daniela
Adriana Valeria Carla Noa Martina Olga Rebeca Gemma Judith Vanessa Alejandra Clara Diana Rosa Eugenia Lourdes Vanesa
Belén Esperanza Asunción Remedios Milagros Trinidad Leire Iratxe Maite Itziar Montse Núria Mireia Ainara Elisa Estela""".split()
NOMBRES_DE_PILA = set(_NOMBRES) | {n.translate(str.maketrans("ÁÉÍÓÚáéíóú", "AEIOUaeiou")) for n in _NOMBRES}
# Los apellidos más frecuentes en España (INE). Además, cuenta como apellido cualquiera acabado en -ez (Pérez, Gómez...)
_APELLIDOS = """García Rodríguez González Fernández López Martínez Sánchez Pérez Gómez Martín Jiménez Hernández Ruiz
Díaz Moreno Muñoz Álvarez Romero Gutiérrez Alonso Navarro Torres Domínguez Ramos Vázquez Ramírez Gil Serrano Morales
Molina Blanco Suárez Castro Ortega Delgado Ortiz Marín Rubio Núñez Medina Sanz Castillo Iglesias Cortés Garrido Santos
Guerrero Lozano Cano Cruz Méndez Flores Prieto Herrera Peña León Márquez Cabrera Gallego Calvo Vidal Campos Reyes Vega
Fuentes Carrasco Diez Aguilar Caballero Nieto Santana Vargas Pascual Giménez Herrero Hidalgo Montero Lorenzo Santiago
Benítez Durán Ibáñez Arias Mora Ferrer Carmona Vicente Rojas Soto Crespo Román Pastor Velasco Parra Sáez Moya Bravo
Rivera Gallardo Soler Rivas Silva Esteban Pardo Mateo Sierra Bermúdez Marcos Rey Robles Vera Trujillo Galán Mendoza
Lara Espinosa Villar Andrés Aparicio Bueno Salazar Plaza Casado Toledo Franco Montes Cuesta Merino Bodegas Varela
Miranda Chávez Ávila Luna Benito Pizarro Valero Ruano Escobar Carmona Rosales Herranz Quintero Cabello Barroso""".split()
APELLIDOS = set(_APELLIDOS) | {a.translate(str.maketrans("ÁÉÍÓÚáéíóú", "AEIOUaeiou")) for a in _APELLIDOS}
# Palabras con mayúscula que no son apellidos aunque vayan detrás de un nombre («Rosa Pastel», «Ana Lunes»...)
NO_APELLIDOS = {"Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo", "Enero", "Febrero", "Marzo",
                "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre", "El",
                "La", "Los", "Las", "Un", "Una", "Y", "De", "Del", "En", "Con", "Por", "Para", "Que", "Si", "No",
                "Calle", "Avenida", "Plaza", "Paseo", "Hospital", "Colegio", "Instituto", "Universidad", "Banco",
                "Ayuntamiento", "Ministerio", "Hotel", "Iglesia", "Parroquia", "Fundación", "Asociación", "Club"}

_MAYUSCULA = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+(?:-[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+)?"
_PARTICULA = r"(?:de |del |de la |de los |de las |De |Del |De la |De Los )"  # sin «y»: «Laura Gómez y Javier...»
_PARTICULA_VIA = r"(?:de |del |de la |de los |de las |y |i )"
_PILA = "(?:" + "|".join(sorted((re.escape(n) for n in NOMBRES_DE_PILA), key=len, reverse=True)) + ")"
# Nombre (uno o dos de pila) + uno o dos apellidos
# Delante de «San», «Santa» o un artículo no es una persona: «San Juan de la Cruz», «la Rosa de los Vientos»
_NO_DELANTE = "".join(f"(?<!{p} )" for p in ("San", "Santa", "Santo", "la", "La", "el", "El", "Las", "las", "Los",
                                              "los", "Virgen", "Calle", "Plaza", "Avenida", "Hospital", "Colegio"))
NOMBRE_COMPLETO = re.compile(
    rf"(?<![\w\[]){_NO_DELANTE}({_PILA}(?: {_PARTICULA}?{_PILA})?(?: {_PARTICULA}?{_MAYUSCULA}){{1,2}})(?![\w\]])")
TRATAMIENTO = re.compile(
    rf"(?<![\w])(?:Sr\.|Sra\.|Srta\.|D\.|Dña\.|Don|Doña) ((?:{_PARTICULA}?{_MAYUSCULA})(?: {_PARTICULA}?{_MAYUSCULA}){{0,2}})")
ME_LLAMO = re.compile(rf"(?i:me llamo|mi nombre es) ({_MAYUSCULA}(?: {_PARTICULA}?{_MAYUSCULA}){{0,3}})")

_VIA = (r"(?:[Cc]alle|C/|c/|[Cc]\.|[Aa]venida|[Aa]vda\.?|[Aa]v\.|[Pp]laza|[Pp]za\.?|[Pp]aseo|Pº|P\.º|[Cc]amino|"
        r"[Cc]arretera|[Cc]tra\.?|[Rr]onda|[Tt]ravesía|[Gg]lorieta|[Uu]rbanización|[Uu]rb\.|[Cc]allejón|[Bb]ulevar|"
        r"[Rr]ambla|[Pp]asaje|[Cc]uesta|[Vv]ía)")
_ARTICULO = rf"(?:{_PARTICULA_VIA}|el |la |los |las )?"
_PALABRA_VIA = r"[A-ZÁÉÍÓÚÑ0-9][\wáéíóúñü.'ºª-]*"
_NOMBRE_VIA = rf"{_ARTICULO}{_PALABRA_VIA}(?: {_ARTICULO}{_PALABRA_VIA}){{0,4}}"
DIRECCION = re.compile(
    rf"(?<![\w])({_VIA} ?{_NOMBRE_VIA},? (?:n[º°o]\.? ?|número )?\d{{1,4}}[A-Za-z]?\b"
    r"(?:,? ?(?:\d{1,2} ?[º°ª]|[Bb]ajo|[Ee]ntlo\.?|[Áá]tico)(?: ?[A-Za-z]\b|\.?º? ?(?:[Ii]zq(?:uierda)?|[Dd]cha|[Dd]erecha)\.?)?)?"
    r"(?:,? ?\d{5}(?: [A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?: (?:de )?[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)?)?)?)")


def _apellidos_validos(valor: str) -> bool:
    """Tras el nombre de pila tiene que haber al menos un apellido de verdad (de la lista o acabado en -ez)."""
    palabras = [p for p in valor.split() if p[0].isupper() and p not in ("De", "Del")]
    resto = [p for p in palabras[1:] if p not in NOMBRES_DE_PILA or p in APELLIDOS]
    return (len(palabras) >= 2 and not any(p in NO_APELLIDOS for p in palabras[1:])
            and any(t in APELLIDOS or (t.endswith("ez") and len(t) > 4) for p in resto for t in p.split("-")))
