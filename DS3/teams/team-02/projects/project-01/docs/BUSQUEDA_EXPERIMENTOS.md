# Búsqueda de AEGIS: experimentos, decisiones y estado

Objetivo: que, dada una alerta (en español o inglés), la técnica de ATT&CK correcta aparezca lo más arriba posible
(sobre todo en el top-3, que es lo que verá el LLM). Este documento registra **qué se probó, por qué, qué dio y qué se decidió**,
incluidos los experimentos que no funcionaron.

## 1. Protocolo de evaluación (cómo evitamos engañarnos)

| Conjunto | Contenido | Uso |
|---|---|---|
| **A** | 10 casos escritos a mano (`tests/casos_busqueda.json`) | Se vieron muchas veces. **No se usa para decidir**, solo como control. |
| **B** | 40 reglas Sigma (`tests/casos_sigma_B.json`) | Conjunto de ajuste: aquí se comparan variantes. |
| **C** | 40 reglas Sigma (`tests/casos_sigma_C_congelado.json`) | **Congelado.** Se evalúa **una sola vez**, al final, con `--final`. |

- **Por qué Sigma:** cada regla trae un título (como una alerta) y etiquetas `attack.tXXXX` puestas por la comunidad, no por nosotros.
  Así la "respuesta correcta" no la decidimos mirando los resultados. Fuente: repositorio oficial [SigmaHQ/sigma](https://github.com/SigmaHQ/sigma).
- **Selección** (`vector/construir_conjuntos.py`, semilla 7): reglas `stable`/`test` con **exactamente una** técnica etiquetada, vigente en ATT&CK 20.1,
  y a lo más una regla por técnica. De 315 técnicas candidatas se eligieron 80.
- **Métricas:** top-1, top-3, top-10 y MRR (media del inverso del puesto). Se reportan siempre n y el conjunto.
- **Límites que hay que reconocer:**
  - Sigma y ATT&CK pueden etiquetar la misma conducta con técnicas distintas (ruido en la "respuesta correcta"). Ej.: *PUA - Crassus Execution* → `T1590.001`.
  - Los títulos de Sigma son en inglés y más cortos que una alerta real de Wazuh. No sustituyen a alertas reales del laboratorio (pendiente: 15-20 casos propios).
  - Un LLM (reescritura) puede haber visto el mapeo Sigma→ATT&CK en su entrenamiento: posible contaminación en los métodos con LLM.
  - Con 40 casos, diferencias de 1 o 2 aciertos **no son concluyentes**. Se compara ganancia consistente entre A y B, no un número aislado.
  - Elegir entre varias variantes sobre B introduce un optimismo leve; por eso existe C.

## 2. Estado de la base (para reproducir)

- Colección `threat_knowledge`: 808 puntos (706 técnicas y 44 mitigaciones; 750 entidades), ATT&CK Enterprise 20.1.
- Denso: `gemini-embedding-001`, 768 dim, coseno. Disperso: tokens con palabras vacías (`vector/sparse.py`) + IDF de Qdrant.
- Fusión: RRF (`vector/fusion.py`, con heap).

## 3. Experimentos

### E0. Línea base (conjunto A, 10 casos)
Híbrido directo (denso + disperso con RRF): top-1 7/10, top-3 9/10, top-10 10/10. Caso débil: *hollowing* en español (puesto 6).

### E1. Palabras vacías en el canal disperso — ADOPTADO
- **Hipótesis:** "at", "3", "am" pesan como palabras clave y desvían la búsqueda ("PsExec was executed on a server at 3 AM" devolvía `At` y `System Time Discovery`).
- **Cambio:** lista de palabras vacías en inglés y español; los ids (`T1021.002`) y sus partes nunca se filtran. Tests: `tests/test_sparse.py`.
- **Resultado:** el caso falló → acertó (puesto 1). Evidencia en A solamente (n=1 caso relevante).

### E2. Reescritura de la alerta con Gemini — ADOPTADA SOLO EN FUSIÓN
- **Hipótesis:** Gemini convierte la alerta en términos técnicos en inglés (idioma de ATT&CK).
- **Resultado en A:** sola, top-1 sube de 7 a 8 pero el caso *hollowing* en inglés cae de 1 a 5-8 (pierde la pista "se abrió y se cerró").
  Resultados además **variables entre corridas** con temperatura 0.
- **Decisión:** nunca reemplazar la consulta original; fusionarla con RRF. Respaldo: [DMQR-RAG](https://pdf.arxiv.org/pdf/2411.13154) (reescribir a veces empeora; conservar la original).
  Fusión directa+reescrita en A: top-3 10/10, *hollowing* ES 6→2. **Falta confirmar en B** (bloqueado por cuota, ver §4).

### E3. Expansión de documentos en el canal disperso — ADOPTADA (la mejora más grande hasta ahora)
- **Hipótesis:** una alerta nombra herramientas y comportamientos ("PsExec", "svchost"), no la técnica oficial. Esos nombres solo están en las relaciones
  *software usa técnica* de ATT&CK (11 608 relaciones con la descripción de cómo se usa) y en las *estrategias de detección* (706). Añadirlos al índice cierra esa brecha.
  Es la técnica de *document expansion*; mismo espíritu que usar ejemplos de procedimiento en [TechniqueRAG](https://arxiv.org/html/2505.11988v2).
- **Por qué solo en el canal disperso:** el denso exigiría regenerar embeddings y la cuota gratuita es de 1000 peticiones/día (ver §4). El disperso se recalcula en local.
- **Banco de pruebas local** (`vector/exp_sparse.py`), replica el puntaje de Qdrant; solo canal de palabras clave:

| Variante | A top-10 | A MRR | B top-3 | B top-10 | B MRR |
|---|---|---|---|---|---|
| V0 base | 6/10 | 0.417 | 13 | 18 | 0.314 |
| V1 + stemming | 6/10 | 0.408 | 14 | 18 | 0.292 ❌ |
| V2 + BM25 (normalización de longitud) | 5/10 | 0.450 | 15 | 21 | 0.388 |
| V3 + ejemplos de procedimiento (150 pal.) | 9/10 | 0.653 | 17 | 23 | 0.377 |
| V4 + ejemplos de procedimiento (400 pal.) | 9/10 | 0.613 | 20 | 23 | 0.378 |
| V5 + estrategias de detección (150 pal.) | 6/10 | 0.425 | 17 | 22 | 0.349 |
| **V6 + procedimiento 400 + detección 150** | **9/10** | **0.606** | **20** | **23** | **0.444** |
| V7 + V6 + stemming + BM25 | 6/10 | 0.395 | 19 | 23 | 0.456 |
| V8 + V6 + BM25 | 7/10 | 0.410 | 18 | 24 | 0.426 |

- **Decisión:** V6 (la más simple de las buenas). Stemming descartado (empeora). BM25 descartado: ayuda solo, pero no suma sobre la expansión (V8 < V6 en B).
  V7 gana por 0.012 en B MRR pero empeora A: dentro del ruido y con más piezas.
- **Verificación en el sistema real** (Qdrant, solo canal disperso, tras `vector/recalcular_disperso.py`): B MRR 0.314 → **0.439**, top-10 18 → 24/40. Coincide con la simulación (0.444).
- Código: `vector/expansion.py`; tests en `tests/test_expansion.py`. La expansión solo se aplica al primer fragmento de cada técnica.

### E4. Filtro jerárquico por táctica — RECHAZADO (por ahora)
- **Hipótesis:** primero predecir la táctica y buscar dentro de ella ([TechniqueRAG jerárquico](https://arxiv.org/html/2604.14166v1)).
- **Implementación:** campo `tacticas` en el payload (del STIX, 15 tácticas; ATT&CK 20 dividió *Defense Evasion* en `stealth` y `defense-impairment`) + predicción con Gemini validada contra la lista real.
- **Resultado en A:** filtro duro: top-10 baja de 10/10 a 8/10. Gemini predijo `execution` para el *hollowing*, que es `stealth` + `privilege-escalation`: la respuesta correcta quedó excluida
  (propagación de error de la primera etapa). Como filtro suave (RRF): sin mejora (*hollowing* EN cae al puesto 5).
- **Decisión:** no usar. Reabrir con predicción de táctica por votación de los candidatos (sin LLM). El campo `tacticas` y el índice se conservan.

## 4. Restricción descubierta: cuota gratuita de embeddings

La API gratuita de Gemini permite **1000 peticiones de embedding por día** (`EmbedContentRequestsPerDayPerUserPerProjectPerModel-FreeTier`; cada texto de un lote cuenta como una).
La carga inicial usó 808. Consecuencias:
- No se pueden re-embeber los documentos con expansión en el canal denso sin gastar casi toda una cuota diaria (y la expansión multiplicaría los fragmentos).
- Las evaluaciones que requieren embeddings de consulta (180 textos para los tres conjuntos) quedaron bloqueadas hasta la renovación (≈4 h).
- Mitigación aplicada: caché en disco de todo lo de Gemini (`data/cache_*.json`), lotes de 25 con pausa, y mejoras hechas en el canal disperso (local, sin cuota).
- **Decisión D1 (2026-11-25): los embeddings pasan a ser locales; Gemini se usa solo como LLM** (reescritura, reranking y redacción de la respuesta).
  Razones: (1) sin cuota diaria; (2) los datos de alertas no salen de la máquina (relevante para un SOC y para el laboratorio aislado);
  (3) **solo se puede afinar (fine-tuning) un modelo cuyos pesos se tengan**, y los de Gemini son cerrados;
  (4) los vectores de modelos distintos no son compatibles, así que hay que re-embeber los fragmentos con el modelo elegido (gratis, en local).
  Costo aceptado: un modelo local sin entrenar puede rendir peor que Gemini; por eso el plan incluye medirlo y afinarlo (ver §5).
  Los embeddings de Gemini ya generados (808 fragmentos en el vector `denso`) quedan como referencia de comparación en el conjunto A.

## 5. Pendiente (en este orden)

1. **En curso:** medir 4 modelos locales sin entrenar (`vector/local_eval.py`: multilingual-e5-small, e5-base, bge-m3, Qwen3-Embedding-0.6B), solos y fusionados con el disperso V6.
   Resultados en `data/resultados_modelos_locales.json`. Los procesos que esperaban la cuota de Gemini se cancelaron (D1).
2. Elegir el modelo con B (no con A). Después, **fine-tuning contrastivo**: pares positivos (ejemplos de procedimiento de ATT&CK y reglas Sigma que NO estén en B ni en C)
   y negativos difíciles minados de los errores del propio modelo. Comparar antes/después en B; C una sola vez.
3. Reescritura y reranking con Gemini (solo como LLM), fusionados con RRF.
4. (antes: 3.) **Reranking con Gemini** sobre los 15-20 mejores candidatos ([patrón recuperar-y-reordenar](https://towardsdatascience.com/hybrid-search-and-re-ranking-in-production-rag)). Costo: 1 llamada de texto por alerta.
4. Reescritura múltiple con una instrucción que conserve el comportamiento ("proceso que se abre y se cierra").
5. **Una sola evaluación en C** (`python3 -I vector/experimentos.py --final`) con la configuración elegida, y reportar el resultado aunque sea peor que en B.
6. Casos reales del laboratorio Wazuh (15-20) como conjunto D.
7. Mover `fusion.py` (RRF con heap) y un caché LRU a `aegis.ds`, con benchmark contra la alternativa ingenua.

## 6. Cómo reproducir

```
python3 -I vector/construir_conjuntos.py      # conjuntos B y C (Sigma, semilla 7)
python3 -I vector/exp_sparse.py               # E3, sin cuota
python3 -I vector/recalcular_disperso.py      # aplica la expansión a Qdrant, sin cuota
python3 -I vector/experimentos.py             # A y B (necesita Gemini y cuota)
python3 -I vector/experimentos.py --final     # incluye C: una sola vez
pytest -q tests                               # 22 pruebas unitarias
```

## 7. Ronda 2: modelos locales y fine-tuning (decisión D1)

### E5. Cuatro modelos de embeddings locales, sin entrenar (denso solo / híbrido con disperso V6)
Embeddings en CPU (fragmentos de técnicas), `vector/local_eval.py`. Qwen3-Embedding se canceló (>40 min en CPU, sin resultado).

| Modelo | dim | tiempo de embeber | A MRR (híbrido) | B top-1 | B top-10 | B MRR (híbrido) |
|---|---|---|---|---|---|---|
| multilingual-e5-small | 384 | 2 min | 0.623 | 14/40 | 23 | 0.427 |
| **multilingual-e5-base** | 768 | 6,5 min | 0.720 | 17/40 | 24 | 0.481 |
| bge-m3 | 1024 | 25 min | 0.817 | 17/40 | 25 | 0.491 |

Decisión: **e5-base** para afinar (rinde casi igual que bge-m3 en B, 4× más rápido, la mitad de tamaño). Con Gemini solo hay referencia en A (híbrido: top-1 7/10, top-3 9/10).

### E6. Fine-tuning contrastivo — ADOPTADO (solo lado de la consulta)
- **Datos** (`vector/ft_datos.py`): 4 094 tripletas, 536 técnicas. Positivos: ejemplos de procedimiento de ATT&CK (máx. 6 por técnica, 2 044) y reglas Sigma de entrenamiento (2 050).
  **Se excluyeron las 80 reglas de B y C** (por id y por título normalizado). Negativos difíciles minados del modelo base (puestos 1-10), sin la técnica correcta ni su familia (T1055/T1055.012).
  Límite conocido: otras reglas Sigma de la *misma técnica* de B/C sí están en entrenamiento (refleja el despliegue real, pero facilita B y C).
- **Intento 1, modelo completo (descartado):** 81 s/paso en CPU → ~3 h por época. Abortado.
- **Intento 2, solo el codificador de consultas** (`vector/ft_consulta.py`): los embeddings de las 706 técnicas quedan FIJOS (los del modelo base), cada consulta se compara contra
  TODAS las técnicas (softmax de 706 clases, escala 50) y las de su misma familia salen del denominador. Ventaja: no hay que re-embeber documentos ni tocar Qdrant. Menos capacidad que afinar ambos lados.
- **GPU** (GTX 1650, 4 GB): al principio instalé PyTorch solo-CPU para ahorrar disco; fue un error de planificación (el costo real era el tiempo). Con CUDA: **1,3 min por época contra 25,8 min en CPU (~20×)**.
  Para caber en 4 GB: matriz de palabras congelada (192M de 278M parámetros) y gradiente acumulado en micro-lotes de 16 (exacto, porque no hay negativos dentro del lote).
- **Curva** (MRR en B / A, solo denso): antes 0.444 / 0.700 → época 1: 0.539 / 0.558 → 2: 0.549 / 0.683 → **3: 0.557 / 0.633 (guardada)** → 4: 0.545 / 0.637. Se estanca tras la época 2; la 4 empieza a sobreajustar.
- **Resultado en el sistema híbrido** (modelo afinado + disperso V6, RRF):

| | A top-1 | A top-3 | A top-10 | A MRR | B top-1 | B top-3 | B top-10 | B MRR |
|---|---|---|---|---|---|---|---|---|
| e5-base sin entrenar | 6/10 | 8 | 9 | 0.720 | 17/40 | 20 | 24 | 0.481 |
| **e5-base afinado** | **8/10** | **10** | **10** | **0.900** | **22/40** | 23 | 26 | **0.570** |

- **Salvedades:** la época y el modelo base se eligieron mirando B, así que B es algo optimista; **C sigue sin tocar**. A no es independiente (se miró muchas veces).
  Observación: en B el híbrido sube el top-1 (20→22) pero baja el top-10 (28→26) frente al denso solo; la fusión (k, pesos) está sin ajustar.
  Un caso sigue empeorando con el afinado: ver el análisis por caso en la conversación (hollowing/PsExec en inglés).

### Incidente: disco al 100 %
Mientras se entrenaba el disco principal llegó al 100 % (queda constancia: el modelo guardado puede corromperse si falla la escritura). Se pausó el entrenamiento, se borraron cachés de modelos no usados
(XTTS-v2, bge-m3, Qwen3, e5-small; ~7,6 GB) y se movieron las VMs de la prueba técnica al disco `sdd` (800 GB).

### E7. Afinar la fusión y la jerarquía con el modelo afinado (solo A y B)
| Estrategia (B exacto: top-1 / top-3 / top-10 / MRR) | Resultado |
|---|---|
| denso afinado solo | 20 / 24 / 28 / 0.557 |
| híbrido k=60 | 22 / 23 / 26 / 0.570 |
| **híbrido k=20** (y k=10 igual) | 22 / 23 / 28 / 0.576 (A: 9/10, MRR 0.950) |
| híbrido, denso ×2 o ×1.5 | peor (0.555 / 0.568) |
| híbrido + jerarquía por **votación** de tácticas | peor (top-3 22, MRR 0.564) |
- **Decisión:** k=20 (mejora pequeña, pero consistente en A y B). **Jerarquía por votación: rechazada** (segunda vez que no aporta; la primera fue el filtro duro, E4).
- **Diagnóstico de los 17 fallos de B fuera del top-3** (el hallazgo más útil de la ronda): muchos son **etiquetas discutibles de Sigma**, no fallos del sistema
  (*ScreenSaver Registry Key Set* etiquetado `T1218.011` cuando `T1546.002 Screensaver` es evidentemente correcto; *Set-Acl* etiquetado con el padre `T1222` y el sistema devuelve `T1222.001`).
  Otros son **nombres de herramientas que ATT&CK no describe** (SOAPHound, Doas, Crassus, BOINC): requieren conocimiento externo (LLM).
- **Métrica adicional "por familia"** (`T1222` ≈ `T1222.001`), declarada como secundaria; no sustituye a la exacta.

### E8. Reescritura con LLM y reranking con LLM (Gemini solo como LLM)
- **Error de medición corregido:** una primera lectura contaba aciertos hasta el puesto 40 como "top-10" (inflaba top-10 y MRR). Todas las cifras de abajo se miden sobre los 10 primeros.
- Fusión de 4 listas (original + reescrita, denso + disperso): B top-3 sube (23→24) y top-10 (28→30), pero **top-1 baja (22→19)**: intercambia precisión por cobertura.
- **Reranking con LLM** (`vector/rerank.py`) sobre los 12 mejores candidatos de la fusión. Seguridad: la alerta se pasa como dato no confiable y **solo se aceptan ids de la lista de candidatos**;
  los no mencionados se anexan en su orden (nunca se pierden candidatos).

| Pipeline | A: top-1 / top-3 / MRR | B exacto: top-1 / top-3 / top-10 / MRR | B por familia: top-1 / top-3 / top-10 / MRR |
|---|---|---|---|
| directa (k=20) | 9/10, 10, 0.950 | 22 / 23 / 28 / 0.576 | 24 / 26 / 31 / 0.642 |
| fusión 4 listas | 9/10, 10, 0.950 | 19 / 24 / 30 / 0.557 | 23 / 28 / 33 / 0.650 |
| **fusión 4 listas + rerank LLM (12)** | 9/10, 9, 0.925 | 21 / **26** / **31** / **0.603** | 24 / **29** / 33 / **0.675** |

- **Lectura:** el reranking convierte la cobertura que aporta la reescritura en mejor orden: +3 casos en top-3 y top-10 en B frente a la directa, a costa de 1 caso en top-1 y 1 caso en top-3 de A.
  Las diferencias son de 1 a 3 casos sobre 40: **consistentes pero dentro del ruido**; no se afirma una mejora estadísticamente probada.
- **Techo:** por familia, el top-3 es 29/40 (72 %) y el exacto 26/40 (65 %). Una parte de los fallos restantes son etiquetas ambiguas, así que "acertar siempre" no es alcanzable con estas etiquetas.
- **Costo:** 2 llamadas de LLM por alerta (reescritura + rerank). Las respuestas se cachean.

### E9. Más datos de entrenamiento (v3) — RECHAZADO
Se amplió el entrenamiento a 11 338 ejemplos (ATT&CK hasta 15 por técnica + ejemplos de grupos + tests de Atomic Red Team, MIT; mismas exclusiones de A/B/C), 639 técnicas.
Denso solo en B: MRR 0.557 → 0.578. **Híbrido: empeora** (B top-1 22→20, MRR 0.570→0.545; A denso MRR 0.633→0.525). Se queda **v2**.
Hipótesis sin verificar: los textos de Atomic y de grupos se parecen menos a una alerta que los de Sigma. Nota: la pérdida de entrenamiento sigue bajando (2.56→1.03) sin mejora en B desde la época 1 (sobreajuste).
Aclaración: los modelos v2/v3 usan softmax sobre las 706 técnicas (negativos difíciles implícitos); la columna `negative` de los datos solo se usó en el intento de fine-tuning completo, abandonado por lentitud.

### E10. Reranker local `bge-reranker-v2-m3` sin afinar — NO AYUDA
Cross-encoder en GPU (fp16), sobre los 12 mejores candidatos, solo A y B (exacto: top-1 / top-3 / top-10 / MRR):
| Pipeline | A | B |
|---|---|---|
| fusión directa | 9/10, 10, 10, 0.950 | 22 / 23 / 28 / 0.576 |
| + reranker solo | 7/10, 9, 10, 0.808 | 17 / 25 / 27 / 0.522 |
| + reranker fusionado con el orden original | 9/10, 10, 10, 0.933 | 18 / 23 / 28 / 0.528 |
| 4 listas + reranker fusionado | 9/10, 10, 10, 0.950 | 18 / 26 / 30 / 0.553 |
| *(ref.) 4 listas + rerank con Gemini* | 9/10, 9, 10, 0.925 | 21 / 26 / 31 / 0.603 |
Lectura: un reranker genérico sin afinar empeora el puesto 1; Gemini (que conoce herramientas como SOAPHound o Doas) rinde mejor. Los trabajos que reportan grandes mejoras con reranking
([Oracle, ACL 2025 Industry](https://arxiv.org/html/2505.18366v1)) afinan el reranker con negativos difíciles; esa vía (con LoRA o un reranker más pequeño por los 4 GB de GPU) queda pendiente.
**Decisión provisional:** Gemini como reranker. Pendiente: alertas sintéticas en español (Gemini como LLM) para medir el caso real.

### E11. Reranker local afinado con LoRA, prueba pequeña (300 grupos, 1 época, 63 min en GTX 1650)
`colab/entrenar_reranker.py` (grupos de 1 correcta + 7 negativas semi-difíciles, puestos 3-20 del modelo base, sin la familia de la correcta; entropía cruzada por grupo; LoRA r=16 sobre bge-reranker-v2-m3).
Solo el 7 % de los datos. Evaluado con `colab/eval_reranker.py` (A y B; C intacto). Exacto: top-1 / top-3 / top-10 / MRR.
| Pipeline | A | B | B por familia (top-3) |
|---|---|---|---|
| fusión directa (sin reranker) | 9/10, 10, 10, 0.950 | 22 / 23 / 28 / 0.576 | 26 |
| directa + reranker **sin afinar** (E10) | 7/10, 9, 10, 0.808 | 17 / 25 / 27 / 0.522 | 26 |
| directa + reranker **afinado (300 grupos)** solo | 7/10, 10, 10, 0.817 | 21 / 24 / 27 / 0.573 | 27 |
| 4 listas + reranker afinado fusionado | 8/10, 10, 10, 0.900 | 19 / 25 / 30 / 0.569 | **30** |
| *(ref.) 4 listas + rerank con Gemini* | 9/10, 9, 10, 0.925 | 21 / 26 / 31 / **0.603** | 29 |
Lectura: con solo 300 grupos el reranker pasa de claramente malo (MRR 0.522) a **igualar al recuperador** (0.573 frente a 0.576): aprende, pero **todavía no lo supera ni alcanza a Gemini**.
Es una señal a favor de afinar con todos los datos (13× más), no una prueba: una sola corrida, 40 casos de B, y la pérdida de entrenamiento fue ruidosa (0.75-1.8 entre pasos).
Argumento adicional a favor de un reranker local: no enviar alertas a un tercero (relevante para un SOC), aunque la precisión de Gemini hoy sea mayor.
Velocidad medida: 0,08 grupos/s en GTX 1650 (~14 h por época completa); la corrida completa requiere una GPU mayor (Modal pide método de pago; Colab no).

### E12. Reranker afinado con LoRA, datos completos (4094 grupos, 1 época, A10G en Modal, 19.3 min, ~0.37 USD) — NO MEJORA
Mismo script y evaluación que E11 (`colab/eval_reranker.py data/ft/rr-modal`; A y B; C intacto). Salida completa en `data/rr_modal_eval.txt`. Exacto: top-1 / top-3 / top-10 / MRR.
| Pipeline | A | B | B por familia (MRR) |
|---|---|---|---|
| fusión directa (sin reranker) | 9/10, 10, 10, 0.950 | 22 / 23 / 28 / 0.576 | 0.642 |
| directa + reranker solo | 7/10, 8, 10, 0.766 | 18 / 22 / 27 / 0.518 | 0.585 |
| 4 listas + reranker fusionado | 8/10, 9, 10, 0.864 | 20 / 25 / 31 / 0.587 | 0.651 |
| *(ref.) 4 listas + rerank con Gemini* | 9/10, 9, 10, 0.925 | 21 / 26 / 31 / 0.603 | — |
Lectura: con 13× más datos el reranker **no supera** al recuperador ni a Gemini; el reranker solo es peor que la fusión directa (B 0.518 vs 0.576) y incluso peor que el de 300 grupos en A. La mejor combinación (4 listas + fusionado, B 0.587) queda dentro del ruido frente a la fusión sola (0.576). Una sola corrida y 40 casos: no es prueba definitiva, pero **no justifica** el reranker local. Posibles causas (sin verificar): etiquetas ruidosas de Sigma, negativos mal elegidos, 1 época.
**Decisión:** se mantiene Gemini como reranker; el reranker local queda descartado salvo que cambien los datos.

### E13. Conocimiento de herramientas desde reglas Sigma de entrenamiento (canal disperso) — NO AYUDA
`vector/exp_sigma.py` (CPU). Se añadió al texto disperso de cada técnica el título (y descripción) de las reglas Sigma que la etiquetan. Anti-fuga: se excluyeron 180 de 3164 reglas (archivo o id en B/C, o título con Jaccard ≥ 0.5 con un caso de B/C); 375 técnicas con texto Sigma. Solo A y B. Salida: `data/exp_sigma_E13.txt`.
| Variante | Disperso solo B (MRR) | Fusión A (MRR) | Fusión B exacto (top-1 / MRR) | B familia (MRR) |
|---|---|---|---|---|
| V6 base | 0.444 | 0.950 | 22 / 0.576 | 0.642 |
| + títulos (150) | 0.433 | 0.900 | 20 / 0.548 | 0.603 |
| + títulos (400) | 0.385 | 0.850 | 20 / 0.550 | 0.616 |
| + títulos+descripción (150) | 0.453 | 0.950 | 20 / 0.563 | 0.613 |
| + títulos+descripción (400) | 0.456 | 0.950 | 19 / 0.535 | 0.585 |
Lectura: el disperso solo sube apenas con descripciones (0.444 → 0.456) pero la **fusión empeora** en todas las variantes (B 0.576 → 0.535-0.563). Hipótesis sin verificar: el texto de reglas Sigma mete ruido genérico (palabras como "suspicious", "execution") que desplaza a las técnicas correctas. Descartado; V6 se mantiene.

### E14. Qwen3-Embedding-0.6B sin entrenar (GPU GTX 1650, fp16, solo denso) — NO SUPERA
`vector/exp_qwen3.py`; embeber los 750 fragmentos tardó 612 s (GPU máx. 1.24 GB). Solo A y B. Salida: `data/exp_qwen3_E14.txt`. Exacto: top-1 / top-3 / top-10 / MRR.
| Variante (denso solo) | A | B exacto | B familia (MRR) |
|---|---|---|---|
| con instrucción de tarea | 5/10, 7, 8, 0.608 | 16 / 21 / 26 / 0.477 | 0.570 |
| sin instrucción | 4/10, 5, 8, 0.480 | 15 / 20 / 24 / 0.443 | 0.561 |
Lectura: la instrucción ayuda (+0.034 MRR en B). Sin entrenar, Qwen3-0.6B denso (B 0.477) queda a la par de lo medido en E5 para e5-base y bge-m3 sin entrenar (híbrido, B 0.481 y 0.491; **no es comparación exacta**: aquí es solo denso), y por debajo del v2 afinado (denso solo B 0.557). No justifica por sí solo cambiar de modelo: la ventaja, si existe, vendría de afinarlo.

### E15. multilingual-e5-large-instruct sin entrenar (GPU GTX 1650, fp16, solo denso) — PEOR
`vector/exp_e5large.py`; embeber 750 fragmentos: 465 s (GPU máx. 1.16 GB). Solo A y B; C intacto. Salida: `data/exp_e5large_E15.txt`. Exacto: top-1 / top-3 / top-10 / MRR.
| Variante (denso solo) | A | B exacto | B familia (MRR) |
|---|---|---|---|
| con instrucción de tarea | 3/10, 7, 8, 0.492 | 13 / 20 / 24 / 0.422 | 0.496 |
| sin instrucción | 4/10, 7, 9, 0.562 | 14 / 18 / 22 / 0.410 | 0.519 |
Lectura: sin entrenar, el modelo más grande medido hasta ahora rinde **peor** que Qwen3-0.6B (B 0.477) y que el v2 afinado (0.557). Más tamaño no implica mejor resultado en este dominio. Descartado como candidato a afinar.

### E16. C evaluado con Qwen3-Embedding-0.6B sin entrenar (con instrucción, solo denso) — C YA VISTO
Pedido explícito de Miguel (2026-11-26), **antes** de conectar el pipeline y del examen final. `vector/exp_C_qwen3.py`, salida en `data/exp_C_qwen3_E16.txt`. Reutiliza los vectores de documentos de E14. Exacto: top-1 / top-3 / top-10 / MRR.
| Conjunto | Exacto | Familia (MRR) |
|---|---|---|
| C (40 casos), Qwen3-0.6B con instrucción | 15 / 18 / 26 / 0.433 | 0.471 |
| *(ref., mismo modelo)* B | 16 / 21 / 26 / 0.477 | 0.570 |
Lectura: C rinde parecido a B (0.433 vs 0.477 en MRR exacto), sin señal de que sean conjuntos de dificultad muy distinta. Solo se midió este modelo y solo en denso; **no hay línea base v2 en C**.
**Consecuencia para el protocolo:** C ya no es un examen intacto. Cualquier decisión de modelo o pipeline que se tome mirando este número queda contaminada; el examen final con el pipeline completo debe reportarse indicando que C fue visto en E16.

### E17. Qwen3-Embedding-0.6B afinado solo en el lado consulta (A10G, 3 épocas, 2.1 min) — NO SUPERA AL v2
`colab/modal_consulta_qwen3.py` + `colab/entrenar_consulta_qwen3.py`: mismo método que v2 (softmax sobre 706 técnicas con documentos fijos, familia enmascarada), mismos 4094 ejemplos, instrucción de tarea, bf16, lr 1e-5, escala 30 (**primera suposición, sin ajustar**), matriz de palabras congelada (440M parámetros entrenables, GPU máx. 7.2 GB). Pérdida de entrenamiento 3.3 → ~2.2. Checkpoints evaluados en local (`vector/eval_qwen3q.py`, salida `data/exp_qwen3q_E17.txt`); solo A y B; C intacto. Exacto: top-1 / top-3 / top-10 / MRR.
| Checkpoint | A denso | B denso | B fusión (RRF k=20 + disperso V6) | B familia (fusión) | A fusión |
|---|---|---|---|---|---|
| Qwen3-0.6B sin afinar | 5/10, 0.608 | 16 / 0.477 | 16 / 0.499 | 0.580 | 7/10, 0.767 |
| afinado ep1 | 5/10, 0.567 | 17 / 0.486 | 19 / 0.525 | 0.612 | 7/10, 0.783 |
| afinado ep2 | 5/10, 0.567 | 16 / 0.475 | 19 / 0.527 | 0.615 | 6/10, 0.717 |
| afinado ep3 | 5/10, 0.567 | 16 / 0.477 | 19 / 0.527 | 0.615 | 6/10, 0.717 |
| *(ref.)* v2 e5-base afinado | 9/10, 0.950 (fusión) | — / 0.557 | 22 / 0.576 | 0.642 | 9/10, 0.950 |
Lectura: el afinado casi no mueve el denso en B (0.477 → 0.475-0.486) y la fusión sube de 0.499 a 0.527, pero **sigue por debajo del v2** (0.576), y A empeora en la fusión. La pérdida de entrenamiento baja sin que B mejore (mismo patrón de sobreajuste que v3). Con una sola corrida, hiperparámetros sin ajustar y 40 casos, esto no prueba que Qwen3 no pueda mejorar, pero **no justifica cambiar de modelo**. Costo: ~0.1 USD. Advertencia: probar más hiperparámetros contra B (40 casos) sería ajustar al conjunto de evaluación.

### E18. Auditoría de etiquetas de B (métrica cruda vs auditada)
Criterio y desviaciones en `docs/CRITERIO_AUDITORIA_B.md`. Juez: Gemini `gemini-3.5-flash-lite` (temp 0) viendo solo título/descripción/logsource/detección de cada regla (sin tags, referencias, etiqueta ni salida del sistema). Adjudicación hecha por Claude por delegación de Miguel, sin mirar la salida del sistema; archivo `tests/auditoria_B.json` congelado antes de medir. Solo B; A y C intactos. Salida: `data/auditoria_B_metricas.txt`. Exacto: top-1 / top-3 / top-10 / MRR.
| Pipeline | CRUDA (Sigma) | AUDITADA | AUDITADA sin 2 ambiguos |
|---|---|---|---|
| fusión directa (v2 + disperso V6) | 22/40, 23, 28, 0.576 | 26/40, 28, 33, **0.692** | 26/38, 27, 32, 0.716 |
| 4 listas (con reescritura Gemini) | 19/40, 24, 30, 0.557 | 23/40, 29, 36, 0.682 | 23/38, 28, 35, 0.705 |
Hechos: el juez solo coincide exactamente con la etiqueta de Sigma en 22 de 40 casos (hasta una familia/alternativa en más), es decir, **la etiqueta de Sigma por sí sola es una referencia ruidosa**. Solo 9 casos ganaron etiquetas extra por el juez (regla 5); 2 quedaron ambiguos.
Lectura: la métrica auditada sube a ~0.69-0.72, **sigue lejos de 0.900**. La auditada es más generosa por construcción (acepta más etiquetas), así que es un techo de lo que se puede decir de B, no una mejora del sistema. Limitaciones: el juez es un modelo ligero sin verificar, la adjudicación no la hizo un experto humano y los fallos se habían visto antes de escribir el criterio. Se reporta siempre junto a la cruda.

### E19. Consulta más rica en B: título + descripción (+ cadenas de la detección) — MEJORA
`vector/exp_rico.py` (CPU), salida `data/exp_rico_E19.txt`. La consulta pasa de solo el título a título + descripción de la regla (+ hasta 60 palabras de valores de `detection`). **Sin** tags, referencias ni ids. Fusión RRF k=20 de denso v2 + disperso V6. Solo B; C intacto. Exacto: top-1 / top-3 / top-10 / MRR. Se probaron 6 variantes y se reportan todas.
| Denso \| disperso | CRUDA | AUDITADA |
|---|---|---|
| título \| título (base) | 22/40, 23, 28, 0.576 | 26/40, 28, 33, 0.692 |
| título \| t+desc | 21/40, 24, 29, 0.578 | 25/40, 30, 36, 0.714 |
| título \| t+desc+det | 21/40, 25, 29, 0.581 | 26/40, 31, 36, 0.727 |
| **t+desc \| t+desc** | 23/40, 26, 30, **0.629** | 29/40, 33, 37, **0.791** |
| t+desc \| t+desc+det | 22/40, 27, 31, 0.629 | 28/40, 34, 37, 0.784 |
| t+desc+det \| t+desc+det | 22/40, 27, 30, 0.625 | 28/40, 34, 37, 0.779 |
Lectura: la descripción ayuda en ambos canales (+0.05 cruda, +0.10 auditada frente a solo título). Agregar cadenas de la detección no suma más. Cautelas: se eligió la mejor de 6 variantes mirando B (40 casos), así que parte de la ganancia puede ser selección; el v2 ya se había elegido (época) con B; una alerta real debe traer descripción/campos para que esto aplique.

### E20. Fusión de modelos densos (v2 + Qwen3-0.6B) con consulta título+descripción
`vector/exp_fusion_modelos.py`, salida `data/exp_fusion_modelos_E20.txt`. RRF k=20 con disperso V6. Solo B; C intacto. Exacto: top-1 / top-3 / top-10 / MRR.
| Fusión | CRUDA | AUDITADA |
|---|---|---|
| v2 + disperso (E19) | 23/40, 26, 30, 0.629 | 29/40, 33, 37, 0.791 |
| Qwen3 base + disperso | 23/40, 26, 29, 0.617 | 28/40, 31, 36, 0.748 |
| v2 + Qwen3 base + disperso | 23/40, 25, 33, 0.630 | 28/40, 33, 37, 0.762 |
| Qwen3 afinado ep1 + disperso | 23/40, 27, 31, 0.627 | 29/40, 33, 37, 0.785 |
| **v2 + Qwen3 afinado ep1 + disperso** | 23/40, 26, 33, **0.641** | 29/40, 34, 37, **0.798** |
Lectura: sumar el Qwen3 afinado al v2 da +0.012 cruda y +0.007 auditada; **dentro del ruido** (1 caso). Con Qwen3 base la fusión empeora. No es una mejora demostrada.

### E21. Rerank Gemini (top-12) sobre la fusión de E20 — mejora en la auditada, con circularidad
`vector/exp_rerank_rico.py`, salida `data/exp_rerank_rico_E21.txt`. Solo B; C intacto.
| Pipeline (consulta título+desc) | CRUDA | AUDITADA |
|---|---|---|
| fusión v2 + Qwen3 ep1 + disperso | 23/40, 26, 33, 0.641 | 29/40, 33→34, 37, 0.798 |
| + rerank Gemini solo | 22/40, 28, 33, 0.644 | 31/40, 37, 38, **0.847** |
| + rerank Gemini fusionado con orden original | 22/40, 29, 33, 0.639 | 29/40, 35, 38, 0.812 |
**Circularidad (hallazgo propio):** la etiqueta auditada incluye técnicas propuestas por un juez Gemini (`flash-lite`), y el reranker es también Gemini (`flash-lite`). Los top-1 que aciertan *solo* por una etiqueta del juez pasan de 3/40 (fusión) a 6/40 (rerank). Sin esas etiquetas, el rerank no mejora (la cruda queda en 0.644 vs 0.641; top-1 22 vs 23). **No se puede afirmar que 0.847 sea una mejora independiente del sistema**: parte es acuerdo entre dos usos del mismo modelo. Además: se eligieron variantes mirando B (varias decenas de comparaciones sobre 40 casos).

### E22. EXAMEN FINAL en C (una sola corrida)
Configuración fijada de antemano en `vector/exp_C_final.py` (el script se niega a repetirse; salida `data/exp_C_final_E22.txt`): consulta = título + descripción; RRF k=20 de [denso v2 e5-base afinado, denso Qwen3-0.6B afinado ep1 con instrucción, disperso V6]; variante B = A + rerank Gemini (`flash-lite`) top-12 «solo». Etiquetas auditadas de C (`tests/auditoria_C.json`, sha256 `752cffdb1768e67ba104e92dc1f705df4f1ef7b5185932c35d08bc5d1611dd83`) generadas y **congeladas antes** de medir, con el mismo juez y criterio que B pero con ambiguos marcados mecánicamente por el juez (3 de 40), sin adjudicación manual; 16 casos ganaron etiquetas extra del juez (en B fueron 9). Exacto: top-1 / top-3 / top-10 / MRR.
| Pipeline | CRUDA | AUDITADA | AUDITADA sin 3 ambiguos |
|---|---|---|---|
| A: fusión v2 + Qwen3 ep1 + disperso | 17/40, 24, 32, 0.540 | 23/40, 31, 37, 0.694 | 23/37, 31, 36, 0.746 |
| **B: A + rerank Gemini top-12** | 23/40, 31, 31, **0.658** | 32/40, 37, 37, **0.854** | 31/37, 36, 36, 0.896 |
Lectura: en C la fusión sola rinde menos que en B (cruda 0.540 vs 0.641), y el rerank de Gemini aporta mucho (cruda +0.118 MRR, top-1 17 → 23), **también en la métrica cruda**, que no depende del juez, así que esta mejora no es la circularidad de E21. La auditada de C (0.854) es generosa por construcción y comparte juez/modelo con el reranker; la cifra más defendible es la cruda, **0.658**. Meta de 0.900: no se alcanza en cruda (0.658) ni en auditada con todos los casos (0.854); solo roza 0.896 «sin ambiguos», que no debe presentarse como cifra principal.
Salvedades: C ya había sido visto una vez (E16, Qwen3 sin entrenar, solo denso); el pipeline se diseñó mirando B (E19-E21), no C; 40 casos → una diferencia de 1-3 casos es ruido; el reranker depende de la API de Gemini (envía el texto de la alerta a un tercero).

### E23. Rerank con otros modelos Gemini / más candidatos (exploratorio, solo B) — INCOMPLETO
`vector/exp_rerank_modelos.py`, salida `data/exp_rerank_modelos_E23.txt`. Misma fusión de E20, consulta título+descripción. Solo B (C ya se usó; no se vuelve a mirar).
| Reranker | CRUDA | AUDITADA |
|---|---|---|
| sin rerank | 23/40, 26, 33, 0.641 | 29/40, 34, 37, 0.798 |
| `gemini-3.5-flash-lite` top-12 | 23/40, 28, 33, 0.650 | 32/40, 38, 38, 0.858 |
| `gemini-3.5-flash-lite` top-20 | 23/40, 28, 33, 0.652 | 32/40, 38, 38, 0.858 |
Lectura: pasar de 12 a 20 candidatos **no cambia nada** (0.650 → 0.652 cruda). La corrida se cortó con `TimeoutError` (lectura de 60 s) al llamar a `gemini-3.5-flash`; **no se midieron** `gemini-3.5-flash`, `gemini-3.8-flash` ni `gemini-3.1-pro-preview`. Pendiente solo si se quiere insistir: subir el timeout de `vector/gemini_http.py` y reintentar. Nota: en B la mejora del rerank con `flash-lite` es pequeña en cruda (+0.01); la mejora grande se vio en C (E22).

### E24. Pipeline sobre 120 alertas sintéticas EN ESPAÑOL (DeepSeek) — rinde MUY POR DEBAJO que en inglés
Conjunto: `tests/espanol/alertas_deepseek.json` (60 técnicas elegidas al azar con semilla 11, 1 alerta corta + 1 larga cada una, generadas por DeepSeek con el prompt `tests/espanol/prompt_deepseek.md`; validado el formato y sin IDs/nombres filtrados). **Etiqueta = técnica con la que se generó; NO validada por un experto** (pendiente revisión de una muestra por Miguel), así que el techo puede ser menor, como con Sigma. Ningún componente se ajustó con este conjunto. Scripts `vector/exp_espanol.py` y `vector/exp_espanol_diag.py`; salidas `data/exp_espanol_E24_local.txt`, `data/exp_espanol_E24b.txt`. Exacto: top-1 / top-3 / top-10 / MRR (120 alertas).
| Pipeline / canal | EXACTO | Por familia |
|---|---|---|
| disperso solo | 3/120, 12, 27, 0.077 | 8/120, 24, 44, 0.152 |
| v2 denso solo | 20/120, 37, 66, 0.263 | 30/120, 60, 84, 0.398 |
| Qwen3 ep1 denso solo | 27/120, 49, 78, **0.346** | 47/120, 70, 96, **0.519** |
| v2 + disperso | 17/120, 35, 56, 0.234 | 28/120, 47, 80, 0.350 |
| v2 + Qwen3 ep1 + disperso (config de E22) | 22/120, 50, 74, 0.323 | 35/120, 74, 96, 0.469 |
Por tipo (fusión v2 + Qwen3 + disperso, exacto MRR): corta 0.361, larga 0.286.
Lectura: en español el pipeline cae de ~0.54-0.64 (inglés, cruda) a ~0.32. Causas medidas: (1) el **disperso es casi inútil** (0.077): ATT&CK está en inglés y los términos en español no coinciden; (2) el **v2 (e5) afinado solo con consultas en inglés** rinde bastante peor que Qwen3 (0.263 vs 0.346); (3) **sumar el disperso empeora** a Qwen3 solo (0.346 → 0.323). Qwen3-0.6B es el canal más robusto en español.
**No medido (cuota):** variantes con reescritura a inglés de Gemini y con rerank de Gemini; la API devolvió 429 (límite diario de 500 solicitudes del plan gratuito para `gemini-3.5-flash-lite`, reinicia en ~12 h). Quedan en `vector/exp_espanol.py` (sin la variable `SIN_GEMINI`); las respuestas ya hechas están en caché.

### E25. Entrenar con inglés + español (traducción automática) y fusionar modelos — NO MEJORA EL ESPAÑOL
Datos: los 4094 ejemplos de entrenamiento traducidos con `Helsinki-NLP/opus-mt-en-es` (local, 728 s; `vector/traducir_train.py`, salida `data/ft/train_es.jsonl`; hay errores de traducción, p. ej. "Find" → "búsqueda") y mezclados con los originales (`train_mix.jsonl`, 8188 filas). Las 120 alertas de DeepSeek NO se usaron para entrenar. Qwen3-0.6B afinado en Modal (A10G, 3 épocas, 4.4 min, receta idéntica a E17); e5-base afinado en local (4 épocas, 11.6 min, época elegida por B inglés). Evaluación `vector/exp_es_modelos.py`, salida `data/exp_es_modelos_E25.txt`. Exacto: top-1 / top-3 / top-10 / MRR.
| Modelo / fusión | Español exacto (MRR) | Español familia | B inglés exacto (MRR, título) |
|---|---|---|---|
| Qwen3 solo inglés (ep1) | 0.346 | 0.519 | 0.486 |
| Qwen3 inglés+español ep1 / ep2 / ep3 | 0.348 / 0.351 / 0.345 | 0.523 / 0.541 / 0.541 | 0.470 / 0.485 / 0.486 |
| Sopa de pesos (EN ep1 + EN+ES, alpha 0.5) | 0.348 | 0.513 | 0.490 |
| e5 v2 (solo inglés) | 0.263 | 0.398 | 0.557 |
| e5 inglés+español | **0.239** | 0.393 | 0.562 |
| Fusión Qwen3 EN+ES + e5 EN+ES | 0.293 | 0.480 | 0.534 |
| Fusión Qwen3 EN+ES + e5 EN+ES + Qwen3 EN | 0.341 | 0.521 | 0.505 |
| Fusión sopa Qwen3 + e5 EN+ES | 0.316 | 0.498 | 0.525 |
| Fusión Qwen3 EN+ES + e5 EN+ES + disperso | 0.302 | 0.440 | 0.572 |
Lectura: **entrenar con títulos traducidos NO mejora el español** (Qwen3 0.346 → 0.345-0.351, dentro del ruido; e5 incluso baja 0.263 → 0.239). Ninguna fusión supera a Qwen3 solo inglés (0.346). La sopa de pesos queda igual. Hipótesis (sin verificar): el cuello de botella no es el idioma sino el formato: las alertas de prueba son telemetría larga (host, ruta, IP) y el entrenamiento son títulos y frases de ATT&CK; además las etiquetas sintéticas no están validadas. Un paso que extraiga el comportamiento de la alerta (como la reescritura de Gemini) es la palanca probable, pendiente por la cuota agotada.

### E26. Modelos entrenados SOLO en español (traducción automática), fusión y enrutamiento por idioma — SIN GANANCIA REAL
Mismos 4094 ejemplos traducidos (`train_solo_es.jsonl`), misma receta que E17 (Qwen3-0.6B en Modal A10G; e5-base en local, 6.1 min, mejor época por B). Evaluación `vector/exp_es_solo.py`, salida `data/exp_es_solo_E26.txt`. Examen: 120 alertas en español (DeepSeek) y B en inglés (título). C intacto. Exacto: top-1 / top-3 / top-10 / MRR.
| Modelo / fusión | Español exacto (MRR) | Español familia | B inglés exacto (MRR) |
|---|---|---|---|
| Qwen3 solo inglés (ep1) | 0.346 | 0.519 | 0.486 |
| **Qwen3 solo español ep1** (época elegida por B) | **0.366** | 0.536 | 0.490 |
| e5 v2 solo inglés | 0.263 | 0.398 | 0.557 |
| e5 solo español | 0.254 | 0.420 | 0.529 |
| Fusión Qwen3 EN + Qwen3 solo-ES | 0.355 | 0.529 | 0.499 |
| Fusión e5 v2 + e5 solo-ES | 0.262 | 0.420 | 0.539 |
| Fusión de los 4 | 0.314 | 0.498 | 0.523 |
| Enrutado por idioma (ES→Qwen3 solo-ES, EN→Qwen3 EN) | 0.366 | 0.536 | 0.486 |
Lectura: Qwen3 solo-español sube 0.346 → 0.366 en español (+0.02, 2-3 casos de 120: **dentro del ruido**) sin perder en inglés. El e5 solo-español no mejora (0.263 → 0.254). Ninguna fusión supera al mejor modelo individual. El enrutado por idioma equivale a usar Qwen3 solo-ES para español. Conclusión: entrenar con títulos traducidos automáticamente **no mueve el español de forma medible**; el cuello de botella parece ser el formato de la alerta (telemetría larga) y/o las etiquetas sintéticas, no el idioma. Pendiente: reescritura/extracción de comportamiento de la alerta (necesita Gemini o un LLM local) y revisión humana de una muestra de etiquetas.

### E27. Índice por COMPORTAMIENTO (un vector por ejemplo de procedimiento de ATT&CK) y consultas escritas por el operador — EL ÍNDICE NO AYUDA; LAS CONSULTAS DEL OPERADOR SÍ RINDEN MEJOR
`vector/exp_comportamiento.py`; salida `data/exp_comportamiento_E27.txt`. 11 540 frases de comportamiento (ejemplos de procedimiento de malware/herramientas, sin el nombre), 497 de 706 técnicas con alguna (209 técnicas sin ejemplos); vectores con Qwen3-0.6B base (caché `data/emb_local/comportamiento_qwen3base.npy`); puntaje por técnica = máximo o media de los 3 mejores. Tres conjuntos: 120 alertas sintéticas de telemetría (E24), **120 consultas de operador** (DeepSeek, 60 técnicas distintas a E24; `tests/espanol/consultas_operador.json`, formato validado, etiquetas NO revisadas por un experto) y B con título+descripción. C intacto. Exacto: top-1 / top-3 / top-10 / MRR.
| Variante (modelo de consulta + índice) | Alertas ES (MRR) | **Operador ES (MRR)** | Operador familia | B título+desc |
|---|---|---|---|---|
| Qwen3 base, vector de técnica | 0.306 | 0.329 | 0.497 | 0.608 |
| Qwen3 base, solo comportamiento (máx) | 0.162 | 0.175 | 0.277 | 0.463 |
| Qwen3 base, fusión técnica + comportamiento | 0.230 | 0.273 | 0.396 | 0.545 |
| Qwen3 ep1 afinado, vector de técnica | 0.346 | **0.454** (41/120 top-1) | **0.566** | 0.606 |
| Qwen3 ep1 afinado, solo comportamiento (máx) | 0.169 | 0.225 | 0.352 | 0.483 |
| Qwen3 ep1 afinado, fusión técnica + comportamiento | 0.263 | 0.316 | 0.480 | 0.555 |
(la variante con instrucción de "comportamiento" rinde peor que la de técnica en todos los casos.)
Lectura: (1) **el índice por comportamiento empeora** en todos los conjuntos; al fusionarlo con el vector de técnica baja el MRR (operador 0.454 → 0.316). Hipótesis (sin verificar): las frases de procedimiento son muy genéricas ("puede ejecutar comandos", "recolecta credenciales") y se parecen a decenas de técnicas, mientras que 209 técnicas no tienen ejemplos. (2) **Con consultas escritas como un operador, el Qwen3 afinado ya rinde 0.454 exacto / 0.566 por familia**, claramente mejor que con telemetría larga (0.346 / 0.519) o con las alertas en general. Es el escenario de uso que describió Miguel, y no hizo falta el índice nuevo. Cautela: etiquetas sintéticas sin validar, 120 consultas de 60 técnicas, una sola corrida.

### E29. Piloto: entrenar con consultas de operador (3 lotes, 354 consultas de 177 técnicas) — MEJORA CLARA EN EL ESTILO DE USO REAL
Datos: los 4094 ejemplos en inglés + 354 consultas de operador (DeepSeek, `tests/espanol/entrenamiento/lote_01..03.json`) repetidas ×3 = 5156 ejemplos (`train_op3.jsonl`). **Anti-fuga:** el script verifica que ninguna de las 120 técnicas de evaluación (alertas ES + consultas del operador) esté en los datos de entrenamiento. Qwen3-0.6B, solo lado consulta, Modal A10G, 3 épocas, 3.2 min, receta idéntica a E17 (sin ajustar); época final = ep3, declarada de antemano. `vector/exp_op_piloto.py`, salida `data/exp_op_piloto_E29.txt`. Solo denso. C intacto. Exacto: top-1 / top-3 / top-10 / MRR.
| Checkpoint | Operador exacto | Operador familia | breve / detallada | Alertas ES (E24) | B inglés (título+desc) |
|---|---|---|---|---|---|
| Qwen3 ep1 (antes) | 41/120, 65, 85, 0.454 | 0.566 | 0.502 / 0.406 | 0.346 | 0.606 |
| + operador ep1 | 50/120, 71, 94, 0.533 | 0.656 | 0.569 / 0.496 | 0.399 | 0.594 |
| + operador ep2 | 52/120, 72, 96, 0.543 | 0.667 | 0.579 / 0.507 | 0.407 | 0.577 |
| **+ operador ep3 (final)** | **51/120, 72, 96, 0.540** | **0.670** | 0.571 / 0.508 | 0.411 | 0.590 |
Lectura: con solo 354 consultas el MRR de las consultas del operador sube **0.454 → 0.540** (top-1 41 → 51 de 120; por familia 0.566 → 0.670), y también mejora en las alertas de telemetría (0.346 → 0.411), que no se usaron para entrenar; B en inglés baja apenas (0.606 → 0.590, dentro del ruido). Es la mayor mejora medida en el español, y viene de **acercar el estilo de entrenamiento al de uso**. **Cautelas importantes:** (1) entrenamiento y examen salen del mismo generador (DeepSeek) con el mismo estilo de prompt: parte de la mejora puede ser aprender cómo escribe DeepSeek, no cómo escribe un operador real; la mejora en las alertas (otro prompt) y que las técnicas del examen estén excluidas la atenúan, pero no la eliminan; (2) etiquetas sintéticas sin revisión humana; (3) una sola corrida. Siguiente paso recomendado: generar los 7 lotes restantes y, sobre todo, tener un examen escrito por una persona (consultas de Miguel).

### E30. Entrenar con los 10 lotes de consultas de operador (1172 consultas, 586 técnicas) — MEJORA MAYOR, CON RENDIMIENTOS DECRECIENTES
Datos: 4094 ejemplos en inglés + 1172 consultas de operador (DeepSeek, `tests/espanol/entrenamiento/lote_01..10.json`) repetidas ×2 = 6438 ejemplos (`train_op10.jsonl`). Anti-fuga verificada por el script (ninguna técnica de las 120 de examen en el entrenamiento). Qwen3-0.6B solo lado consulta, Modal A10G, 3 épocas, 4.2 min, receta idéntica a E17/E29; época final = ep3 declarada de antemano. `vector/exp_op_piloto.py`, salida `data/exp_op10_E30.txt`. Solo denso. C intacto. Exacto: top-1 / top-3 / top-10 / MRR.
| Checkpoint | Operador exacto | Operador familia | breve / detallada | Alertas ES | B inglés |
|---|---|---|---|---|---|
| Qwen3 ep1 (base de partida) | 41/120, 65, 85, 0.454 | 0.566 | 0.502 / 0.406 | 0.346 | 0.606 |
| piloto 3 lotes (E29, ep3) | 51/120, 72, 96, 0.540 | 0.670 | 0.571 / 0.508 | 0.411 | 0.590 |
| 10 lotes ep1 | 52/120, 73, 99, 0.553 | 0.690 | 0.591 / 0.514 | 0.432 | 0.593 |
| 10 lotes ep2 | 56/120, 78, 100, 0.580 | 0.710 | 0.603 / 0.558 | 0.412 | 0.585 |
| **10 lotes ep3 (final)** | **57/120, 78, 99, 0.583** | **0.714** | 0.603 / 0.563 | 0.412 | 0.593 |
Lectura: de 354 a 1172 consultas (×3.3 de datos) el MRR del operador sube 0.540 → 0.583 (+0.043); desde el inicio, 0.454 → 0.583 (top-1 41 → 57 de 120; por familia 0.566 → 0.714). La mejora decrece con más datos. En las alertas de telemetría (no entrenadas) llega a 0.432 con ep1 y baja a 0.412 con ep3: sutil sobreajuste al estilo de operador. B en inglés se mantiene (0.593 vs 0.606, dentro del ruido). **Cautelas:** examen y entrenamiento vienen del mismo generador (DeepSeek, mismo estilo de prompt), así que parte de la mejora puede ser familiaridad con ese estilo; etiquetas sintéticas sin validar por un experto; una corrida por configuración. Pendiente: probar normalización de entrada (prompt del normalizador) y entrenar la versión final con datos normalizados si ayuda.

### E31. ¿Ayuda normalizar la entrada con un LLM? (prompt `docs/PROMPT_NORMALIZADOR.md`, aplicado por DeepSeek a las 120 alertas de telemetría) — NO AYUDA DE FORMA CLARA
`vector/exp_normalizador.py`, salida `data/exp_normalizador_E31.txt`; entrada normalizada en `tests/espanol/normalizador/alertas_normalizadas.json` (0 fugas de etiqueta; mediana 21 palabras frente a 10/38 de la cruda). Solo denso, Qwen3, 120 alertas de telemetría. C intacto. Exacto: top-1 / top-3 / top-10 / MRR.
| Modelo / entrada | Exacto | Familia | corta / larga (MRR exacto) |
|---|---|---|---|
| Qwen3 ep1, cruda | 27/120, 49, 78, 0.346 | 0.519 | 0.373 / 0.319 |
| Qwen3 ep1, normalizada | 24/120, 45, 78, 0.325 | 0.508 | 0.343 / 0.306 |
| Qwen3 op10 ep3, cruda | 31/120, 64, 90, 0.412 | 0.575 | 0.431 / 0.393 |
| Qwen3 op10 ep3, normalizada | 32/120, 58, 89, 0.406 | 0.601 | 0.422 / 0.390 |
Lectura: normalizar **no mejora el acierto exacto** (0.412 → 0.406; con el modelo antiguo baja, 0.346 → 0.325) y sube solo ligeramente por familia (0.575 → 0.601, dentro del ruido). La brecha entre telemetría (0.41) y consultas de operador (0.58) **no se explica por el formato de la entrada**; hipótesis sin verificar: las alertas de telemetría sintéticas son menos distintivas o tienen etiquetas más discutibles. **Decisión:** no se entrena la versión final con datos normalizados; el normalizador queda como paso opcional de conveniencia (no como mejora de precisión demostrada). Para decidir lo contrario haría falta medir con un modelo ligero local y con entradas reales de operadores.

### E32. Traducir la consulta al inglés y usar el pipeline en inglés — NO SUPERA AL MODELO EN ESPAÑOL (op10)
`vector/exp_traducir_consulta.py`; traductor local `Helsinki-NLP/opus-mt-es-en` (`tests/espanol/traducidas_en.json`), salida `data/exp_traducir_E32.txt`. 120 consultas de operador y 120 alertas de telemetría. C intacto, sin Gemini. Exacto: top-1 / top-3 / top-10 / MRR.
| Variante | Operador exacto | Operador familia | Alertas exacto |
|---|---|---|---|
| **ES directo: Qwen3 op10 (actual)** | **57/120, 78, 99, 0.583** | 0.714 | 0.412 |
| EN traducido: Qwen3 op10 | 53/120, 74, 97, 0.551 | 0.668 | 0.426 |
| EN traducido: Qwen3 ep1 (el de B y C) | 40/120, 68, 84, 0.458 | 0.594 | 0.373 |
| EN traducido: v2 e5 denso | 0.371 | 0.482 | 0.279 |
| EN traducido: disperso V6 solo | 0.252 | 0.378 | 0.159 |
| EN traducido: pipeline B/C (v2 + Qwen3 ep1 + disperso) | 0.466 | 0.577 | 0.341 |
| EN traducido: v2 + Qwen3 op10 + disperso | 0.494 | 0.605 | 0.357 |
| ES + EN: Qwen3 op10 (ES) + op10 (EN traducido) | 0.584 | 0.716 | 0.433 |
| Fusión completa ES + EN + v2 + disperso | 0.530 | 0.640 | 0.374 |
Lectura: **traducir no ayuda**: la consulta en español con el modelo final (0.583) rinde igual o mejor que cualquier variante con traducción (la mejor, 0.551 con op10); el pipeline de B/C con la consulta traducida da 0.466, igual que antes de entrenar con español (0.458). Fusionar español + traducción no suma (0.584). Aclaración sobre las cifras "altas" del pipeline en inglés (E22: C 0.658 cruda con rerank): venían de **otro conjunto** (reglas Sigma reales en inglés, título + descripción, B y C) y con rerank de Gemini; no son comparables con estos conjuntos sintéticos. A igualdad de formato, el modelo final en español (0.583 operador) está al nivel del pipeline en inglés sobre B sin rerank (0.606 / 0.576-0.64 según variante).

### CORRECCIÓN (2026-11-26, tras la revisión externa `docs/REVISION_EXTERNA.md`)
En E29 y E30 (y en el resto de entradas en español) se afirmó que «ninguna de las 120 técnicas de evaluación está en los datos de entrenamiento». **Eso solo es cierto para las consultas de operador (los 10 lotes)**; el script solo verificaba esas. Los 4094 ejemplos en inglés (`data/ft/train.jsonl`, parte de todos los entrenamientos) contienen **371 ejemplos de 52 de las 60 técnicas del examen del operador** (y 350 de 52 de las 60 del examen de alertas), verificado el 2026-11-26. No hay fuga de texto (solape máximo de trigramas 0.35 entre consultas de examen y entrenamiento), pero sí exposición de técnica. Las cifras de E17, E24-E30 siguen siendo las medidas; lo que cambia es su interpretación: el examen no mide generalización a técnicas totalmente desconocidas para el modelo.

### E33. Revisión externa en frío (agente independiente) — resumen; detalle y evidencia en `docs/REVISION_EXTERNA.md`
- La evaluación **está bien hecha**: se reproduce 57/78/99 (top-1/3/10) en el examen del operador; agregación por entidad correcta; IDs válidos; truncamiento despreciable (3 % de documentos, 0.5 % de ejemplos).
- **El grueso de los fallos del top-10 es de etiqueta o estructura**, no del modelo: por la lectura del revisor, de 21 fallos, 9 son padre/hijo o hermanos con la familia ya en el top-10, 6 son consultas que no sostienen la etiqueta y 6 son errores genuinos. Top-10 por familia: 108/120. 8 consultas no tienen la técnica ni en el top-40.
- **Techo:** top-10 exacto realista 88-92 %, por familia ~95 %; «cercano a 100 %» con etiqueta única no es alcanzable.
- **Hubness** (T1059, T1543, T1189 absorben el top-10): la corrección CSLS / softmax inverso, sin reentrenar, sube el top-10 del operador de 99 a 103-105 (MRR 0.583 → 0.61) y el de alertas de 90 a 95-96 (MRR 0.412 → 0.48). Cifra optimista: ~12 configuraciones probadas mirando los mismos exámenes.
- **Mismo generador y mismo molde** (DeepSeek, mismo estilo de prompt) en entrenamiento y examen: se desconoce cuánto se mantiene con operadores reales.
- El documento de cada técnica es solo nombre + descripción oficial (sin procedimientos, herramientas ni detección): el vocabulario de un operador no está en el lado documento.
- No seguir probando: modelos sin afinar, RRF, traducción, normalización con LLM, índice por comportamiento, rerankers locales.
- No verificado por el revisor (requieren reentrenar): escala 30, repetición ×2, mezcla inglés/español, tamaño 0.6B, enmascarado de familias.

### E34. Corrección de hubness (CSLS) sin reentrenar — MEJORA MODESTA Y MEDIDA SIN OPTIMISMO
`vector/exp_hubness.py`, salida `data/exp_hubness_E34.txt`. Modelo op10 ep3; pool de sesgo = las 1172 consultas de entrenamiento de operador; puntaje = coseno − a·r_d (r_d = media de los k mejores cosenos del documento con el pool). **Parámetros elegidos en un examen y medidos en el otro**. Métricas sobre top-10: exacto, padre/hijo equivalentes (la etiqueta, su padre o sus hijos), familia.
| | top-10 exacto | padre/hijo | familia | MRR |
|---|---|---|---|---|
| Operador sin corrección | 82.5 % | 88.3 % | 90.0 % | 0.583 |
| Operador con CSLS (k=10, a=0.75 elegido en alertas) | **85.8 %** | **90.8 %** | **93.3 %** | 0.618 |
| Alertas sin corrección | 75.0 % | 84.2 % | 86.7 % | 0.412 |
| Alertas con CSLS (k=20, a=1.0 elegido en operador) | 79.2 % | 86.7 % | 88.3 % | 0.468 |
Lectura: +3.3 puntos de top-10 exacto en operador y +4.2 en alertas, con parámetros no elegidos en el mismo examen. Costo: una multiplicación de matriz.

### E35. Lado documento ENRIQUECIDO (nombre + descripción + tácticas + plataformas + 5 ejemplos de procedimiento + 1 analítico de detección; `vector/construir_docs_enriquecidos.py`) — MEJORA MODESTA EN OPERADOR, NULA EN ALERTAS
Los documentos se embeben con Qwen3 base (Modal) y la consulta se reentrena contra ellos (mismos datos y receta que E30; `colab/entrenar_consulta_qwen3.py --docs docs_enr.json`, 3.8 min). `vector/exp_enriquecidos.py`, salida `data/exp_enriquecidos_E35.txt`. Mismo protocolo de CSLS cruzado que E34. C intacto.
| Variante | Operador top-10 exacto / padre-hijo / familia / MRR | Alertas top-10 exacto / MRR |
|---|---|---|
| Actual (docs = descripción oficial), sin corrección | 82.5 / 88.3 / 90.0 / 0.583 | 75.0 / 0.412 |
| Actual + CSLS | 85.8 / 90.8 / 93.3 / 0.618 | 79.2 / 0.468 |
| Enriquecido ep3, sin corrección | 85.8 / 89.2 / 90.8 / 0.618 | 74.2 / 0.374 |
| Enriquecido ep3 + CSLS | **87.5** / 90.8 / 92.5 / 0.589 | 75.0 / 0.446 |
Lectura: enriquecer los documentos sube el top-10 exacto del operador de 82.5 a 85.8 sin corrección (+3.3), pero **no mejora las alertas de telemetría** (top-10 74.2 vs 75.0; MRR 0.374 vs 0.412) y combinado con CSLS no supera al modelo actual con CSLS en padre/hijo ni familia. Efecto pequeño y desigual; no justifica por sí solo rehacer el pipeline.

### E36. Qwen3-Embedding-4B afinado con LoRA (lado consulta, documentos enriquecidos) — SALTO GRANDE EN LOS EXÁMENES SINTÉTICOS
`colab/entrenar_consulta_lora.py` + `colab/modal_lora.py`; Modal A10G, LoRA r=64 (132M parámetros entrenables), 2 épocas, 15.3 min, mismos datos que E30 (4094 EN + 1172 consultas de operador ×2), documentos enriquecidos embebidos con el 4B base (2560 dim), receta sin ajustar. Pérdida de entrenamiento final 0.636 (frente a ~1.7 del 0.6B). Evaluación `vector/exp_lora.py` (consultas embebidas con la función `embeber` en Modal; documentos locales), salida `data/exp_lora_E36.txt`; mismo protocolo CSLS cruzado. C intacto.
| | Operador top-10 exacto / padre-hijo / familia / top-1 / MRR | Alertas top-10 exacto / MRR |
|---|---|---|
| 0.6B op10 (actual, sin corrección) | 82.5 / 88.3 / 90.0 / 47.5 / 0.583 | 75.0 / 0.412 |
| 0.6B enriquecido + CSLS | 87.5 / 90.8 / 92.5 / 46.7 / 0.589 | 75.0 / 0.446 |
| **4B LoRA, sin corrección** | **90.0 / 94.2 / 95.0 / 57.5 / 0.688** | **89.2 / 0.538** |
| **4B LoRA + CSLS (k=5, a=0.75, elegido en alertas)** | **93.3 / 96.7 / 97.5 / 71.7 / 0.799** | — |
| 4B LoRA + CSLS (k=5, a=1.0, elegido en operador) | — | 87.5 / 0.627 (top-1 49.2) |
Lectura: el 4B sube el top-10 exacto del operador a **90.0 %** sin corrección y a **93.3 %** con CSLS (padre/hijo 96.7 %, familia 97.5 %), y el de alertas de 75 % a 89.2 %. La pérdida de entrenamiento mucho más baja puede significar más capacidad útil o más sobreajuste al estilo del generador (DeepSeek): **no se puede separar con estos exámenes**, todos sintéticos y del mismo generador. Pendiente: examen humano externo (TRAM, E37) y validación cruzada por técnica.

### E38. ¿En qué puesto sale la correcta? Margen para un evaluador sobre el top-10; precisión frente a cobertura con el margen del buscador
`vector/analisis_rango.py` (salida `data/analisis_rango_E38.txt`) y `vector/exp_reranker0.py` (`data/exp_reranker0_E38.txt`; Qwen3-Reranker-4B zero-shot en Modal, `colab/modal_reranker.py`; formato del prompt reproducido de memoria de su ficha, sin verificar contra ella). Buscador 4B LoRA con documentos enriquecidos, sin corrección de hubness.
- **Puesto de la correcta (operador, n=120):** 1.º 69 (57.5 %) · 2.º 17 · 3.º 7 (acumulado 77.5 %) · 4-5.º 6 · 6-10.º 9 (acumulado 90.0 %) · 11-30.º 9 · >30 3. Alertas: 1.º 42 (35.0 %) · 2.º 26 · 3.º 16 (70.0 %) · 4-5.º 11 · 6-10.º 12 (89.2 %) · 11-30.º 7 · >30 6.
- **Techo de un evaluador perfecto sobre el top-10:** top-1 de 57.5 % a 90.0 % (+32.5 puntos; ~11 de ellos son confusiones dentro de la misma familia: top-1 padre/hijo 64.2 %, misma familia 68.3 %); en alertas de 35.0 % a 89.2 %.
- **Reranker generico zero-shot NO ayuda:** operador top-1 57.5 % → 55.0 %, MRR 0.688 → 0.676; alertas 35.0 % → 33.3 %, MRR 0.538 → 0.537. Coincide con E10 (un reranker generico sin afinar no supera a un buscador ya afinado). El resultado depende de que el formato del prompt sea correcto (no verificado).
- **Precision-vs-cobertura con el margen (1.er − 2.º puntaje) del propio buscador, operador:** cobertura 100 % → top-1 correcto 57.5 %; 75 % → 64.4 %; 50 % → 78.3 %; 35 % → 88.1 %; 25 % → 90.0 % (con la correcta en el top-3 el 93.3 %). En **alertas el margen no separa** (de 35.0 % a 46.7 % al 25 % de cobertura): la telemetría es ruidosa.
- Lectura: un evaluador entrenado (o un LLM juez) puede ganar hasta ~20 puntos de top-1 en teoría, pero un reranker genérico no lo logra; la vía barata que sí funciona hoy es **responder por niveles de confianza** (selección por margen). Cuota de Gemini agotada (429, reinicio en ~6.6 h al momento de medir), por eso no se probó juez LLM hoy.

### E37. Examen EXTERNO y humano: TRAM2 (CTID/MITRE, Apache-2.0 verificado en el LICENSE del repositorio) — 4498 frases de informes CTI reales, 48 técnicas, IDs válidos en v20.1
`vector/exp_tram.py` / `vector/exp_tram_lora.py`; salidas `data/exp_tram_E37.txt` y `data/exp_tram_E37b.txt`. Fuente: `data/externo/tram_repo/data/tram2-data/single_label.json` (5089 filas → 4772 únicas → quitadas 168 por ID inexistente en v20.1 y 106 por solape de 5-gramas ≥ 0.5 con entrenamiento o ejemplos de procedimiento de ATT&CK). Texto de informes en inglés, tercera persona (no consultas de operador), solo las 48-50 técnicas más frecuentes. Búsqueda sobre las 706 técnicas. IC al 95 % por bootstrap sobre frases (optimistas: las frases de un mismo informe están correlacionadas). C intacto.
| Modelo | Top-1 | Top-3 | Top-10 (IC 95 %) | Padre/hijo top-10 | Top-10 restringido a las 50 de TRAM |
|---|---|---|---|---|---|
| Qwen3 ep1 (antes de operador) | 42.5 % | 64.5 % | 83.6 % (82.3-84.6) | 89.3 % | 97.3 % |
| 0.6B op10 (consultas de operador) | 42.0 % | 63.1 % | 82.5 % (81.3-83.5) | 89.3 % | 97.6 % |
| 0.6B con docs enriquecidos | 46.1 % | 67.0 % | 85.7 % (84.7-86.7) | 92.0 % | 97.9 % |
| **4B LoRA con docs enriquecidos** | **52.1 %** | **75.7 %** | **89.7 %** (88.8-90.6) | **93.6 %** | **98.1 %** |
Lectura: **sobre texto humano real y etiquetado por expertos, el 4B alcanza 89.7 % de acierto en el top-10 (706 candidatos abiertos)**, es decir, la mejora se sostiene fuera del generador sintético. Las consultas de operador sintéticas (0.6B) no mejoraron este examen (83.6 → 82.5), mientras que los documentos enriquecidos (+2.1 top-10) y el modelo mayor (+4.0 más) sí. Salvedades: tarea distinta (frases de informes, no consultas); 48 técnicas de 706; en inglés; versión antigua de ATT&CK en los IDs (se filtraron los que no existen); mismo ruido de etiqueta que cualquier anotación humana.

### E39. Auditoría de etiquetas de los exámenes en español con JUECES CIEGOS independientes
Dos agentes (Claude) vieron solo la consulta/alerta y la lista de las 706 técnicas (sin etiqueta ni salida del sistema; `tests/espanol/auditoria/`). `vector/auditar_examen_es.py`, salida `data/auditoria_examenes_es_E39.txt`. Archivos congelados antes de medir: `auditoria_operador.json` sha256 `eef93f3b415d97d2…` y `auditoria_alertas.json` sha256 `15ef4ed93e0ec4b2…` (hash completo en el registro de la sesión). Reglas como E18: etiqueta original siempre aceptada; padre↔hijo; principal(es) del juez salvo T1059.* genéricas; ambiguos = marcados por el juez.
- **Acuerdo juez-etiqueta, operador (n=120):** etiqueta = principal del juez 92; misma familia 21; **no respaldada 7**; ambiguos 6. **Alertas:** 81 / 25 / **14** / 26 ambiguos.
- **Medición del 4B (docs enriquecidos, sin corrección):**
| | Operador top-10 / top-1 | Alertas top-10 / top-1 |
|---|---|---|
| CRUDA (etiqueta original) | 90.0 % / 57.5 % | 89.2 % / 35.0 % |
| AUDITADA (etiqueta + padre/hijo + principal del juez) | **96.7 % / 75.0 %** | **99.2 % / 70.8 %** |
| AUDITADA sin ambiguos | 97.4 % / 77.2 % (n=114) | 100.0 % / 74.5 % (n=94) |
| AUDITADA solo etiquetas respaldadas por el juez | 96.5 % / 73.5 % (n=113) | 99.1 % / 72.6 % (n=106) |
Lectura y cautelas: la métrica auditada es **más generosa por construcción** (acepta hijos de la etiqueta y lo que propone el juez), y el juez es otro LLM que puede compartir sesgos con los modelos de embeddings; no es una mejora del modelo, es una corrección del examen. La cifra defendible de cabecera sigue siendo la **cruda** (90.0 % operador) junto al resultado en **TRAM humano** (89.7 %), con la auditada como cota superior.

### E40. Qwen3-Embedding-8B afinado con LoRA (lado consulta, docs enriquecidos) — MEJORA EN SINTÉTICOS, SIN MEJORA EN TEXTO HUMANO
**Corrección:** la primera corrida llamada «8B» (`q-8b-enr`, 2026-11-26) entrenó en realidad el 4B (log: «con Qwen/Qwen3-Embedding-4B», 2560 dim); la variable que elige el modelo no llegaba al contenedor de Modal. Corregido en `colab/modal_lora.py` (el modelo ahora se pasa como argumento). La corrida real: A100 40 GB, 14.2 min, GPU máx. 18.8 GB, documentos de 4096 dim, mismos datos y receta que E36. Salidas `data/exp_lora_E36b_8b.txt` y `data/exp_tram_E37c_8b.txt`. C intacto.
| | Operador top-10 / top-1 / MRR | Alertas top-10 / top-1 | TRAM top-10 (IC 95 %) | TRAM top-1 |
|---|---|---|---|---|
| 4B | 90.0 % / 57.5 % / 0.688 | 89.2 % / 35.0 % | **89.7 %** (88.8-90.6) | **52.1 %** |
| **8B** | **94.2 %** / 59.2 % / 0.710 | **91.7 %** / 39.2 % | 88.4 % (87.5-89.4) | 51.3 % |
| 8B + CSLS (k=5, a=0.75, elegido en alertas) | 95.8 % / 71.7 % | — | — | — |
Lectura: el 8B sube el examen sintético (operador +4.2 puntos de top-10, alertas +2.5), pero **en el examen humano externo (TRAM) no mejora y queda ligeramente por debajo del 4B** (88.4 % vs 89.7 %; los IC están calculados sobre frases y son optimistas). Coherente con que parte de la ganancia sintética sea ajuste al estilo del generador. Con un costo de despliegue mayor (16 GB, solo por API), **no se justifica el 8B**; el 4B queda como candidato.

### CORRECCIÓN IMPORTANTE (2026-11-26, E41): las mejoras atribuidas a la corrección de hubness (CSLS) en E34, E35, E36 y E40 NO son sostenibles
Detectado por la segunda revisión externa (`docs/REVISION_EXTERNA_2.md`) y **confirmado con datos propios** (`vector/exp_4b_honesto.py`, salida `data/exp_4b_honesto_E41.txt`). Causa: el «pool de sesgo» de CSLS eran las consultas de entrenamiento de 586 técnicas, y los exámenes sintéticos (operador y alertas) usan **solo las 120 técnicas retenidas**, que no tienen consultas en el pool. CSLS penaliza a las técnicas entrenadas (cuyo propio documento ve sus consultas de entrenamiento muy cerca), lo que **favorece estructuralmente a las del examen**. Elegir los parámetros en un examen y medirlos en el otro **no corrige este sesgo**, porque ambos exámenes comparten la misma propiedad.
Evidencia (4B, docs enriquecidos; top-10 / top-1):
| Variante | Operador | Alertas |
|---|---|---|
| Sin corrección | 90.0 % / 57.5 % | 89.2 % / 35.0 % |
| CSLS k=5 a=0.75 con el pool tal cual (lo publicado antes) | 93.3 % / 71.7 % | 91.7 % / 46.7 % |
| **CSLS excluyendo las consultas propias de cada documento** | 91.7 % / 52.5 % | 82.5 % / 35.8 % |
| **CONTROL: penalización constante de 0.05 a las técnicas entrenadas, sin mirar la consulta** | **96.7 % / 70.8 %** | **94.2 % / 53.3 %** |
| TRAM (todas sus técnicas están entrenadas): sin corrección → CSLS honesto | top-10 89.7 % → **83.7 %** | |
Lectura: un castigo constante a las técnicas entrenadas, que no usa la consulta, iguala o supera al «CSLS» publicado: la mejora venía del sesgo del examen, no de corregir hubness. Sin ese sesgo, CSLS no ayuda en operador, empeora las alertas y **empeora TRAM en 6 puntos**. **Se retiran como resultados: «93.3 % / 71.7 %» (E36), «+3.3 puntos» (E34), las filas «+ CSLS» de E35 y E40, y el diseño de «niveles de confianza» queda sin respaldo transferible (el margen no transfiere de operador a alertas).** Las cifras sostenibles son las «sin corrección».
Corrección adicional sobre los IC de TRAM (E37): los IC por bootstrap de frases ignoraban que las frases de un mismo informe están correlacionadas. Con bootstrap por **informe** (149) y por **técnica** (48), el 4B da top-10 **89.7 %** [87.9-91.3] (informes) y [86.5-93.2] (técnicas); top-1 52.1 % [49.7-54.5]. Usar el intervalo por técnica (el más ancho) como cota conservadora.
Intervalos de Wilson 95 % de las cifras sintéticas del 4B sin corrección (segunda revisión): operador top-10 90.0 % [83.3-94.2], top-1 57.5 % [48.6-66.0]; alertas top-10 89.2 % [82.3-93.6], top-1 35.0 % [27.1-43.9].

### E42. Puntos de control del 4B (épocas) y efecto de añadir Splunk — SIN MEJORA; EL SOBREAJUSTE EMPIEZA EN LA ÉPOCA 3
`vector/exp_epocas.py` (función `embeber_adaptador` en `colab/modal_lora.py`), salida `data/exp_epocas_E42.txt`. TRAM partido **por informe** al azar (semilla 11): DEV 2641 frases / 74 informes (para elegir) y TEST 1857 frases / 75 informes (para reportar). Sin correcciones. «enr» = 4B con 4094 EN + 1172 operador ×2 (6438 ejemplos); «fuerte» = lo mismo + 3318 de Splunk (9756 ejemplos). Top-10 / top-1.
| Punto de control | TRAM-DEV | TRAM-TEST | Operador | Alertas |
|---|---|---|---|---|
| enr ep1 | 91.9 / 52.8 | 89.0 / 49.0 | 88.3 / 50.8 | 87.5 / 35.8 |
| enr ep2 (el modelo `final`) | 90.9 / 53.7 | 88.0 / 49.7 | 89.2 / 57.5 | 89.2 / 35.8 |
| fuerte ep1 | 91.0 / 51.2 | 88.9 / 47.2 | 90.8 / 54.2 | 88.3 / 37.5 |
| fuerte ep2 | 90.8 / 50.9 | 87.9 / 48.5 | 91.7 / 55.0 | 89.2 / 39.2 |
| fuerte ep3 | 88.1 / 50.2 | **84.9 / 46.0** | 90.0 / 54.2 | 88.3 / 39.2 |
Lectura: (1) **Añadir Splunk no mejora el examen humano** (enr ep1/ep2 vs fuerte ep1/ep2: dev 91.9/90.9 vs 91.0/90.8; test 89.0/88.0 vs 88.9/87.9); en los sintéticos sube algo el operador (+2-3 puntos de top-10) y el top-1 de alertas, pero dentro del ruido (IC de ±5 puntos con n=120). (2) **La época 3 sobreajusta**: TRAM-test baja a 84.9 % con la pérdida de entrenamiento en 0.25. (3) Entre épocas 1 y 2 hay ~1 punto de diferencia, indistinguible con estos tamaños. **Meseta en texto humano: ~88-89 % de top-10 (TRAM-test) y ~49 % de top-1.** Regla de decisión: por DEV sería «enr ep1» (91.9 %); se mantiene «enr ep2» (modelo ya fusionado, mejor top-1 en operador) por no haber diferencia distinguible; es un desempate práctico, no una mejora medida.

### E43. Ruido de etiquetas en las consultas de ENTRENAMIENTO (muestra de 150, juez ciego independiente)
Un detector barato (modelo base sin entrenar, puesto de la etiqueta) **no sirvió** para encontrar etiquetas malas: sobre el examen del operador no marcó las 7 que el juez ciego rechazó (cayeron en los puestos 1, 1, 1, 3, 4, 4 y 49) y marcó como sospechosas etiquetas correctas (mide la debilidad del modelo sin entrenar, no el error de etiqueta). Alternativa usada: juez ciego sobre 150 consultas de los lotes elegidas al azar (semilla 5; etiquetas guardadas aparte, `tests/espanol/auditoria/_lotes_muestra_etiquetas_NO_LEER.json`; resultado `juez_lotes_muestra.json`).
- Etiqueta = principal del juez: 113 (75.3 %); misma familia en principal/alternativas: 31 (20.7 %); **no respaldada: 6 (4.0 %; Wilson 95 %: 1.8-8.5 %)**; ambiguas según el juez: 27 (18 %).
- Extrapolado a las 1172 consultas: ~47 no respaldadas (rango 22-99), es decir ~0.2 % de los 26 187 ejemplos del último entrenamiento. **Efecto esperado de limpiarlas: despreciable.**
- Patrón observado en las no respaldadas: técnicas de **Desarrollo de recursos** (T1584.x Comprometer infraestructura, T1586.x, T1585.x: preparación fuera de la red de la víctima, no observable por un SOC) y confusiones T1569.001 (Launchctl) vs T1543.001 con consultas de macOS. Hipótesis: pedirle al generador que describa «lo que observa un operador» para técnicas no observables fuerza etiquetas inventadas. Sin limpiar por ahora; decisión por costo/beneficio.

### E44. Modelo entrenado con datos tipo INFORME (17 108 procedimientos de ATT&CK + TRAM-dev) — «4B reportes»
`vector/construir_reportes.py` → `colab/bundle_q/train_reportes.jsonl` (26 187 ejemplos = 4094 EN + 2344 operador + 17 108 procedimientos ATT&CK 20.1 de malware, herramientas, grupos y campañas, con 111 quitados por solape con TRAM + 2641 frases de TRAM de los 74 informes DEV). Primera versión del script con barras invertidas dobles (`\\w`): el filtro anti-fuga no filtraba y el archivo salía sin saltos de línea; **detectado antes de entrenar** (los conteos no cuadraban con E42) y corregido. 4B LoRA, A100, 1 época (819 pasos, 24.1 min), pérdida final 0.835. Evaluación `vector/exp_eval_reportes.py`, `data/exp_eval_reportes_E44.txt`. Sin correcciones.
- Sintéticos: operador top-10 92.5 % [86.4-96.0], top-1 55.8 %; alertas top-10 88.3 % [81.4-92.9], top-1 40.8 %.
- **TRAM-TEST (75 informes reservados): top-10 97.1 % [95.6-98.5], top-1 77.3 % [74.3-80.6]** (frente a 88.0 % / 49.9 % del 4B anterior). **No es comparable sin más:** parte de ese salto puede ser dominio compartido (TRAM-dev enseña el estilo y la distribución de técnicas de TRAM), y los ejemplos de ATT&CK resumen informes públicos como los de TRAM; solo 205 de 17 636 procedimientos (1.2 %) citan por URL exacta un informe de TRAM. El análisis por novedad (`vector/exp_fuga_tram.py`, E45) y el examen independiente de AnnoCTR (E46) acotan cuánto es generalización.

### E46. Examen HUMANO independiente: AnnoCTR (CC-BY-SA 4.0, solo para evaluar; ningún modelo entrenó con él)
`vector/exp_annoctr.py`, `data/exp_annoctr_E46.txt`. 3219 oraciones de informes reales con técnica anotada por humanos (138 técnicas, 112 documentos; 1 oración quitada por solape; 48 filas descartadas por ID inexistente en v20.1). Consulta = **la oración completa** que contiene el fragmento anotado; multi-etiqueta (acierto si alguna). Top-10 / top-1, IC por documento:
| Modelo | Top-10 | Top-1 |
|---|---|---|
| 4B anterior (enr) | 59.3 % [56.6-62.2] | 16.5 % [14.3-18.9] |
| 4B fuerte (+Splunk) | 55.2 % [52.1-58.4] | 16.8 % [14.4-19.2] |
| **4B reportes** | **64.1 %** [61.1-67.4] | **18.9 %** [16.5-21.3] |
Lectura: el modelo de informes **sí generaliza algo mejor a una fuente humana distinta** (+4.8 puntos de top-10 frente al 4B anterior, IC por documento sin solape), pero las cifras absolutas son bajas con esta forma de consulta. Ver E48 para el motivo.

### E48. ¿Por qué AnnoCTR sale tan bajo? Diagnóstico (modelo 4B anterior, fila a fila; `vector/exp_annoctr_diag.py`, `data/exp_annoctr_diag_E48.txt`)
Cada anotación de AnnoCTR señala un **fragmento** (un span) de la oración; mi examen usó la **oración completa**, que suele traer varias ideas y solo una corresponde a la etiqueta. Top-10 exacto según la consulta (n=3251 filas únicas; 1053 menciones explícitas CE, 2198 implícitas CI):
| Consulta | Todas | CE (explícitas) | CI (implícitas) | Padre/hijo (todas) | Top-1 (todas) |
|---|---|---|---|---|---|
| Oración completa | 59.4 % | 65.7 % | 56.4 % | 69.3 % | 16.7 % |
| **Solo el fragmento anotado** | **82.3 %** | **91.0 %** | 78.1 % | **88.6 %** | **40.6 %** |
| Ventana corta alrededor | 68.5 % | 77.1 % | 64.4 % | 77.5 % | 25.3 % |
Otros hallazgos: (1) la convención de AnnoCTR etiqueta conceptos genéricos con la técnica **padre** (p. ej. «macros», «javascript», «Malicious Excel document» → T1059), mientras el sistema devuelve la subtécnica o la técnica de ejecución del usuario; T1059 es de las más frecuentes (410) y solo acierta 33.4 % con la oración; (2) el costo de la granularidad (exacto vs padre/hijo) es de unos 9-10 puntos. **Conclusión:** la cifra de 59 % reflejaba cómo armé la consulta; con una consulta enfocada en el comportamiento (más parecida a lo que escribiría un operador) el mismo modelo da **82.3 % de top-10 (88.6 % con padre/hijo)** sobre 138 técnicas en texto humano nunca visto. Sesgo a tener en cuenta: los fragmentos son los que el anotador eligió por expresar la técnica, lo que facilita la tarea.

### E47. Vista previa: 60 consultas de operador escritas por un agente Claude (NO es examen humano; `tests/espanol/preview_agente/`, `vector/exp_preview.py`)
Top-10 / top-1: 4B enr 100 % [94.0-100] / 66.7 %; fuerte 98.3 % / 63.3 %; reportes **100 % / 70.0 %**. Las consultas de un LLM que conoce la técnica traen indicios muy claros (herramientas, comandos), así que el resultado es una cota superior inflada; se conserva como vista previa y no se usa para decidir.

### E45. TRAM-TEST: ¿cuánta novedad tiene frente al entrenamiento? (`vector/exp_fuga_tram.py`, `data/exp_fuga_tram_E45.txt`)
Similitud máxima (coseno, Qwen3-0.6B base) de cada frase de TRAM-TEST (1857, 75 informes) con cualquier ejemplo de `train_reportes.jsonl`: **mediana 0.79, p90 0.89; el vecino más cercano del entrenamiento tiene la MISMA etiqueta en el 63.2 % de las frases** (azar ≈ 2 %). Es decir, TRAM-TEST **no es nada novedoso** respecto del entrenamiento de informes: es un examen en dominio. Acierto (top-10 / top-1) por estratos de similitud, 4B anterior (enr) frente a 4B informes:
| Similitud máxima | n | enr | informes | vecino misma etiqueta |
|---|---|---|---|---|
| [0.55, 0.65) | 60 | 65.0 / 11.7 | 86.7 / 60.0 | 35.0 % |
| [0.65, 0.75) | 457 | 79.9 / 37.6 | 95.2 / 69.1 | 44.9 % |
| [0.75, 0.85) | 942 | 89.7 / 50.4 | 98.1 / 75.5 | 63.8 % |
| [0.85, 1.00] | 397 | 97.0 / 68.5 | 99.5 / 92.9 | 87.2 % |
Lectura: la ganancia del modelo de informes aparece en **todos** los estratos, incluidos los menos parecidos (n=457: +15 puntos de top-10 y +31 de top-1), de modo que no es solo memorización de casi duplicados; pero el examen sigue siendo en dominio y no sirve como cifra de generalización. **La cifra independiente es AnnoCTR (E46).**

### E49. Ensamble por promedio de puntajes: enr (operador) + reportes (informes) — NO MEJORA
`vector/exp_ensamble2.py`, `data/exp_ensamble2_E49.txt`. Top-10 / top-1, sin correcciones:
| Examen | enr | reportes | promedio 50-50 | 0.3 enr + 0.7 rep | promedio, padre/hijo top-10 |
|---|---|---|---|---|---|
| TRAM-TEST | 88.0 / 49.9 | **97.3 / 77.1** | 94.9 / 66.6 | 96.3 / 72.1 | 96.8 |
| AnnoCTR, oración | 59.4 / 16.7 | **64.3** / 19.1 | 63.5 / 18.9 | 64.4 / 18.9 | 73.5 |
| AnnoCTR, **fragmento** | 82.3 / 40.6 | **86.1** / 42.9 | 85.8 / 42.8 | 86.3 / 43.4 | **92.4** |
| Operador (sintético) | 90.0 / 57.5 | 92.5 / 54.2 | 91.7 / 58.3 | 92.5 / 56.7 | 95.8 |
| Alertas (sintético) | 89.2 / 35.0 | 88.3 / 39.2 | 88.3 / 40.0 | 88.3 / 40.0 | 94.2 |
Lectura: el modelo de informes solo es el mejor o empata en todos los exámenes independientes; promediarlo con el de operador no suma (solo mejora el top-1 del operador sintético, +4 puntos con n=120). **Un único modelo (4B informes) basta**; no hay razón para servir dos. En AnnoCTR con consulta enfocada (fragmento): 86.1 % de top-10 y 92.4 % con padre/hijo (valor del promedio; el del modelo solo no se calculó).
