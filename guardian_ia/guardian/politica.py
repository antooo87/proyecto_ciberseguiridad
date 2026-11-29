"""Política para empresas: un archivo, politica.json, con las normas de la empresa.

Una empresa no quiere que cada empleado decida qué se tapa ni con qué chatbot habla.
El responsable de seguridad escribe la política una vez y el Guardián la aplica en
el chat, la web, la extensión y el proxy:

  - qué datos NO hace falta tapar (por ejemplo, el correo de la empresa),
  - con qué chatbots se puede hablar y qué pasa con los demás (avisar o bloquear),
  - si un texto pegado con trampa se bloquea entero en vez de solo limpiarlo.

Y le da un informe con números, nunca con datos personales: cuántos datos de cada
tipo se taparon, cuántas trampas hubo y en qué chatbots se intentó pegar algo
que la política no permite. Ni nombres de empleados ni textos.

Dónde se busca: la variable GUARDIAN_POLITICA o politica.json en la carpeta del Guardián.
"""

import glob
import json
import os
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

from . import config
from .tipos import NOMBRES, contar, nombre

ARCHIVO = "politica.json"
MODOS = ("avisar", "bloquear")
EJEMPLO = {
    "empresa": "Mi empresa (ejemplo)",
    "no_tapar": [],
    "chatbots_permitidos": ["chatgpt.com", "claude.ai", "gemini.google.com", "copilot.microsoft.com"],
    "si_chatbot_no_permitido": "bloquear",
    "bloquear_textos_con_trampa": True,
    "_ayuda": {
        "no_tapar": "tipos de dato que NO se tapan, por ejemplo [\"EMAIL\"]. Tipos: " + ", ".join(NOMBRES),
        "chatbots_permitidos": "webs de chat con IA que se pueden usar; vacío = todas",
        "si_chatbot_no_permitido": "avisar o bloquear",
        "bloquear_textos_con_trampa": "true = un texto pegado con riesgo ALTO no se pega; false = se pega limpio",
    },
}


class ErrorPolitica(ValueError):
    pass


@dataclass
class Politica:
    empresa: str = ""
    no_tapar: list[str] = field(default_factory=list)
    chatbots_permitidos: list[str] = field(default_factory=list)  # vacío = todos
    si_chatbot_no_permitido: str = "bloquear"
    bloquear_textos_con_trampa: bool = False
    ruta: str = ""

    @classmethod
    def desde_dict(cls, datos: dict, ruta: str = "") -> "Politica":
        if not isinstance(datos, dict):
            raise ErrorPolitica("la política tiene que ser un objeto JSON { ... }")
        no_tapar = [str(t).upper() for t in datos.get("no_tapar") or []]
        desconocidos = [t for t in no_tapar if t not in NOMBRES]
        if desconocidos:
            raise ErrorPolitica(f"tipos de dato que no existen en «no_tapar»: {', '.join(desconocidos)}. "
                                f"Los tipos son: {', '.join(NOMBRES)}")
        modo = str(datos.get("si_chatbot_no_permitido", "bloquear")).lower()
        if modo not in MODOS:
            raise ErrorPolitica("«si_chatbot_no_permitido» tiene que ser «avisar» o «bloquear»")
        chatbots = [str(c).lower().removeprefix("https://").removeprefix("http://").strip("/")
                    for c in datos.get("chatbots_permitidos") or []]
        return cls(str(datos.get("empresa", "")), no_tapar, chatbots, modo,
                   bool(datos.get("bloquear_textos_con_trampa", False)), ruta)

    def permite(self, sitio: Optional[str]) -> bool:
        """¿Se puede usar este chatbot? www.perplexity.ai cuenta como perplexity.ai."""
        if not self.chatbots_permitidos or not sitio:
            return True
        sitio = sitio.lower()
        return any(sitio == c or sitio.endswith("." + c) for c in self.chatbots_permitidos)

    def motivo_bloqueo(self, sitio: str) -> str:
        quien = f"La política de {self.empresa}" if self.empresa else "La política de tu empresa"
        accion = "no deja usar" if self.si_chatbot_no_permitido == "bloquear" else "no recomienda"
        return (f"{quien} {accion} {sitio} para el trabajo. Chatbots permitidos: "
                f"{', '.join(self.chatbots_permitidos)}.")

    def describir(self) -> list[str]:
        """La política explicada en cristiano, para la terminal y la web."""
        lineas = [f"Política de {self.empresa or 'la empresa'} ({self.ruta or 'sin archivo'})"]
        lineas.append("Se tapa todo menos: " + ", ".join(nombre(t, 2) for t in self.no_tapar) if self.no_tapar
                      else "Se tapan todos los tipos de dato.")
        if self.chatbots_permitidos:
            lineas.append(f"Chatbots permitidos: {', '.join(self.chatbots_permitidos)}. Con los demás: "
                          f"{'se bloquea el pegado y el envío' if self.si_chatbot_no_permitido == 'bloquear' else 'solo se avisa'}.")
        else:
            lineas.append("Se puede usar cualquier chatbot.")
        lineas.append("Un texto pegado con trampa (riesgo ALTO) " +
                      ("no se pega." if self.bloquear_textos_con_trampa else "se pega ya limpio, con un aviso."))
        return lineas


