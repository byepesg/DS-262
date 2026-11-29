# Revisión externa, segunda ronda (2026-11-26)

Revisor independiente. Todo lo medido sale de scripts en `revision_externa_2/` (ejecutados con `.venv/bin/python -I`; salidas `bN_out.txt` al lado). No usé Gemini, ni C, ni Modal, ni sudo, ni leí `tests/espanol/auditoria/` ni `secrets/`. Usé la GPU local solo para embeber con el 0.6B (b6, b9; unos minutos). No sobrescribí nada del repo. Lo que no pude verificar está marcado.

## (a) Veredicto en 5 líneas

1. **Las cifras de CSLS de E36 (93.3 % top-10, 71.7 % top-1 en operador) no se pueden sostener**: son compatibles con un sesgo estructural (el examen usa técnicas que no están en el pool de entrenamiento). Una penalización constante de 0.05 a las 586 técnicas entrenadas, sin mirar la consulta, reproduce casi exacto el resultado (top-1 70.8 %, MRR 0.796 frente a 71.7 % y 0.799). Con una réplica en 0.6B y el pool real, la ganancia de CSLS en operador desaparece cuando se quita el sesgo.
2. **Lo sostenible hoy**: top-10 exacto sin corrección 90.0 % [Wilson 83.3-94.2] en consultas de operador sintéticas y 89.2 % [82.3-93.6] en alertas sintéticas; top-1 57.5 % [48.6-66.0] y 35.0 % [27.1-43.9]. Son cifras sobre exámenes sintéticos del mismo generador que el entrenamiento, no sobre operadores reales.
3. **El 4B probablemente ya está cerca del techo del examen de operador**: de sus 12 fallos de top-10, 9 también los falla el 0.6B; el salto 0.6B → 4B en top-10 de operador es +4.2 puntos y no es significativo (McNemar p=0.23). En alertas el salto sí es grande (+15.0, p<0.001). Un 8B probablemente cambie poco el top-10 de operador y no lo vas a poder medir con 120 consultas.
4. **La medición que más falta y es barata es el 4B sobre TRAM2** (examen humano externo): hoy solo está medido el 0.6B (top-10 ~86 %, IC por técnica 80.6-90.9). Sin ella no se sabe si el salto del 4B es capacidad o ajuste al estilo DeepSeek.
5. **Los niveles de confianza por margen funcionan en operador pero no transfieren**: el umbral calibrado en operador, aplicado a alertas, da 47.8 % de top-1 con 19 % de cobertura (contra 88 % que prometía). Hay que calibrar por tipo de entrada.

## (b) Hallazgos con evidencia

### H1. La mejora por CSLS está inflada por el diseño (b4, b5, b6)
Mecanismo: en E34-E36 el pool de sesgo son las 1172 consultas de entrenamiento (2 por técnica, 586 técnicas). Cada doc de esas 586 técnicas tiene sus 2 consultas propias en su top-k, así que su `r_d` sube y CSLS lo penaliza. Los docs de las 120 técnicas del examen no tienen consultas en el pool, no se penalizan. Como el examen solo contiene técnicas retenidas, CSLS les regala una ventaja que **no existiría en despliegue** (donde todas las técnicas tienen consultas en el histórico).

