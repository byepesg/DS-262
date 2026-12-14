# Revisión externa de la búsqueda de AEGIS (2026-11-26)

Revisor externo, llegué en frío. Todo lo que sigue lo verifiqué con código y datos del repo (scripts en `revision_externa/`, ejecutados con `.venv/bin/python -I`).
No usé Gemini, no toqué C, no usé sudo, no lancé nada en Modal, no sobrescribí archivos del repo. Lo que no pude verificar está marcado como tal.

## (a) Veredicto en 5 líneas

1. **No hay un error de fondo en la métrica ni en el código de evaluación**: reproduje 57/78/99 (top-1/3/10) en el examen del operador; la agregación por entidad es correcta y los IDs existen.
2. **El problema principal es la definición del objetivo**: con etiqueta única sobre ATT&CK, una parte grande de los 21 fallos no son del modelo (padre/hijo, hermanos casi idénticos, consultas que no sostienen la etiqueta). Por mi lectura, ~15 de los 21 fallos son de etiqueta/estructura y solo ~6 son errores genuinos. "Cercano a 100 %" con etiqueta única **no es alcanzable**; un techo realista es ~90 % exacto (≈95 % por familia).
3. **Hay una afirmación falsa en la documentación sobre fugas**: el doc dice que las 120 técnicas de los exámenes están excluidas del entrenamiento; solo es cierto para las consultas de operador. Los 4094 ejemplos en inglés incluyen 371 ejemplos de 52 de las 60 técnicas del examen (no es fuga de texto, es exposición de técnica). Además, entrenamiento y examen salen del mismo generador y prompt (DeepSeek): el examen mide poco la generalización a operadores reales.
4. **Lo más rentable y barato primero**: corrección de *hubness* (CSLS / softmax inverso) sin reentrenar: top-10 99→103-105 en operador y 90→95-96 en alertas (MRR +0.03 y +0.07), y después **arreglar el examen** (multi-etiqueta por familia + 30-40 consultas escritas por un humano) antes de seguir gastando en modelos.
5. **Lo que más puede subir el techo del modelo** (no de la etiqueta): entrenar con las 706 técnicas y medir con validación cruzada por técnica, afinar también el lado documento con texto enriquecido (nombre + descripción + procedimientos), y datos de varios generadores. No esperes más de ~+3-5 puntos de top-10 de cada una; el resto lo decide la calidad de las etiquetas.

## (b) Hallazgos numerados, con evidencia

### H1. La evaluación reproduce y está bien agregada
- `revision_externa/a1_rank.py` carga `data/ft/q-qwen3-op10/ep3` + `data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy`, agrega por `entity_id` (mejor fragmento), y da **top-1 57, top-3 78, top-10 99, MRR 0.590** (el 0.583 del doc corresponde a cortar en 10; yo conté puestos hasta 40). Coincide.
- La matriz de documentos tiene 750 filas (44 técnicas con segundo fragmento); `lista_densa` (`vector/local_eval.py:59`) deduplica por entidad antes de cortar el top-10, así que los fragmentos duplicados no ocupan puestos. Bien.
- Todos los IDs de etiqueta de los exámenes de operador, alertas y B existen en las 706 técnicas (`a3_leak.py`, `colab/bundle_q/ents.json`). No hay IDs revocados/cambiados entre las etiquetas. (No miré C, por la regla.)
- Pequeña asimetría: el entrenamiento usa solo el **primer** fragmento de cada técnica (`colab/preparar_bundle.py`: `primero`), la evaluación usa el mejor de los dos en las 44 que tienen dos. Efecto probablemente mínimo; no medido.
- Truncamiento: tokens por documento mediana 200, p90 339, máx 682; con `max_seq_length=384` se truncan **23 de 750** (3 %). En entrenamiento `max_seq_length=96` y la instrucción ocupa 26 tokens: se truncan 33 de 6438 ejemplos (0.5 %); en el examen la consulta más larga mide 92 tokens (<96). No es un problema. Reproduce: `a4_misc.py` y el fragmento de tokenización de la sesión (cifras arriba).

