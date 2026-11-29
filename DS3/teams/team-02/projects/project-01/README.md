# AEGIS — Estructuras de datos para el grafo de conocimiento

Proyecto semestral, **Entrega 2** (Desarrollo, Integración y Evaluación
Parcial). Asignatura Estructuras de Datos, Universidad Nacional de Colombia,
semestre 2026-2. Grupo DS3, equipo 02.

**Cambio de proyecto.** La Entrega 1 de esta materia presentó un sistema
distinto (un Sistema de Priorización de Atención genérico, en Java). El
equipo decidió después unificar su proyecto de Estructuras de Datos con
el proyecto que ya desarrollaba para Bases de Datos, **AEGIS**: un
asistente de triage de alertas de ciberseguridad con GraphRAG (Qdrant +
Neo4j + un modelo de lenguaje). Este documento y este código reformulan
las Entregas 1 y 2 sobre AEGIS. El detalle de por qué y qué implica está
en la introducción de [`docs/main.pdf`](docs/main.pdf).

Esta carpeta cubre específicamente la parte de AEGIS que corresponde a
esta materia y a este integrante: las **estructuras de datos propias**
que representan y recorren, en memoria, el subgrafo de amenazas que la
API de AEGIS trae de Neo4j para una alerta dada.

## Integrantes

| Integrante | Usuario GitHub | Correo |
| --- | --- | --- |
| Johan Adrian Torres Robles | jotorresro | jotorresro@unal.edu.co |
| Esteban Mora Lopez | emoritax | emoral@unal.edu.co |
| Miguel Angel Rodriguez Bohorquez | Maracuya4263 | mrodriguezbo@unal.edu.co |

### Aportes

| Integrante | Entrega 1 (proyecto anterior, SPA) | Entrega 2 (AEGIS) |
| --- | --- | --- |
| Johan Adrian Torres Robles (jotorresro) | Coordinación; cola de prioridad por niveles; `LinkedQueue`, `LevelPriorityQueue`, `TriageSystem` y cancelación; metodología y pseudocódigo; integración en el repositorio. | *Max-heap* que fusiona y ordena por relevancia los resultados combinados de Qdrant y Neo4j; frontend de AEGIS. **Código, pruebas y análisis de complejidad aún no incorporados a este repositorio** — pendiente que los agregue antes de la sustentación. |
| Esteban Mora Lopez (emoritax) | Definición del problema, alcance y requerimientos; `LinkedStack` y `ServiceHistory`; introducción y trabajo relacionado. | Módulo `aegis_ds`: grafo dirigido y ponderado con lista de adyacencia (`src/aegis_ds/graph.py`) y las estructuras auxiliares que sus algoritmos necesitan — `DynamicArray`, `Stack`, `LinkedQueue`, `MinHeap` — con BFS, DFS y Dijkstra implementados desde cero. 27 pruebas automatizadas y benchmark de Dijkstra (heap vs. búsqueda lineal). Documento técnico reescrito para AEGIS. |
| Miguel Angel Rodriguez Bohorquez (Maracuya4263) | Menú de consola (`Main`) y pruebas (`BasicTests`); estado de la implementación, discusión y conclusiones; revisión del documento. | Base de datos vectorial (Qdrant) y entrenamiento del modelo de embeddings usado para encontrar la técnica de ATT&CK más parecida a una alerta. **Código, pruebas y análisis de complejidad aún no incorporados a este repositorio** — pendiente que los agregue antes de la sustentación. |

Todos los integrantes deben conocer el proyecto completo para la
sustentación, independientemente de la distribución de tareas.

## Descripción de este módulo

`aegis_ds` representa el subgrafo de amenazas de AEGIS (técnica, táctica,
grupo, mitigación — con los mismos IDs oficiales que usa la base de
Neo4j del proyecto, p. ej. `T1021.002`, `G0016`, `TA0008`, `M1026`) como
un grafo dirigido y ponderado, y lo recorre con algoritmos clásicos,
todos implementados desde cero (sin `collections.deque`, `heapq` ni
librerías de grafos):

