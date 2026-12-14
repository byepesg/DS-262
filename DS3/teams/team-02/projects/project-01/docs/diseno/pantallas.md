# Pantallas y distribución

La distribución se decidió en el lienzo de diseño «AEGIS · Consola SOC» (ronda 2). Lo que está **en progreso** se marca como tal.

## Vistas según lo que haces (decidido)

La pantalla tiene tres vistas que reparten el espacio de forma distinta. Así los incidentes no se comen todo y el chat tiene espacio cuando hace falta. El detalle está en el componente **Shell**.

- **Bandeja**: para el triage. Los incidentes ocupan casi todo, los avisos van en una columna y el chat queda como un cuadro de consulta.
- **Incidente**: se abre al hacer clic en una fila. Los avisos pasan a un riel, la lista se vuelve compacta, la ficha va al centro y el chat queda a la derecha con el incidente como contexto.
- **Conversación**: se abre al enviar una consulta. El chat se queda con el centro (lectura de 760 px como máximo) y la lista compacta sigue visible.

**Sin invadir:** la vista solo cambia por una acción clara (abrir un incidente o enviar una consulta). Nunca cambia por avisos que llegan, mientras escribes ni al pasar el mouse. No se pierde la selección ni el hilo, y la transición dura 200 ms o menos. Esc vuelve a Bandeja, y el cambio automático se puede apagar. Los bordes entre paneles se arrastran, y AEGIS recuerda los anchos de cada vista.

## Curru y el chat vacío (decidido)

**Curru** es la mascota: un búho en pixel art que muestra el estado de AEGIS (vigilando, pensando, alerta, descansando). La vista Conversación nunca abre vacía: Curru saluda y propone cuatro preguntas sacadas del turno (aviso urgente, parecido, técnica más vista, resumen), más frases para completar y «Retomar». Con la conversación ya empezada, Curru acompaña solo la última respuesta de AEGIS: piensa mientras escribe, se pone feliz al terminar y pasa a la siguiente. Ver los componentes **Curru**, **ChatEmpty** y **ChatMessage**.

## Consulta asistida (decidido)

En la vista Conversación, un interruptor «Escribir · Describir con preguntas» cambia el cuadro de texto por un **cuestionario guiado** en tres pasos: tipo de comportamiento, preguntas y resultado. Es solo para lo que el analista **vio y ninguna alerta cubrió**; el aviso de alcance del servidor siempre está visible. Las preguntas llegan del servidor. El resultado muestra las técnicas con su confianza en palabras, por qué salió cada una, los incidentes abiertos con la misma cuenta, IP o equipo, y hasta dos preguntas para afinar. Ver el componente **ConsultaAsistida**.

## Estructura de la vista Bandeja (decidida)

```
┌──────────────────────────── barra superior 56 px ────────────────────────────┐
│ marca AEGIS · turno · · · estado de servicios · botón de tema                │
├───────────────┬──────────────────────────────────────┬───────────────────────┤
│ Avisos de     │ Incidentes abiertos                  │ Ficha del incidente   │
│ AEGIS  360 px │  contadores por nivel + actividad    │ 440 px                │
│               │  por etapa                            │ (solo al abrir uno)   │
│ · urgentes    │  lista ordenada por riesgo            │                       │
│   fijados     │                                       │                       │
│ · resto       │                                       │                       │
│───────────────│                                       │                       │
│ ¿Viste algo   │                                       │                       │
│ más? Consultar│                                       │                       │
└───────────────┴──────────────────────────────────────┴───────────────────────┘
```

- **Centro: los incidentes son lo principal.** Encima van cuatro contadores por nivel (que también filtran) y la barra de actividad por etapa del ataque. Debajo, la lista ordenada por riesgo con `.ae-row`.
- **Izquierda: avisos de AEGIS** (`.ae-notice`) y, abajo, el cuadro de consulta (`.ae-composer`) con tres ejemplos en chips. El chat es secundario.
- **Derecha: ficha del incidente** (`.ae-sheet`), que aparece al elegir una fila. La lista sigue visible.
- **Sin grafo en la portada.** El grafo solo aparece bajo demanda dentro de la ficha o de una respuesta («Ver el contexto en el grafo»).

## Avisos y notificaciones (en progreso)

La columna izquierda es una **lista de notificaciones** de AEGIS:

- **Posible cadena en curso**: eventos que encajan con etapas seguidas de una cadena de ataque conocida.
- **Parecido a un incidente pasado**: al vectorizar, la búsqueda en Qdrant encontró un incidente anterior parecido (se muestra la similitud).
- **Decisiones de AEGIS**: por ejemplo, «Separé un cambio de rol», para que el analista entienda por qué algo no se agrupó.

**Regla de urgencia (propuesta):** si la confianza es **≥ 0,85**, el aviso pasa a **urgente** (`.ae-notice--urgent`). Va fijado arriba, con fondo `sev-critical-soft` y la palabra «Urgente», y lleva el número de confianza visible. El resto se ordena por hora. *Pendiente:* confirmar el umbral y si los avisos se pueden posponer.

**Formato compacto (decidido):** cada aviso es una fila de 44 px (icono, «Urgente» si aplica, título corto con la entidad principal, riesgo y hora). La descripción y las acciones se despliegan con hover, foco o clic. Ver el componente Notice.

Cada fila de la lista que tiene un aviso lleva una marca (`.ae-flag`: «Posible cadena», «Parecido a uno pasado») que la conecta con el aviso.

## Pantallas a diseñar (claro y oscuro)

1. **Inicio**: lo de arriba sin ficha abierta. *Hecho en el lienzo.*
2. **Respuesta a una consulta**: texto corto en el hilo y tres candidatas (`.ae-cand`) con barra de puntaje; «Ver las 10» y «Ver el contexto en el grafo» se despliegan. *Pendiente:* decidir si las candidatas se abren en el centro o en el panel derecho.
3. **Incidente abierto**: ficha a la derecha con riesgo (0–100), nivel, título, tira de tácticas, cadena de etapas numerada, línea de tiempo con repetidos colapsados («×5, 5 cuentas»), «Preguntar a AEGIS sobre este incidente» y cómo se calculó el riesgo. *En progreso.*
4. **Estados**: cargando (`.ae-skel`), error (`.ae-banner--error`), sin modelo de lenguaje (`.ae-banner--warn`, en naranja), bandeja vacía (`.ae-empty`) y móvil.

## Responsive

- **≥ 1280 px**: tres columnas.
- **< 1280 px**: la ficha del incidente se abre encima de la lista como panel lateral, con «Cerrar».
- **≤ 760 px**: una columna. Primero los incidentes, debajo los avisos; el cuadro de consulta queda fijo abajo. La tira de tácticas pasa a `.ae-strip--sm`.
- Probado hasta 400 px de ancho.

## Datos de ejemplo (escenario del laboratorio)

| Riesgo | Nivel | Incidente | Etapas | Demo |
|---|---|---|---|---|
| 100 | Crítico | SSH → login → sudo → usuario nuevo | Acceso inicial, persistencia, escalada, credenciales | sí |
| 95 | Crítico | Spray desde `203.0.113.77` contra 5 usuarios (T1110); `jlopez` pasa a admin (T1098) y exporta 10 000 filas (T1213) | Credenciales, escalada, recolección | no |
| 83 | Alto | PowerShell codificado desde Word → tarea programada | Acceso inicial, ejecución, persistencia, evasión | sí |
| 73 | Alto | Señuelo: `ana.ruiz`, un solo cambio de rol desde otra IP | Escalada | no |
| 19 | Bajo | Enumeración repetida de una cuenta de servicio | Descubrimiento | sí |