### H2. Contradicción con el doc: sí hay técnicas del examen en el entrenamiento (solo en inglés)
- `a3_leak.py`: lotes de operador (1172 consultas, 586 técnicas): **0** técnicas del examen. Correcto.
- Pero `data/ft/train.jsonl` (4094 ejemplos en inglés, parte de `train_op10.jsonl`) contiene **371 ejemplos de 52 de las 60 técnicas del examen de operador** (y 350 de 52 de las 60 del examen de alertas). Los 6438 ejemplos de `train_op10.jsonl` incluyen esos 371.
- Ninguna consulta del examen aparece en el entrenamiento (solape máximo de trigramas 0.35, media 0.13; 7 de 120 pasan de 0.30; ver `a3_leak.py`), así que no es fuga de texto. Pero la frase del doc "ninguna técnica de las 120 de examen en el entrenamiento" es falsa para el conjunto completo.
- Dirección del sesgo: ambigua. Las técnicas del examen reciben positivos en inglés pero cero en español de operador, y las otras 586 reciben ambos; por eso el examen mide algo raro: generalización a técnicas sin ejemplos de operador. Eso probablemente es **pesimista** respecto al despliegue (donde las 706 tendrían ejemplos), pero no lo puedo cuantificar sin reentrenar.
- Hay además 16 técnicas sin ningún ejemplo en el entrenamiento (`a3_leak.py`).

### H3. Mismo generador y mismo molde en entrenamiento y examen
- Prompt de examen: `tests/espanol/prompt_deepseek_operador.md`. El generador **ve el nombre de la técnica** y escribe una consulta; los lotes de entrenamiento salen del mismo generador.
- Prefijos repetidos: en entrenamiento 62 de 1172 consultas empiezan "En un servidor" (5 %), en el examen 7 de 120; longitud mediana 22.5 vs 25 palabras. El modelo aprende el molde. La mejora 0.454→0.583 mide en buena parte "aprender el estilo DeepSeek"; el propio doc lo reconoce como cautela, pero sigue siendo el único número de operador que tienen.
- Consecuencia: **no sabemos cuánto de 82.5 % se mantiene con un operador real**. Es probablemente optimista en estilo y pesimista en técnicas no vistas; neto desconocido.

### H4. Los fallos son mayoritariamente de etiqueta o estructura (ver sección c)
- 40 de las 120 etiquetas son técnicas **padre** (sin sufijo); 28/40 llegan al top-10 frente a 71/80 de las subtécnicas (70 % vs 89 %). Con padres que tienen hijos (T1499, T1568, T1583, T1547, T1069, T1497), cualquier hijo es una respuesta igual de válida y sale por encima del padre.
- Por familia el top-10 es 108/120. Los 12 restantes no están ni en la familia.
- Recall exacto a k: k=10 99, k=15 104, k=20 107, k=30 111, k=40 112 (de 120). Por familia: 108, 112, 113, 115, 116. **8 consultas no tienen la técnica en el top-40**: un reranker (local o LLM) no puede pasar de ~93 % exacto sobre esta lista (`revision_externa/a2_errors.py` + el cálculo en el chat).
- 17 de los 63 fallos de top-1 tienen el top-1 en la misma familia (top-1 por familia 74/120 frente a 57 exacto). El entrenamiento enmascara a los hermanos de la familia (`entrenar_consulta_qwen3.py`: `mismo[y]`), así que el modelo **nunca aprende a ordenar dentro de una familia**; eso lo decide solo el vector base del documento. Es una decisión consciente, pero explica por qué el top-1 exacto (57) queda lejos del top-10 (99).

### H5. Hubness: unos pocos documentos absorben el top-10 (y se corrige sin reentrenar)
- Aparición en el top-10 de las 1172 consultas de entrenamiento: T1059 66 veces, T1543 61, T1189 55, T1074.001 49, T1570 47, T1218 47, T1205 45, T1082 44 (de 1172 consultas, es decir ~4-5 % cada uno); `a5_out.txt`.
- Corrección sin entrenar (`a5_post.py`, `a6_center.py`; el pool de sesgo son las 1172 consultas de entrenamiento codificadas con el modelo final, resultados en `a5_out.txt` y `a6_out.txt`):

