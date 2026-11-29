# Ficha para la Chrome Web Store

Todo lo que pide la tienda, ya escrito. Para publicar hace falta una cuenta de
desarrollador de Chrome (pago único de 5 dólares) y la revisión de Google, que
suele tardar de unos días a unas semanas.

## Pasos

1. `python extension/tienda/empaquetar.py` (crea el .zip sin los archivos de prueba).
2. Entra en el panel de desarrollador de la Chrome Web Store, «Nuevo elemento» y sube el .zip.
3. Copia los textos de abajo, sube el icono de 128 px (`extension/iconos/icono128.png`) y
   las capturas (1280×800): `memoria/capturas/entrega_final/fig09_ext_pegado.png` y
   `fig10_ext_mejorar.png`.
4. En «Prácticas de privacidad», pega la justificación de cada permiso y enlaza la
   política de privacidad (`extension/tienda/politica_privacidad.md`, publicada en GitHub).
5. Visibilidad: empieza en «No listada» para la prueba con usuarios y pásala a «Pública»
   cuando la prueba haya ido bien.

## Textos

**Nombre:** Guardián IA

**Resumen (132 caracteres como mucho):** Tapa tu DNI, IBAN, teléfono y otros datos antes de que lleguen a ChatGPT, Claude o Gemini. Todo en tu PC.

**Categoría:** Privacidad y seguridad. **Idioma:** español.

**Descripción:**

Cuando pegas un correo, un contrato o una nómina en un chatbot, le estás dando
datos que no hacen falta para que te ayude: DNI, cuentas bancarias, teléfonos,
nombres, direcciones o contraseñas. El Guardián IA los tapa antes de que salgan
de tu ordenador y los vuelve a poner en la respuesta, así la IA te ayuda igual
sin quedarse con ellos.

Qué hace:
- Al pegar o al enviar, cambia tus datos por marcadores como [DNI_1] en ChatGPT,
  Claude, Gemini, Copilot, DeepSeek, Mistral, Perplexity, Qwen y Grok.
- Avisa si lo que pegas trae órdenes escondidas para la IA (prompt injection).
- Revisa las respuestas: comandos peligrosos, enlaces falsos o que imitan a tu banco.
- «¿Es una estafa?»: selecciona un mensaje en cualquier web y te dice las pistas.
- «Mejorar mi pregunta»: dos versiones mejores de lo que vas a preguntar.

Privacidad: la extensión no manda nada a Internet. Solo habla con el programa
Guardián IA instalado en tu propio PC (127.0.0.1). Es software libre (MIT).

Necesita el programa Guardián IA en el PC (instalador para Windows en GitHub).

## Justificación de los permisos

| Permiso | Para qué |
|---|---|
| `storage` | guardar tus opciones (puerto y clave del servicio local) |
| `sidePanel` | el panel lateral con el resumen de lo que ha hecho el Guardián |
| `contextMenus` | las opciones del botón derecho («¿Es una estafa?», «Restaurar mis datos») |
| `activeTab` | leer el texto que seleccionas cuando usas el botón derecho |
| `http://127.0.0.1/*` | hablar con el programa Guardián IA de tu propio PC; nunca con un servidor de fuera |
| Webs de chat con IA | revisar lo que pegas o escribes en esos chats para tapar tus datos antes de enviarlos |

**Uso remoto de código:** no. Todo el código va dentro de la extensión.

**Datos que recoge:** ninguno. No hay servidor del Guardián: lo que escribes solo
pasa por tu PC.