Pruebas:
- **Oráculo constante** (`b5_oraculo_sesgo.py`): restar δ a las 586 técnicas entrenadas, nada más. Con 4B, operador: δ=0.05 → top-1 70.8 %, top-10 96.7 %, MRR 0.796 (CSLS publicado: 71.7 %, 93.3 %, 0.799). Alertas: δ=0.05 → top-1 53.3 %, MRR 0.683 (CSLS publicado alertas: top-1 49.2 %, MRR 0.627). Un descuento que no mira la consulta explica el efecto observado. Esto es compatibilidad, no prueba: no tengo los vectores del pool con el 4B (no se guardaron; el adaptador LoRA no está en el repo local).
- **Pool neutro con el 4B** (`b4_csls_sesgo.py`): pool = el otro examen (120 consultas, técnicas disjuntas de las evaluadas). Operador: top-10 90.0 → 88.3-89.2, top-1 57.5 → 57.5-60.0. Alertas: peor (top-10 89.2 → 80-89). No hay mejora sólida. En este proxy los docs-objetivo del pool tienen `r_d` 0.06-0.08 más alto que el resto.
- **Réplica con el pool real en 0.6B enriquecido** (`b6_csls_real06.py`, reproduce E35: 49.2 % top-1, 85.8 % top-10, CSLS k=5 a=1.0: 87.5 % / MRR 0.589): `r_d` medio de docs entrenados 0.510 vs docs de examen 0.477 (diferencia 0.033); si a cada doc se le excluyen sus propias consultas del pool la diferencia es 0.006, o sea **toda la brecha es efecto del objetivo propio**. Con esa versión sin sesgo, en operador CSLS no mejora (top-10 84.2 % con k=5 a=0.5 vs 85.8 % sin corrección; top-1 47.5 % vs 49.2 %). En alertas queda una mejora pequeña (MRR 0.374 → 0.407-0.413; top-1 20.8 → 25.8-27.5 %), contra 0.47 con el pool sesgado.
- Lectura: hay algo de hubness real corregible (alertas, 0.6B), pero la cifra de operador del 4B con CSLS no la usaría. Con el 4B el sesgo probablemente es mayor (pérdida de entrenamiento 0.64 frente a ~1.7: las consultas de entrenamiento se pegan más a sus docs); eso es una inferencia, no medida.
- Además la hubness **residual del 4B es baja**: los 10 docs más frecuentes ocupan 5.7 % (operador) y 7.1 % (alertas) de los 1200 huecos de top-10, asimetría de N10 0.93 y 1.44 (`b2_out.txt`). Queda poco que corregir.
- Verificación definitiva barata (no hecha, es Modal): embeber las 1172 consultas con el 4B, guardar `Qp`, y recalcular CSLS con exclusión de objetivo propio. Minutos de A10G (función `embeber` ya existe).

### H2. Qué explica los fallos restantes (b2, b3)
Exámenes del 4B sin corrección. Fallos de top-10: operador 12/120, alertas 13/120. Pruebas exploratorias, ~12 contrastes por examen sin corrección por comparaciones múltiples:
- **Breve vs detallada**: operador top-10 93.3 % vs 86.7 % (n=60 y 60); alertas 88.3 % vs 90.0 %. Longitud en palabras vs rango: rho 0.04 (p=0.63) y -0.06 (p=0.50). No hay señal.
- **Padre vs subtécnica**: top-1 operador 40.0 % (padres, n=40) vs 66.2 % (subtécnicas, n=80); top-10 87.5 vs 91.2. En alertas los padres fallan más en top-10 (81.8 % vs 93.4 %). Al menos 5 de los 13 fallos de alertas son etiquetas-padre cuya familia ya está en el top-10 (T1027, T1559 x2, T1574 x2): son de estructura de etiqueta.
- **Hermanos/hijos de la técnica**: sin relación clara con el top-10 (rho -0.17 p=0.07 operador; +0.11 p=0.22 alertas).
- **Ejemplos de entrenamiento**: las 120 técnicas de examen tienen **0 consultas de operador por diseño**, así que esa relación no se puede medir con estos exámenes. Con los ejemplos en inglés: técnicas con 0 ejemplos EN (16 por examen) fallan el top-10 en 31 % (5/16) vs 7 % (7/104) en operador (Fisher p=0.010, sin corregir) y 12 % vs 11 % en alertas (p=0.68); conjunto de los dos exámenes 22 % (7/32) vs 9 % (18/208), p=0.055. Spearman rango vs EN: -0.145 (p=0.12) y -0.05 (p=0.57).
- **Ejemplos de procedimiento en el documento**: EN=0 y "0 procedimientos en el doc" coinciden en 32 de 40 casos (misma causa: técnicas sin ejemplos de procedimiento en ATT&CK), no se pueden separar. En operador, 5 de los 12 fallos son de 3 técnicas (T1204.003 x2, T1583 x2, T1650), así que el "efecto" son 3 técnicas, no 5 independientes. Y al menos T1204.003 es un problema de etiqueta.
- **Longitud de la descripción**: rho -0.23 (p=0.011) en operador, -0.14 en alertas (p=0.12); pero la descripción está truncada a unas 150 palabras en `docs_enr.json` (rango casi plano), así que no la interpretaría.
- **Vecino más cercano del doc** (confundibilidad intrínseca): rho 0.17 (p=0.07), 0.07 (p=0.47): nada firme.
- **Distribución de los fallos de top-1** (operador, 51 fallos): 13 con el top-1 en la misma familia, 8 con el top-1 igual a la etiqueta-padre/hijo exacto. En alertas (78 fallos): 32 en la misma familia, 21 padre/hijo exacto. Top-1 padre/hijo operador 64.2 % [55.3-72.2].
- Conclusión: **la única señal débil es "técnicas sin material más allá de la descripción oficial"**; es exploratoria y con muestra mínima. No es base para recomendar nada.