| Variante | Operador top1/top3/top10/MRR | Alertas top1/top3/top10/MRR |
|---|---|---|
| base (actual) | 57/78/99/0.583 | 31/64/90/0.412 |
| CSLS k=10, a=0.5 | 59/88/103/0.614 | 38/68/91/0.465 |
| CSLS k=10, a=1.0 | 59/83/103/0.608 | 42/70/96/0.487 |
| softmax inverso T=0.05, a=1.0 | 59/85/105/0.616 | 41/68/95/0.480 |
| centrar documentos / consultas | peor (0.547-0.577) | peor o igual |

- Salvedades: probé ~12 configuraciones y miré los dos exámenes (mismo generador) para elegir; la mejora es **monótona en a y consistente en ambos exámenes**, lo que la hace creíble, pero no es una cifra limpia. Necesita un pool de consultas reales sin etiqueta para ser honesta (en despliegue se puede usar el histórico de alertas). Costo: una multiplicación de matriz.

### H6. Sobre las decisiones de diseño (lo que pude probar y lo que no)
- Modelo base vs afinado en el mismo examen (`a5_out.txt`): sin afinar 26/46/72, MRR 0.329 (operador) y 23/41/70, 0.306 (alertas); afinado 57/78/99, 0.583 y 31/64/90, 0.412. El afinamiento de consulta sí hace mucho.
- Prior de clase: pensé que las 120 técnicas retenidas (nunca positivas, solo negativas en el softmax) podrían estar suprimidas. Sumar un bono oráculo a las técnicas sin datos da solo +1 a +4 aciertos en top-10 (0.583→0.602-0.604 con a=-0.02/-0.01): efecto pequeño. No hay supresión fuerte.
- Texto del documento (`data/chunks_attack.jsonl`): solo nombre + descripción oficial (mediana 200 tokens). No lleva procedimientos, herramientas, plataformas ni estrategia de detección, que es justo el vocabulario de un operador ("exclusión del antivirus", "llavero", "Word"). No lo pude probar sin reentrenar la consulta (los vectores de consulta están alineados con los documentos viejos).
- No verifiqué (sin experimentos baratos que no requieran entrenar): escala 30, repetición ×2, mezcla inglés/español, tamaño 0.6B, enmascarado de familias. Lo que digo sobre ellos es opinión (sección d).

## (c) Análisis de errores del top-10 (21 fallos), clasificación propia

Reproduce: `.venv/bin/python -I revision_externa/a2_errors.py miss` y `... top1`. Clasificación hecha por mí leyendo la consulta y el top-5; es juicio, no medida.

**A. Estructura de ATT&CK: otra respuesta igual de válida, o la familia ya está en el top-10 (9 casos)**
- T1499 (idx 62, 63): "miles de conexiones y el equipo sin responder"; el sistema pone T1499.001/.003/.002 primero; el padre baja al puesto 12 y 17. Es literalmente lo correcto.
- T1568 (92, 93): T1568.002 Domain Generation Algorithms en el puesto 2 para "dominios generados"; el padre cae al 11-12.
- T1583 (100, 101): T1583.001 Domains en el puesto 1 para "se registraron varios dominios".
- T1027.002 Software Packing (6): "alto entropía"; T1027.001, T1027 aparecen delante; rango 14.
- T1137.002 Office Test (41) y T1213.002 SharePoint (50): hermanos T1137.001/.006, T1114.002/T1039 por delante.

**B. La consulta no sostiene la etiqueta, o es demasiado vaga (6 casos)**
- T1650 Acquire Access (109): "identidad nueva inició sesión en el portal y cambió la contraseña": no dice nada de adquirir acceso comprado. El sistema devuelve T1556.007/T1136/T1078 (razonable).
- T1005 Data from Local System (4, 5): "leer documentos del perfil y comprimirlos en Temp" → T1560.001/T1560 Archive Collected Data (más razonable que T1005); la detallada no tiene señal de nada.
- T1041 (18): "subir documentos por la misma conexión del servidor externo" → T1567.004/T1048; el matiz C2-vs-alternativo no está en el texto.
- T1102.001 Dead Drop Resolver (36, 37): "consultó un perfil público... y luego se conectó a una IP privada" y la otra vaga (tampoco hay señal; el sistema devuelve T1593/T1586, razonable).