| Estructura (propia) | Clase | Para qué se usa |
| --- | --- | --- |
| Arreglo dinámico | `DynamicArray` | Base de `Stack` y `MinHeap`; crece y decrece por duplicación/mitad, `O(1)` amortizado. |
| Pila sobre arreglo dinámico | `Stack` | Frontera de DFS: `apilar`/`desapilar` en `O(1)` amortizado. |
| Cola con lista enlazada | `LinkedQueue` | Frontera de BFS: `encolar`/`desencolar` en `O(1)` real. |
| Min-heap binario sobre arreglo dinámico | `MinHeap` | Frontera de Dijkstra: `insertar`/`extraer_minimo` en `O(log n)`. |
| Grafo dirigido y ponderado (lista de adyacencia) | `Graph` | `bfs`, `dfs` en `O(V+E)`; `dijkstra`, `camino_mas_corto` en `O((V+E) log V)`. |

El documento técnico está en [`docs/main.pdf`](docs/main.pdf) (fuente en
`docs/main.tex` y `docs/sections/`, compilable con pdfLaTeX en Overleaf).

## Estructura del repositorio

```
.
├── README.md
├── docs/
│   ├── main.tex, main.pdf
│   └── sections/                  01-introduccion ... 09-conclusiones
├── src/aegis_ds/                  módulo de estructuras de datos
│   ├── dynamic_array.py           arreglo dinámico propio
│   ├── stack.py                   pila sobre DynamicArray
│   ├── queue.py                   cola con lista enlazada
│   ├── heap.py                    min-heap binario sobre DynamicArray
│   └── graph.py                   grafo dirigido y ponderado; bfs, dfs, dijkstra
├── test/                          pruebas automatizadas (pytest)
│   ├── test_dynamic_array.py
│   ├── test_stack_queue.py
│   ├── test_heap.py
│   └── test_graph.py
├── bench/                         benchmark de Dijkstra
│   ├── dijkstra_naive.py          alternativa ingenua (O(V^2)), solo para comparar
│   └── benchmark_dijkstra.py
├── results/                       salida del benchmark usada en el documento
│   ├── benchmark_dijkstra.csv
│   └── benchmark_dijkstra.txt
└── aegis-neo4j/                   copia de contexto (ver su propio README):
                                   Neo4j + carga de ATT&CK, de Bases de
                                   Datos, NO evaluado en esta materia
```

## Cómo instalar y ejecutar

Requiere **Python 3.12** o superior. Sin dependencias externas para el
módulo en sí; `pytest` solo para correr las pruebas.

Desde esta carpeta (`DS3/teams/team-02/projects/project-01`):

```bash
python3 -m venv .venv
.venv/bin/pip install pytest
```

Ejemplo de uso interactivo:

```bash
.venv/bin/python -c "
from src.aegis_ds.graph import Graph
g = Graph()
g.agregar_arista('G0016', 'T1021.002')   # USES
g.agregar_arista('T1021.002', 'TA0008')  # BELONGS_TO
g.agregar_arista('T1021.002', 'M1026')   # MITIGATED_BY
print('alcanzable desde G0016:', g.bfs('G0016'))
print('camino a la mitigacion:', g.camino_mas_corto('G0016', 'M1026'))
"
```

Salida esperada:

```
alcanzable desde G0016: ['G0016', 'T1021.002', 'TA0008', 'M1026']
camino a la mitigacion: (['G0016', 'T1021.002', 'M1026'], 2.0)
```

## Pruebas

```bash
.venv/bin/python -m pytest test/ -v
```

Resultado esperado:

```
27 passed in 0.08s
```

Qué cubren: `DynamicArray` (crecimiento, reducción, rangos inválidos),
`Stack`/`LinkedQueue` (LIFO/FIFO, vacía lanza error), `MinHeap` (orden de
extracción, prioridades repetidas, 500 valores aleatorios contra
`sorted()`), y `Graph` (BFS/DFS con ciclos sin duplicar, Dijkstra con
pesos, camino inalcanzable, pesos negativos rechazados, y un escenario
que replica el patrón real de ATT&CK). Detalle en la Sección V de
`docs/main.pdf`.

## Benchmark

```bash
.venv/bin/python bench/benchmark_dijkstra.py
```

