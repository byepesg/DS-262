# Criterio de auditoría de etiquetas (B) — BORRADOR para revisión de Miguel

Estado: **APLICADO (2026-11-26) por delegación de Miguel** ("encárgate tú"): Claude adjudicó, no Miguel. Respuestas por defecto a las preguntas abiertas: (1) padre/hija sí; (2) juez Gemini (`gemini-3.5-flash-lite`, temperatura 0, calidad del juez NO verificada); (3) ambiguos aparte; (4) C NO se toca. Ver E18 en `docs/BUSQUEDA_EXPERIMENTOS.md`. No se modifica `tests/casos_sigma_B.json`; la auditoría se guarda en un archivo aparte (`tests/auditoria_B.json`) y las dos métricas se reportan juntas.

## Divulgación (sesgo conocido)
Este criterio se escribe **después** de haber visto los 18 fallos en top-1 de B (2026-11-26). Eso es un sesgo: las reglas de abajo podrían estar inconscientemente hechas a la medida de esos casos. Mitigación: (1) el criterio es genérico (no nombra casos), (2) se aplica a los **40** casos de B, no solo a los fallos, (3) lo aplica un juez que no ve ni la etiqueta de Sigma ni la salida de nuestro sistema, (4) Miguel resuelve los desacuerdos, (5) se publican las dos métricas, la cruda y la auditada.

## Qué se audita y qué no
- Se audita **solo B** (conjunto de ajuste). **A** (manual) no se toca. **C** no se toca hasta que Miguel decida: C ya fue visto una vez (E16) y su examen final sigue pendiente.
- Se audita la **etiqueta esperada**, nunca el sistema. Ninguna etiqueta se cambia mirando si el sistema acierta.

## Reglas de aceptación (fijas, en este orden)
1. **Etiqueta original de Sigma:** siempre válida (es el dato de partida; nunca se quita).
2. **Padre/hija:** si la etiqueta es una técnica, se acepta también su subtécnica, y si es subtécnica se acepta su técnica padre (mismo `T####`). Ya es lo que mide la métrica "por familia"; aquí pasa a ser regla de la auditada.
3. **Otras etiquetas ATT&CK de la misma regla Sigma** (si la regla tiene más de una `attack.t####`): todas válidas. Hoy solo usamos una.
4. **Mismo nombre en ATT&CK 20.1:** técnicas con idéntico nombre oficial (p. ej. dos "Code Repositories" en tácticas distintas) se aceptan entre sí.
5. **Veredicto del juez** (paso siguiente): una técnica adicional se acepta **solo si** (a) el juez la propone viendo únicamente el contenido de la regla, y (b) Miguel la aprueba. Sin aprobación de Miguel no entra.
6. **Caso ambiguo:** si el juez no puede respaldar con claridad ninguna técnica concreta (o discrepa de Sigma sin argumento claro), el caso se marca `ambiguo`. Los ambiguos **no se eliminan**: se reportan en una tercera columna, con y sin ellos.

## Procedimiento
1. Miguel aprueba o corrige este criterio.
2. Se arma un archivo de entrada con, por regla: título, descripción, `logsource`, detección y la lista de técnicas de ATT&CK 20.1 (id + nombre). **Sin** etiqueta de Sigma, sin id de técnica esperada, sin salida del sistema.
3. Gemini (temperatura 0) devuelve por regla: técnica(s) principal(es), alternativas válidas y una frase de justificación. Se cachea la respuesta.
4. Un script compara el veredicto con la etiqueta de Sigma y produce una lista de **desacuerdos** (los 40 casos pasan por el mismo proceso).
5. **Miguel resuelve cada desacuerdo** (acepta, rechaza o marca ambiguo). Yo no cambio ninguna etiqueta por mi cuenta.
6. Se calculan las tres métricas sobre B: **cruda** (solo etiqueta Sigma), **auditada** (reglas 1-6 aprobadas) y **auditada sin ambiguos**. Se documenta como E18 en `docs/BUSQUEDA_EXPERIMENTOS.md`, con la lista completa de cambios.

## Qué NO se hace
- No se quitan casos por ser difíciles para el modelo.
- No se usa lo que devuelve el sistema para decidir etiquetas.
- No se tocan las etiquetas de A ni de C.
- No se reporta la métrica auditada sin la cruda al lado.

## Preguntas abiertas para Miguel
1. ¿Aceptas la regla 2 (padre/hija en ambos sentidos)? Es la más generosa; sin ella, el caso Set-Acl cuenta como fallo.
2. ¿Aceptas que el juez sea Gemini (temperatura 0), o prefieres revisar tú los 40 sin juez? (Más fiable pero más trabajo: son 40 reglas.)
3. ¿Los ambiguos se reportan aparte (mi propuesta) o prefieres otra política?
4. ¿Quieres que C pase por este mismo proceso antes de su examen final, o que quede con las etiquetas originales?

## Desviaciones y decisiones durante la aplicación (honestidad)
- **Regla 5b (añadida al adjudicar):** del juez solo se aceptan sus técnicas *principales*, y se descartan las genéricas `T1059.*` (intérprete) salvo que la etiqueta de Sigma ya sea de esa familia; si no, cualquier regla de PowerShell sumaría un acierto trivial. Las *alternativas* del juez solo sirven para confirmar la etiqueta de Sigma, no se agregan.
- **Regla 2 solo cubre padre↔hija**, no hermanas (T1069.001 vs T1069.002); la hermana entra solo si el juez la propone como principal (regla 5).
- **Ambiguos (2 de 40):** PUA Crassus y Suspicious Git Clone; el juez no se agrega y se reportan aparte.
- **Archivo `tests/auditoria_B.json` congelado antes de medir** (sha256 `63f6cf3aa4c9cc91f43c7bf4cca0e0c3c803b180f23ee166254afcea6ab989a8`); luego se midió con `vector/auditoria_medir.py`. `tests/casos_sigma_B.json` NO se modificó.
- Los fallos de B ya se habían visto antes de escribir el criterio (sesgo declarado arriba).