**C. Errores genuinos del modelo (6 casos)**
- T1003.002 SAM detallada (1): "tocó la base de cuentas locales"; devuelve T1078.003/T1136.001/T1087.001 (se pega a "cuentas locales"), SAM rango 27.
- T1041 detallada (19): "sesión HTTPS viva y por el mismo canal salían trozos de archivos": T1041 no aparece ni en el top-40; sale T1539/T1563/T1550.004 (se pega a "sesión").
- T1056.004 Credential API Hooking detallada (25): módulo raro en el navegador accediendo a funciones de credenciales; sale T1129/T1176.001.
- T1137.002 Office Test breve (40): "Word cargó un componente desde una ruta de usuario": rango 39. Técnica obscura.
- T1550.002 Pass the Hash detallada (77): "inicio de sesión que no requiere contraseña... no había ticket": sale T1110.001/T1078 (el modelo no asocia "tipo de inicio sin contraseña" con PtH).
- T1698 Indirect Prompt Injection detallada (119): técnica nueva en v20 (IA); sale T1700/T1588.007. Poco vocabulario en español.

**Muestra de fallos de top-1 (42 casos con la técnica en puestos 2-10)**: el patrón dominante es hermano o padre ganando (T1053 padre por T1053.005; T1561.002/T1561 por T1561.001; T1564.012 por T1679; T1588.005 por T1588.006; T1548.004 por T1548.002; T1036.001/T1587.002 por T1553.002). Hay 21 casos con la etiqueta en 2-3 y 21 en 4-10. Estos casos también muestran que algunas técnicas casi duplicadas de ATT&CK (T1564.012 File/Path Exclusions vs T1679 Selective Exclusion; T1587.002 vs T1588.003 Code Signing Certificates) se pueden resolver solo con una etiqueta de contexto que la consulta no trae.

**Estimación del techo con estas etiquetas sintéticas (juicio mío)**: si el modelo arreglara los 6 genuinos y la mitad de los 9 de estructura, saldrían ~110/120 (92 %); por familia, un sistema perfecto no pasa de ~116/120 (96.7 %) porque 4 consultas (T1650, T1005 detallada, T1102.001 x2) no sostienen ninguna técnica cercana. **Un techo realista de top-10 exacto es 88-92 %; 95 % solo con evaluación por familia/multi-etiqueta; 100 % no es alcanzable con esta definición de etiqueta.**

## (d) Cambios priorizados

| # | Cambio | Impacto esperado en top-10 | Costo | Riesgo |
|---|---|---|---|---|
| 1 | **Arreglar el examen**: aceptar como acierto cualquier técnica "equivalente" (padre/hijos/pares duplicados, p. ej. T1564.012/T1679) y reportar exacto y por familia; añadir 30-50 consultas escritas por un humano (o alertas reales del laboratorio) que **no** pasen por DeepSeek | 0 en el sistema; define la verdad. Evita seguir optimizando contra ruido | horas de humano | ninguno |
| 2 | **Corrección de hubness** (CSLS o softmax inverso, a≈0.5-1) con pool = histórico de consultas/alertas | +4 a +6 aciertos en operador, +1 a +6 en alertas; MRR +0.03 a +0.07 (medido, con las salvedades de H5) | minutos | bajo; validar el hiperparámetro en un conjunto no usado |
| 3 | **Entrenar con las 706 técnicas y evaluar con validación cruzada por técnica** (5 pliegues por familia; en el pliegue de evaluación se excluyen todas sus técnicas, igual que hoy) | puede subir en despliegue lo que hoy no se mide (técnicas con datos); en la CV da la cifra honesta | Modal A10G, ~5 corridas de ~4.5 min cada una (E30: 4.2 min); ≈0.45 USD estimado (E12: 0.37 USD por 19.3 min) | bajo |
| 4 | **Afinar también el lado documento** con texto enriquecido (nombre + descripción + 3-6 procedimientos + herramientas + plataforma), pérdida contrastiva bidireccional con negativos difíciles, quizá LoRA | +2 a +5 puntos esperados (opinión; no medido). Es la asimetría actual el mayor límite técnico: el vector de documento nunca se mueve hacia el vocabulario de operador | Modal A10G, 30-40 min por corrida, ≈0.6-0.8 USD (estimado, sin verificar tarifa); 3 corridas ≈2.5 USD | medio: si el documento cambia hay que reembeber y reindexar |
| 5 | **Más diversidad en los datos de operador**: ×3 generadores distintos (DeepSeek + otro LLM + humano), 6-10 consultas por técnica, algunas largas tipo log y algunas sin ruido de "no sé si es mantenimiento"; incluir técnicas de v20 | +2 a +4 (opinión; de 354 a 1172 ejemplos dio +0.043 MRR con retornos decrecientes, pero todo del mismo generador) | tokens de API de generación (no Modal) | bajo; mide siempre con el examen del punto 1 |
| 6 | **Recuperación en dos etapas con rerank LLM sobre top-30**: recall exacto@30 = 111/120 (92.5 %), por familia 115/120 | el rerank solo reordena; el techo es 111/120 exacto con top-30. La parte de top-1 y top-3 se beneficia más que top-10 | llamadas de LLM (no gratis hoy) | medio: en C el rerank de Gemini sí movió el MRR |
| 7 | **Cabeza de clasificación sobre 706 clases con jerarquía táctica→técnica→subtécnica** (predecir familia primero, luego miembro) | mejora el orden dentro de familia (top-1 exacto 57 vs 74 por familia) y el top-10 con padres; no el techo de etiqueta | medio (nuevo script) | medio; ya se descartó la jerarquía por táctica (E4/E7) |