Compara `dijkstra` (con `MinHeap`) contra `dijkstra_naive` (búsqueda
lineal del mínimo) sobre grafos aleatorios de 100 a 4000 nodos. Resultado
de referencia (mediana de 3 repeticiones; máquina de desarrollo del
equipo, no aislada — los valores son indicativos de la tendencia):

| n (nodos) | Con `MinHeap` | Búsqueda lineal |
| --- | --- | --- |
| 100 | 0.98 ms | 1.19 ms |
| 500 | 7.25 ms | 28.39 ms |
| 1 000 | 16.32 ms | 121.41 ms |
| 2 000 | 57.66 ms | 664.80 ms |
| 4 000 | 92.33 ms | omitido (demasiado lento) |

Salida completa en [`results/benchmark_dijkstra.txt`](results/benchmark_dijkstra.txt).

## Estado de la implementación

- **Implementado y probado (este módulo):** `DynamicArray`, `Stack`,
  `LinkedQueue`, `MinHeap`, `Graph` con `bfs`, `dfs`, `dijkstra` y
  `camino_mas_corto`.
- **Pendiente (este módulo):** la función que construye un `Graph` a
  partir del resultado real de una consulta Cypher sobre Neo4j. La base
  de Neo4j en sí (carga de ATT&CK, constraints, consultas) es de la
  asignatura de Bases de Datos, no de esta; está incluida como contexto
  en [`aegis-neo4j/`](aegis-neo4j/) (copia de
  [emoritax/aegis](https://github.com/emoritax/aegis)), y su integración
  con el resto de la API de AEGIS.
- **Pendiente (equipo):** incorporar a este repositorio el código, las
  pruebas y el análisis de complejidad de la base vectorial / modelo
  (Miguel Ángel) y del heap de fusión / frontend (Johan), hoy solo
  descritos en la tabla de Aportes.

Detalle en las Secciones VIII y IX de `docs/main.pdf`.

## Limitaciones conocidas

- `dijkstra` solo admite pesos no negativos; con un peso negativo lanza
  `ValueError` en vez de producir un resultado incorrecto en silencio.
- El `MinHeap` usa eliminación perezosa en vez de `decrease_key`: en el
  peor caso puede acumular una entrada por arista relajada en vez de por
  nodo (no cambia la complejidad asintótica, sí el uso de memoria).
- El benchmark usa grafos aleatorios sintéticos, no un subgrafo real
  exportado de Neo4j; el tamaño real de un subgrafo de alerta de AEGIS
  todavía no se ha medido.
- `Graph` no es seguro para hilos concurrentes ni persiste datos; vive
  solo en memoria durante una consulta.

## Referencias y declaración de ayudas

- T. H. Cormen, C. E. Leiserson, R. L. Rivest y C. Stein, *Introduction to
  Algorithms*, 4th ed. MIT Press, 2022.
- M. T. Goodrich, R. Tamassia y M. H. Goldwasser, *Data Structures and
  Algorithms in Java*, 6th ed. Wiley, 2014.
- D. Edge et al., "From Local to Global: A Graph RAG Approach to
  Query-Focused Summarization," arXiv:2404.16130, 2024.
- The MITRE Corporation, "MITRE ATT&CK," <https://attack.mitre.org>.
- Neo4j, Inc., "Neo4j Documentation," <https://neo4j.com/docs/>.
- `DynamicArray`, `Stack`, `LinkedQueue`, `MinHeap` y `Graph` son
  implementación propia; no se usa `collections`, `heapq` ni librerías de
  grafos. `pytest` se usa solo para correr las pruebas, no en la lógica
  de las estructuras.
- **Declaración de ayudas:** se utilizó Claude (Anthropic), un asistente
  de inteligencia artificial, como apoyo en la implementación del código,
  las pruebas, el benchmark y la redacción del documento técnico de este
  módulo (`aegis_ds`). El integrante responsable de esta parte revisó,
  probó y comprende el código y las decisiones de diseño presentadas; las
  partes de los demás integrantes (vectorial/modelo, heap de
  fusión/frontend) no están cubiertas por esta declaración y deben
  documentarse por separado.
