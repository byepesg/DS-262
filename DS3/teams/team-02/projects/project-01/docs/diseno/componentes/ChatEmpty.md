# ChatEmpty

El chat antes del primer mensaje: Curru saluda y propone preguntas sacadas de lo que pasa en el turno, para que nadie quede frente a un cuadro vacío.

## Partes, en orden
1. **La franja de Curru** (`.ae-chat-empty__stage`, 100 px de alto y todo el ancho de la columna): Curru en `watch` (px 5). Es su área: ahí camina, y nunca sobre el texto.
2. **Saludo** (`.ae-chat-empty__hello`): «Hola, soy Curru. Vigilo el turno contigo.» + una línea de qué puede hacer.
3. **Para empezar, desde lo que pasa ahora** (`.ae-starters`): 4 `.ae-starter` **generados con datos reales**, nunca fijos:
   - `--urgent`: del aviso urgente más reciente («¿Por qué el 100 tiene 9 etapas?»).
   - `--past`: del parecido más alto («Compara el 83 con INC-0388»).
   - `--technique`: la técnica que más se repite hoy («¿Qué mitiga T1110?»).
   - sin modificador: «Resume lo que va del turno».
   Cada uno lleva en `.ae-starter__why` de dónde salió («Del aviso de hace 2 min»). Al pulsarlo, se envía.
4. **O describe algo que viste** (`.ae-templates`): frases para completar. Al pulsar una, se copia en el cuadro con `___` seleccionado para escribir encima; no se envía.
5. **Retomar** (`.ae-link`): la última conversación, si hay una.
6. El cuadro de consulta abajo, con la misma columna de 640 px.

## Reglas
- Si no hay incidentes, los starters pasan a ejemplos fijos y Curru se muestra en `rest` con «Todo tranquilo por ahora».
- Desaparece con el primer mensaje; no vuelve hasta una conversación nueva.
- Textos cortos, tuteo, sin signos de admiración.
