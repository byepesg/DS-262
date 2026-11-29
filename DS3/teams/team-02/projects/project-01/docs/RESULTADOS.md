# Resultados medidos (y sus límites)

Todo lo de aquí se midió con scripts del repositorio (se indica cuál). **Regla general:** los datos son **sintéticos** hechos por nosotros o **perfiles reales de MITRE**; prueban que la mecánica funciona y cómo escala, **no** que funcione en un SOC real. Donde se ajustó un umbral o una regla, se hizo con un conjunto de datos y se reporta con otro distinto.

## 1. Incidentes y riesgo (`scripts/evaluar_incidentes.py`, `scripts/afinar_riesgo.py`)
Datos sucios (ataques, trabajos legítimos, pentests autorizados) con la verdad guardada aparte. Semilla 1 para ajustar, semilla 2025 para reportar.
- **El riesgo acumulado no le gana a la severidad máxima sola:** AUC 0,993 / 0,989 la severidad sola contra 0,978 / 0,967 el riesgo; precisión@k 81 / 76 % contra 56 / 38 %. Se probaron cinco variantes del factor de etapas (+8 por etapa, bono por llegar a exfiltración o impacto, ponderar por gravedad, solo el bono): **ninguna** la supera (AUC 0,957 a 0,985; precisión@k 29 a 56 %). Por eso el número de riesgo no se tocó; las etapas se muestran como **cadena** y no se suman como si fueran gravedad.
- **Fallos abiertos:** el actor recurrente (respaldo nocturno de `svc-backup`) forma un incidente de 270 eventos; las IP compartidas unen o fragmentan según se configuren. Ver [DISENO_CORRELACION.md](DISENO_CORRELACION.md).
- **Regla de prioridad del análisis** (la cadena llega a exfiltración o impacto después de acceso, credenciales o privilegios): precisión 25 a 50 % sobre **muy pocos casos** (1 o 2 ataques sintéticos llegan a esa etapa). **Sin validar**; el motivo siempre se muestra.

## 2. Memoria de incidentes parecidos (`scripts/prueba_carga_memoria.py`, `scripts/afinar_memoria.py`)
Detalle en [MEMORIA_INCIDENTES.md](MEMORIA_INCIDENTES.md). Resumen: hasta **1 millón de puntos** la consulta tarda 5 a 28 ms (mediana; ~12 ms con la caché caliente), el disco es de ~1 GB, y el vecino correcto es el primero en **94 a 97 %** (escenarios repetidos) o **59 a 63 %** (familias al azar, el caso difícil). El umbral del aviso se **calibra solo** con consultas nulas (con un umbral fijo de 0,75 las falsas alarmas suben de 0 a 15 % al crecer la memoria). Datos crudos: [resultados/](resultados/).

## 3. Filtro de intención (`scripts/evaluar_intencion.py`, `scripts/evaluar_puntaje_minimo.py`)
Detalle en [FILTRO_INTENCION.md](FILTRO_INTENCION.md). 250 consultas y alertas reales en español como positivos; 161 frases escritas a mano como negativos.
- **Descripciones reales bloqueadas por error:** 0 de 125 en la mitad de reporte (1 de 125 en la de ajuste).
- **Charla, fuera de tema y ruido:** 111 de 111 se frenan antes de gastar una búsqueda; de las 37 frases cotidianas, 24 se declaran «no es de SOC» (hay evidencia positiva) y 12 reciben un mensaje prudente.
- **Frases engañosas** («mi cuenta bancaria…», «el proceso de matrícula…»): la primera capa solo frena 4 de 50; el puntaje mínimo de la mejor técnica rechaza ~87 % de las que pasan. Quedan ~13 a 22 % que aún pasan (el costo de no perder descripciones reales).
- **«hola»:** de 1 a 2,6 s a ~3 ms.

## 4. Atribución a grupos de ATT&CK (`scripts/evaluar_atribucion.py`)
Datos reales: perfiles de técnicas de 174 grupos de MITRE ATT&CK 20.1. Se simula una cadena de k técnicas de un grupo con una fracción de ruido (técnicas que no son suyas) y se mide cuántas veces el grupo nombrado es el correcto.
- **Nombrar siempre al más parecido es un error:** con 8 técnicas y 20 % de ruido acierta **38 %**.
- Regla adoptada (solo nombra con ≥ 12 técnicas distintas, ≥ 3 etapas, cobertura ≥ 60 %, margen ≥ 15 puntos sobre el segundo grupo): con 12 técnicas y 20 % de ruido acierta **95 %** pero **solo se atreve en 23 %** de las cadenas; con 8 técnicas **nunca** nombra a nadie; con 40 % de ruido baja a 65 %. Con cadenas limpias, 100 %.
- Por eso el chat **no habla de atacantes** si no hay cadena o no lo preguntaste, y las mitigaciones genéricas (las que cubren ≥ 50 técnicas, p. ej. «User Account Management» en 123) se omiten salvo que se pidan.

## 5. Buscador de técnicas
- Evaluación y experimentos: [BUSQUEDA_EXPERIMENTOS.md](BUSQUEDA_EXPERIMENTOS.md). Cifras con su límite: 97,1 % en TRAM es **dentro del dominio de entrenamiento**; en AnnoCTR (independiente) 64 % a nivel de oración (~86 % por fragmento).
- **Con datos reales de MITRE** (`scripts/evaluar_patrones_mitre.py`): viendo 3, 5 u 8 técnicas, el perfil del grupo correcto es el primero en 66, 86 y 97 % si la consulta sale del perfil conocido, y en 38, 56 y 76 % si la memoria solo conoce el 60 % del perfil (azar: 0,8 %). Pesar por rareza (IDF) mejora 3 a 7 puntos frente a binario; un espacio latente aprendido (SVD) **no mejora**: no hace falta entrenar nada.
- **Consulta asistida** (33 casos, `scripts/evaluar_asistida.py`): top-3 de 78 % (texto libre) a 94 % (cuestionario); el top-1 casi igual (72 → 69 %). Ver [CONSULTA_ASISTIDA.md](CONSULTA_ASISTIDA.md) para los límites.
- Un relato coloquial puede no traer la técnica correcta: «ejecuté un archivo… un svchost sospechoso» deja *process hollowing* fuera del top 15; con rasgos técnicos sale primera (0,57). El cuestionario existe para eso.

## 6. Estructuras de datos propias (`tests/ds`, [BENCHMARKS_DS.md](BENCHMARKS_DS.md))
72 pruebas, 100 % de cobertura (1 047 líneas). Frente a la librería estándar **pierden** (son Python contra C), y la LRU pierde con carga sesgada (ganó el ingenuo). El AVL no tiene trabajo real hasta que haya CVE cargados. Los números y el porqué están en el documento.

## 7. Wazuh 5.0 de punta a punta (`integraciones/wazuh-docker/`)
28 líneas de `auth.log` → 27 hallazgos de Wazuh → 1 incidente en AEGIS (riesgo 77, tres etapas). Verificado con datos reales: `event.index` + `event.doc_id` resuelven al evento (5 de 5), `wazuh.agent.name` existe. Detalle y trampas en [WAZUH_DOCKER.md](WAZUH_DOCKER.md).

## 8. Grafo (`scripts/comparar_grafos.py`)
Neo4j (de Esteban) y el grafo local devuelven la **misma forma, los mismos actores y las mismas mitigaciones** en las 11 técnicas probadas; solo difiere el alcance a 2 saltos (aristas extra de Neo4j). Ver [PARA_ESTEBAN.md](PARA_ESTEBAN.md).