### H3. TRAM2: lo que aporta la cifra y lo que no (b9)
Con el 0.6B enriquecido (el 4B no se puede evaluar localmente), 4498 frases, 48 técnicas, 149 informes: top-1 46.1 %, top-10 85.7 %, igual que E37 (reproduce). Los IC de E37 (84.7-86.7 para top-10) ignoran la dependencia: las frases vienen en bloques por informe y por técnica, y la distribución está muy concentrada (T1027 661 frases, T1140 427; las 5 técnicas mayores son 41 % de las frases; mediana 58 por técnica). Con bootstrap por bloques: por informe top-10 [83.8-87.5], por técnica top-10 [80.6-90.9] y top-1 [36.1-57.1]. Macro por técnica: top-1 50.8 %, top-10 86.7 %. Hay que citar el IC por técnica.

### H4. Niveles de confianza por margen (b7)
- En operador, 4B: cobertura 35 % → top-1 88.1 % (37/42, Wilson 75.0-94.8); 50 % → 78.3 % (66.4-86.9). Pero el umbral lo elegí mirando el mismo examen.
- Transferencia entre exámenes (umbral fijado en uno, aplicado al otro): operador → alertas, umbral al 35 %: cobertura real 19 %, top-1 47.8 % (11/23, 29.2-67.0); al 50 %: cobertura 42 %, top-1 45.1 %. Alertas → operador: cobertura 45 %, top-1 79.6 % (43/54). El margen no es comparable entre tipos de entrada. Hace falta calibrar por tipo de entrada, con un conjunto de calibración no sintético.

### H5. 0.6B enriquecido vs 4B LoRA, comparación pareada (b8)
Mismos documentos enriquecidos y mismas consultas. Operador: top-10 108 vs 103 de 120 (+4.2 puntos, IC por bloques [-2.5, +10.8], McNemar p=0.23); top-1 69 vs 59 (+8.3, [+0.8, +15.9], p=0.064). Alertas: top-10 107 vs 89 (+15.0, [+8.3, +21.7], p<0.001); top-1 42 vs 25 (+14.2, [+5.8, +22.5]). Los 12 fallos de top-10 del 4B en operador: 9 también los falla el 0.6B; los 13 de alertas los falla también el 0.6B. Confusores: el 4B es LoRA r=64 con 2 épocas, el 0.6B es ajuste completo con 3; no se puede atribuir la diferencia solo al tamaño.

## (c) Mejoras candidatas: base, impacto acotado, costo, riesgo