Propuesta Modal (no ejecutada; el costo es estimación): ítems 3 y 4 de arriba, en total ≤ 3-4 USD de los ~29 disponibles. Un Qwen3-Embedding-4B con LoRA en A100 40 GB costaría aprox. 2-3 USD por corrida de ~1 h (tarifa no verificada); lo dejaría para después de los ítems 1-4. Nada de esto está lanzado.

Qué esperaría que dé el mayor salto hacia 95 %: **no un cambio de modelo sino el ítem 1 junto con 4 y 5**. Razonamiento: (i) hoy el 70 % de los fallos son de etiqueta/estructura, que ningún modelo arregla; (ii) los vectores de documento descartan el vocabulario de procedimientos y herramientas que usan los operadores; (iii) las etiquetas son de un generador que ya ve el nombre de la técnica, así que el techo de información en la consulta es bajo. Lo que podría impedirlo: etiquetas de operador sintéticas y ruidosas, técnicas nuevas v20 casi sin vocabulario en español, y que el examen sea demasiado pequeño (120 consultas, 60 técnicas: ±3 puntos de error estándar).

## (e) Qué NO vale la pena seguir probando
- Más modelos de embedding sin afinar y fusiones RRF con el modelo o el canal disperso: ya mostraron cero mejora y el cuello de botella no es el modelo (base 72 → afinado 99 en el mismo modelo).
- Traducir al inglés, normalizar con LLM, índice por comportamiento, rerankers locales: ya descartados; coincido, y no vi nada que sugiera lo contrario.
- Reentrenar con la misma receta y la misma fuente de datos esperando "otro +0.04": el retorno decrece y el examen es del mismo generador.
- Apuntar a top-10 ≈ 100 % exacto con una etiqueta: no es alcanzable (sección c).
- Optimizar a ojo sobre este examen sin separar un conjunto de validación: ya hay un par de cifras con optimismo (hiperparámetros elegidos mirando el mismo examen).

## No pude verificar
- Cuánto de 0.583 se mantiene con operadores humanos reales o con técnicas con ejemplos de operador (depende de datos que no existen).
- El efecto de la escala 30, la repetición ×2, el tamaño del modelo y la mezcla inglés/español: no hice entrenamientos (la GPU local es de 4 GB y está compartida; Modal no se tocó).
- Los números de B y C: no evalué C, y de B solo verifiqué que los IDs existen.

## Archivos
Scripts y salidas en `aegis/revision_externa/`: `a1_rank.py` (reproduce), `a2_errors.py` (errores), `a3_leak.py` (fugas y datos), `a4_misc.py` (tokens y embeddings), `a5_post.py` + `a5_out.txt` (modelo base vs afinado, hubness, CSLS), `a6_center.py` + `a6_out.txt` (centrado y softmax inverso). Los `.npy`/`.pkl` son cachés de embeddings.
