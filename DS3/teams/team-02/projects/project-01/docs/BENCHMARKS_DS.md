# Benchmarks de `aegis.ds`

Generado por `benchmarks/bench_ds.py` (semilla fija, mejor de 3). 

### 1. Top-k (k=10): heap propio vs ordenar todo

Fusion de resultados: quedarse con los 10 mejores de n. 'Ordenar todo (Python)' es la alternativa ingenua en el mismo lenguaje; `sorted` y `heapq.nlargest` son implementaciones en C (referencia, no comparables en constante).

| n | top_k propio (ms) | ordenar todo, Python (ms) | sorted() C (ms) | heapq.nlargest C (ms) |
|---|---|---|---|---|
| 10,000 | 3.9 | 23.0 | 1.2 | 0.2 |
| 40,000 | 16.1 | 109.1 | 6.2 | 0.6 |
| 160,000 | 61.0 | 514.3 | 37.7 | 4.5 |
| 640,000 | 241.6 | 2,478.0 | 226.3 | 10.7 |

**Pendiente empirica (log-log):** top_k propio = 0.99; ordenar todo Python = 1.13; sorted C = 1.26

### 2a. Cache LRU, carga UNIFORME: lista doble + tabla hash vs lista ordenada

10,000 consultas (get; si falla, put) con claves uniformes sobre el doble de la capacidad (~50 % de aciertos): el ingenuo recorre la lista en cada operacion. `OrderedDict` (C) es la referencia.

| capacidad | LRU propio (ms) | LRU ingenuo, lista (ms) | OrderedDict C (ms) |
|---|---|---|---|
| 100 | 31.8 | 44.3 | 2.6 |
| 400 | 36.2 | 217.4 | 3.1 |
| 1,600 | 37.1 | 997.7 | 3.1 |
| 6,400 | 43.3 | 3,623.7 | 2.9 |

**Pendiente empirica (log-log):** LRU propio = 0.07; LRU ingenuo = 1.06

### 2b. Cache LRU, carga SESGADA (mucha repeticion)

Mismo experimento con claves de distribucion muy sesgada. **Aqui el ingenuo GANA** mientras la capacidad es pequena: las claves calientes viven al frente de la lista y se encuentran de inmediato; el LRU propio paga el costo fijo de la tabla hash y la lista doble. El O(1) del LRU propio solo compensa cuando la carga NO es tan favorable o la capacidad crece.

| capacidad | LRU propio (ms) | LRU ingenuo, lista (ms) | OrderedDict C (ms) |
|---|---|---|---|
| 100 | 14.9 | 5.3 | 1.3 |
| 400 | 15.0 | 5.4 | 1.3 |
| 1,600 | 15.0 | 5.4 | 1.3 |
| 6,400 | 15.3 | 5.6 | 1.3 |

**Pendiente empirica (log-log):** LRU propio = 0.01; LRU ingenuo = 0.01

### 3. Cola FIFO: lista enlazada vs list.pop(0)

Encolar n elementos y desencolarlos todos. `list.pop(0)` desplaza todo el arreglo en cada extraccion; `deque` (C) es la referencia.

| n | Queue propia (ms) | list.pop(0) (ms) | deque C (ms) |
|---|---|---|---|
| 5,000 | 3.0 | 3.4 | 0.3 |
| 10,000 | 5.8 | 12.9 | 0.7 |
| 20,000 | 12.0 | 50.5 | 1.3 |
| 40,000 | 25.5 | 200.5 | 2.8 |
| 80,000 | 55.8 | 794.2 | 4.6 |

**Pendiente empirica (log-log):** Queue propia = 1.06; list.pop(0) = 1.97

### 4. AVL: consulta por rango vs recorrido lineal

CVEs indexados por puntaje; cada consulta devuelve ~50 resultados (como 'entre 9.0 y 10'). Tiempo POR CONSULTA.

| n | AVL.range (us) | filtro lineal (us) | aceleracion |
|---|---|---|---|
| 10,000 | 35.0 | 445 | 13x |
| 40,000 | 42.2 | 1,714 | 41x |
| 160,000 | 37.6 | 6,202 | 165x |

**Pendiente empirica (log-log):** AVL.range = 0.03; filtro lineal = 0.95

### 5. Trie: autocompletar vs recorrer todos los nombres

Nombres reales de ATT&CK 20.1 (1,696: tecnicas, grupos, software) ampliados con variantes sinteticas. Prefijo de 3 a 5 letras; 10 sugerencias; tiempo POR CONSULTA.

| n nombres | Trie (us) | recorrido lineal (us) | aceleracion |
|---|---|---|---|
| 1,696 | 20.0 | 167 | 8x |
| 20,000 | 29.0 | 2,076 | 72x |
| 80,000 | 30.6 | 7,981 | 261x |

**Pendiente empirica (log-log):** Trie = 0.11; lineal = 1.00

### 6. Tabla hash: busqueda por ID

Buscar entidades por ID (T#####). Tiempo POR BUSQUEDA. `dict` (C) es la referencia; la lista de pares es la alternativa ingenua.

| n entidades | HashTable propia (us) | dict C (us) | lista de pares (us) |
|---|---|---|---|
| 2,000 | 0.53 | 0.05 | 28.0 |
| 8,000 | 0.65 | 0.06 | 109.6 |
| 32,000 | 0.56 | 0.08 | 450.6 |

**Pendiente empirica (log-log):** HashTable = 0.02; lista de pares = 1.00

### 7a. Dijkstra con heap vs version O(V^2)

Grafos aleatorios dispersos (E = 5V). Ambas dan las MISMAS distancias (comprobado en cada tamano).

| V | Dijkstra con heap (ms) | Dijkstra O(V^2) (ms) | aceleracion |
|---|---|---|---|
| 1,000 | 7.6 | 83.8 | 11.0x |
| 2,000 | 17.3 | 332.9 | 19.3x |
| 4,000 | 40.5 | 1,433.4 | 35.4x |

**Pendiente empirica (log-log):** con heap = 1.21; O(V^2) = 2.05

### 7b. Grafo REAL de ATT&CK 20.1 (1,764 nodos, 18,379 aristas, no dirigido)

| operacion | resultado | tiempo |
|---|---|---|
| BFS desde T1059.001 a 2 saltos | 834 nodos | 0.9 ms |
| BFS a 3 saltos (nodos por nivel) | {0: 1, 1: 225, 2: 608, 3: 904} | - |
| Dijkstra completo desde T1059.001 | 1,761 nodos alcanzados | 16.6 ms |
| Ruta de menor costo T1059.001 -> M1026 (mitigacion) | costo 0.50, 2 nodos: T1059.001 -> M1026 | - |
| Caminos simples T1059.001 -> M1026 (max 3 aristas, hasta 5) | 5 encontrados | - |

### 8. Vectores: `array('d')` contiguo vs lista de floats (706 vectores de 2560 dimensiones, el tamano de los embeddings de AEGIS)

| medida | Vector (array) | lista de floats |
|---|---|---|
| memoria de los 706 vectores | 14.6 MB | 57.9 MB (4.0x mas) |
| top-10 por coseno (todas las filas) | 95 ms (normas en cache, top-k con heap) | 175 ms (una pasada por fila, ordenando todo) |

Ambos dan el MISMO top-10 (comprobado). En Python puro el costo lo domina el producto punto, O(n d); para consultas de produccion se usa Qdrant (busqueda vectorial indexada), no este modulo.