| # | Mejora | Base | Impacto esperado, acotado por lo medido | Costo | Riesgo | Estado |
|---|---|---|---|---|---|---|
| 1 | Medir el 4B en TRAM2 (examen humano) y re-medir CSLS con exclusión de objetivo propio | H1, H3 | No mejora el modelo: decide qué cifras se pueden publicar y si el salto 0.6B→4B es capacidad o estilo | Embeber ~4500 frases + 1172 consultas con `embeber` en Modal: minutos de A10G; costo no verificado (tarifa) | Ninguno | **Con base** (prioridad) |
| 2 | Quitar de las cifras de cabecera el CSLS de E34-E36 | H1 | Evita afirmar +3.3 a +14 puntos que no son transferibles | Ninguno | Ninguno | **Con base** |
| 3 | Validación cruzada por técnica (entrenar con las 706, evaluar por pliegues de técnicas) | H1, H2: sin ella no hay forma de separar generalización de familiaridad | No sube el modelo; da la cifra honesta. Con 5 pliegues de ~15 min (E36), ~77 min de A10G; con la tarifa implícita de E12 (0.37 USD por 19.3 min) serían ~1.5 USD, estimación derivada, sin verificar | Moderado | Bajo | **Con base** |
| 4 | Niveles de confianza por margen | H4: funciona en operador; no transfiere | Operador: top-1 78-88 % al 35-50 % de cobertura (umbral no validado fuera del examen). Alertas: no demostrado | Bajo; necesita conjunto de calibración por tipo de entrada | Medio: umbrales que no transfieren dan falsa confianza | **Con base solo para consultas tipo operador; sin base como regla general** |
| 5 | Corrección de hubness (CSLS) adicional | H1: sin sesgo, 0 en operador y ~+0.035 MRR en alertas en 0.6B; la hubness residual del 4B ya es baja | ≤ ~0 a +3 puntos, no medido para el 4B | Bajo | Sesgo si el pool contiene las técnicas del examen | **Sin base** para el 4B; no la recomiendo |
| 6 | Evaluador (reranker) entrenado con LoRA sobre el top-10 | Solo el techo (top-1 57.5 → 90.0 %) y que el reranker genérico no ayudó (57.5 → 55.0 %). Ninguna evidencia de que uno entrenado mejore | El techo es teórico: 11 de los ~32.5 puntos son confusiones dentro de la misma familia (p. ej. padre/hijo) que la etiqueta no distingue | Alto | Alto | **Sin base** (el techo no es evidencia); no la recomiendo |
| 7 | Más consultas de operador | Solo E29/E30 (0.6B, mismo generador): 354 → 1172 dio +0.043 MRR con retornos decrecientes. Nada medido con el 4B | Desconocido para el 4B | API de generación | Medio: ajuste al estilo del generador | **Sin base** para el 4B |
| 8 | Otro generador de datos | Sin experimento. El único contraste de estilo posible es TRAM2 con el 4B (punto 1) | Desconocido | API | Medio | **Sin base** hasta tener TRAM2 con el 4B |
| 9 | Entrenar también el lado documento | Sin experimento en el repo (E35 solo cambia el contenido del doc, no lo entrena) | Desconocido | Alto (reindexar) | Medio | **Sin base** |
| 10 | Enriquecer docs de técnicas sin ejemplos de procedimiento | H2: señal débil (operador 31 % vs 7 % de fallo, p=0.010 sin corregir; 3 técnicas explican 5 fallos; EN=0 y sin procedimientos coinciden) | Como máximo unos pocos fallos del operador; T1204.003 es problema de etiqueta | Medio | Bajo | **Sin base suficiente** (exploratorio) |
| 11 | Auditar etiquetas / aceptar padre-hijo-hermano equivalentes y reportar exacto y por familia | Tu análisis de errores y H2: 5 de 13 fallos de alertas son etiqueta-padre con la familia ya en el top-10; top-1 padre/hijo 64.2 % vs 57.5 % exacto | Cambia la métrica, no el modelo | Bajo (humano) | Ninguno | **Con base** |

## (d) El 8B: estimación argumentada

Datos propios:
- 0.6B → 4B (H5, con confusores): operador top-10 +4.2 puntos (no significativo), top-1 +8.3; alertas top-10 +15.0, top-1 +14.2 (significativos). Los fallos de top-10 que quedan en el 4B son casi todos persistentes: 9/12 en operador y 13/13 en alertas ya fallaban con el 0.6B.
- Tu lectura de los 12 fallos de operador: ~2 genuinos. Mi conteo con los datos: al menos 5 son de etiqueta/estructura evidente (T1204.003 x2, T1583 x2 con la familia en el top-10, T1650 que no sostiene la etiqueta) y varios más son padre/hijo o vagos. Si solo ~2 son capacidad, un modelo más grande puede ganar como mucho 2-3 consultas de 120 en top-10 operador (~+2 puntos). En alertas el margen es mayor: 13 fallos, de los cuales al menos 5 son etiqueta-padre; techo de capacidad no estimable con confianza.
- Literatura verificada (ficha del modelo en Hugging Face, `Qwen/Qwen3-Embedding-8B`, leída hoy): MTEB multilingüe 64.33 (0.6B), 69.45 (4B), 70.58 (8B); MTEB inglés v2 70.70, 74.60, 75.22; C-MTEB 66.33, 72.27, 73.84. De 4B a 8B la ganancia es ~1.1 puntos, ~una quinta parte de la de 0.6B a 4B (5.1). La página del artículo en arXiv (2506.05176) no trae esos números (solo el resumen); no leí el PDF. Es un benchmark general, no recuperación de ATT&CK en español.
- Extrapolación (hipótesis sin respaldo, no una recomendación): escalar linealmente esa razón daría ~+1 punto en top-10 operador y ~+3 en alertas. No hay base para decir más.

