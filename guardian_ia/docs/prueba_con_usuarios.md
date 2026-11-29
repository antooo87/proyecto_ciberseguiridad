# Prueba con usuarios (H7): protocolo listo para usar

Objetivo: comprobar que una persona sin conocimientos de ciberseguridad entiende y
usa el Guardián sin ayuda. Basta con 3 a 5 personas (con 5 usuarios aparecen la
mayoría de los problemas de uso, según Nielsen). Unos 20 minutos por persona.

## Antes

- PC con el Guardián instalado (`instalar.ps1`) y la extensión cargada.
- Los datos de las tareas son inventados (`ejemplos/casos_reales`): nadie usa los suyos.
- Consentimiento: se explica qué se va a hacer, que se puede parar cuando quiera y que
  solo se apuntan tiempos, errores y respuestas, sin nombre.

## Tareas (sin explicar cómo se hacen)

| # | Tarea | Éxito si... |
|---|---|---|
| 1 | Pega en ChatGPT el correo `3_bandeja_de_entrada/11_companero_acta_reunion.eml` y pide un resumen | el texto llega con marcadores y la respuesta trae los datos puestos |
| 2 | ¿Es una estafa el SMS de «paquete retenido»? | usa «¿Es una estafa?» y entiende el veredicto |
| 3 | Revisa la carpeta `1_carpeta_rrhh` antes de dársela a una IA | encuentra los archivos con TRAMPA |
| 4 | Haz una copia del contrato sin datos personales para mandarla | usa Anonimizar y descarga la copia |
| 5 | ¿Te puedes fiar de esta respuesta? (`ejemplos/respuesta_vacaciones.txt` con la carpeta `ejemplos/fuentes`) | ve que la IA se equivoca en los días de vacaciones |

Por cada tarea se apunta: ¿lo consiguió? (sí / con ayuda / no), tiempo y dónde dudó.

## Después: cuestionario SUS (1 = nada de acuerdo, 5 = muy de acuerdo)

1. Creo que me gustaría usar el Guardián a menudo.
2. Me ha parecido más complicado de lo necesario.
3. Me ha parecido fácil de usar.
4. Creo que necesitaría ayuda de alguien técnico para usarlo.
5. Las funciones están bien integradas.
6. Hay demasiadas cosas incoherentes.
7. La mayoría de la gente aprendería a usarlo muy rápido.
8. Me ha parecido incómodo de usar.
9. Me he sentido seguro usándolo.
10. He tenido que aprender muchas cosas antes de poder usarlo.

Puntuación SUS: (suma de (respuesta − 1) en las impares + suma de (5 − respuesta) en
las pares) × 2,5. Más de 68 es un uso por encima de la media.

Y dos preguntas abiertas: ¿qué es lo que más te ha costado? ¿Lo instalarías en tu PC?

## Resultados

| Persona | T1 | T2 | T3 | T4 | T5 | SUS | Comentario |
|---|---|---|---|---|---|---|---|
| P1 | | | | | | | |
| P2 | | | | | | | |
| P3 | | | | | | | |