def ruta_politica() -> str:
    return os.environ.get("GUARDIAN_POLITICA") or ARCHIVO


def cargar(ruta: Optional[str] = None) -> Optional[Politica]:
    """La política activa, o None si no hay. Si el archivo está mal escrito, se avisa (no se ignora en silencio)."""
    ruta = ruta or ruta_politica()
    if not os.path.isfile(ruta):
        return None
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise ErrorPolitica(f"no puedo leer la política {ruta}: {e}") from e
    return Politica.desde_dict(datos, ruta)


def crear_ejemplo(ruta: Optional[str] = None) -> str:
    ruta = ruta or ruta_politica()
    if os.path.exists(ruta):
        raise ErrorPolitica(f"ya existe {ruta}: no la sobrescribo")
    Path(ruta).write_text(json.dumps(EJEMPLO, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta


def tipos_sin_tapar() -> tuple[str, ...]:
    """Para el escudo: lo que la política dice que no hace falta tapar. Sin política (o mal escrita), nada."""
    try:
        politica = cargar()
    except ErrorPolitica:
        return ()
    return tuple(politica.no_tapar) if politica else ()


def informe_responsable(politica: Optional[Politica], carpeta: Optional[str] = None, dias: int = 30,
                        hoy: Optional[date] = None) -> str:
    """Informe para el responsable de seguridad: solo números por tipo, nunca datos, textos ni nombres."""
    from .actividad import leer_registro
    hoy = hoy or date.today()
    actividad = leer_registro(carpeta, dias, hoy)
    bloqueos, avisos_sitio = Counter(), Counter()
    desde = hoy - timedelta(days=dias - 1)
    for ruta in sorted(glob.glob(os.path.join(carpeta or config.CARPETA_REGISTRO, "guardian_*.jsonl"))):
        try:
            lineas = Path(ruta).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for linea in lineas:
            try:
                suceso = json.loads(linea)
                dia = datetime.fromisoformat(suceso["fecha"]).date()
            except (ValueError, KeyError, TypeError):
                continue
            if suceso.get("evento") == "politica_chatbot" and desde <= dia <= hoy:
                (bloqueos if suceso.get("bloqueado") else avisos_sitio)[str(suceso.get("sitio", "?"))] += 1
    lineas = [f"# Informe para el responsable de seguridad ({desde.isoformat()} a {hoy.isoformat()})", "",
              "Solo números: este informe no lleva datos personales, textos ni nombres de empleados.", ""]
    if politica:
        lineas += [f"## Política aplicada ({politica.empresa or politica.ruta})", ""]
        lineas += [f"- {x}" for x in politica.describir()[1:]] + [""]
    lineas += ["## Lo que ha hecho el Guardián", "",
               f"- Usos registrados: {actividad.sucesos}",
               f"- Datos tapados antes de llegar a la IA: {actividad.datos_tapados}"
               + (f" ({contar(dict(actividad.datos.most_common()))})" if actividad.datos_tapados else ""),
               f"- Textos o documentos con trampa para la IA: {actividad.documentos_con_trampa}",
               f"- Respuestas de la IA con avisos: {actividad.respuestas['AVISO']}, peligrosas: "
               f"{actividad.respuestas['PELIGRO']}",
               f"- Acciones de agentes bloqueadas: {sum(actividad.acciones_bloqueadas.values())}",
               f"- Mensajes revisados por si eran estafa: {actividad.mensajes_revisados}", ""]
    lineas += ["## Chatbots no permitidos", ""]
    if bloqueos or avisos_sitio:
        lineas += ["| Chatbot | Veces bloqueado | Veces avisado |", "|---|---|---|"]
        for sitio in sorted(set(bloqueos) | set(avisos_sitio)):
            lineas.append(f"| {sitio} | {bloqueos[sitio]} | {avisos_sitio[sitio]} |")
    else:
        lineas.append("Nadie ha intentado usar un chatbot no permitido.")
    return "\n".join(lineas) + "\n"