Estimación: **top-10 operador: 0 a +2 puntos, indistinguible del ruido** (error estándar ~3 puntos con n=120; la diferencia 4B vs 0.6B de +4.2 ya no es significativa). Top-1 y alertas: posible mejora algo mayor, no acotada con datos. Para medir diferencias de 2 puntos con una prueba pareada hacen falta del orden de miles de consultas o un examen distinto; con estos exámenes un resultado del 8B entre ±3 puntos de top-10 no se debe leer como diferencia. Decidir con TRAM2 y con comparación pareada (McNemar, `b8_pareado.py`), no con el promedio.

## (e) Redacción honesta de la afirmación de precisión

Sostenible hoy (4B LoRA, documentos enriquecidos, búsqueda sobre 706 técnicas, sin corrección de hubness):

> "En un examen sintético de 120 consultas en español escritas al estilo de un operador (60 técnicas retenidas del entrenamiento), la técnica correcta aparece entre las 10 primeras en el 90 % de los casos (IC 95 %: 83-94 %) y es la primera en el 57,5 % (49-66 %). En 120 alertas de telemetría sintéticas, 89 % (82-94 %) y 35 % (27-44 %). Las etiquetas y los exámenes proceden de un único generador de lenguaje (DeepSeek), igual que los datos de entrenamiento, y no han sido validados por humanos. Para frases de informes reales en inglés (TRAM2, 48 técnicas) solo está medida una versión anterior más pequeña: 86 % en el top-10 (IC por técnica 81-91 %). No se ha medido todavía el modelo actual con operadores reales."

No sostenible ahora: los 93,3 % / 71,7 % con corrección de hubness; "cercano a 100 %"; cualquier cifra de niveles de confianza fuera del examen de operador; la afirmación de que un 8B o un evaluador entrenado mejoran.

Para poder sostener más, en orden: (1) 4B en TRAM2 con IC por técnica; (2) re-medir CSLS con exclusión de objetivo propio (o descartarlo); (3) conjunto de unas decenas de consultas escritas por humanos, ideal alertas reales, para calibrar los niveles de confianza; (4) validación cruzada por técnica.

## No pude verificar
- CSLS con el 4B y el pool real (no hay vectores del pool ni adaptador local); mi argumento del sesgo es una réplica en 0.6B y un oráculo, no la medición con el 4B.
- El 4B en TRAM2 (no hay adaptador local; evalué solo el 0.6B).
- Cuánto del 8B: no hay datos del 8B; la estimación es argumentada, no medida.
- La clasificación fallo-por-fallo (etiqueta frente a capacidad) es juicio sobre consultas y top-1, no medida; la ceguera de los jueces externos no la toqué.
- El origen de CSLS y de la hubness como problema general los cito de memoria (Conneau et al. 2018 para CSLS, no verificado en esta sesión: el resumen de arXiv 1710.04087 no los menciona).

## Archivos (`aegis/revision_externa_2/`)
`b1_datos.py` (carga y conteos), `b2_errores.py` (+`b2_out.txt`), `b3_senal.py` (`b3_out.txt`), `b4_csls_sesgo.py`, `b5_oraculo_sesgo.py`, `b6_csls_real06.py` (usa GPU unos minutos; cachés `q06.npz`), `b7_ic.py`, `b8_pareado.py`, `b9_tram.py` (cachés `q06_tram.npy`, `p6_*.npy`). Los `.npy`/`.npz` son cachés.
