# Estructuras de datos de AEGIS (`aegis.ds`)

Entregable de la materia **Estructuras de datos**. Doce estructuras implementadas desde cero en Python, **sin** `collections`, `heapq` ni librerías de grafos (se permiten las primitivas del lenguaje: `list`, `dict`, `set`, `array`). Ninguna estructura de la tabla se importa de la biblioteca estándar. Las bases de datos guardan la información de forma persistente; **estas estructuras la procesan en memoria durante cada consulta**.

- Código: `aegis/ds/` (≈1 000 líneas). Pruebas: `tests/ds/` (**61 pruebas, 100 % de cobertura de líneas** en las 11 piezas). Benchmarks: `benchmarks/bench_ds.py` → [`docs/BENCHMARKS_DS.md`](BENCHMARKS_DS.md).
- Reproducir: `.venv/bin/python -m pytest tests/ds -q --cov=aegis.ds` y `.venv/bin/python -I benchmarks/bench_ds.py`.

## Resumen: dónde se usa y por qué esa estructura

| Estructura | Archivo | Dónde se usa en AEGIS | Operación clave y complejidad |
|---|---|---|---|
| Grafo (lista de adyacencia, dirigido y ponderado) | `graph.py` | Subgrafo de amenazas traído de Neo4j para razonar sobre la alerta | agregar arista O(1); recorrer O(V+E) |
| BFS (con la cola propia) | `graph.py` | Todo lo relacionado con una técnica a 1, 2 o 3 saltos | O(V+E) |
| DFS (con la pila propia, iterativo) | `graph.py` | Reconstruir cadenas de ataque; sin recursión | O(V+E) |
| Dijkstra (con el heap propio) | `graph.py` | Ruta de menor costo alerta → mitigación | O((V+E) log V) |
| Cola (lista enlazada) | `queue.py` | Pipeline de ingesta: findings de Wazuh en orden de llegada; BFS | encolar/desencolar O(1) |
| Pila | `stack.py` | DFS iterativo; deshacer/volver en el grafo del frontend | push/pop O(1) |
| Heap binario / cola de prioridad / top-k | `heap.py` | Priorizar alertas y quedarse con los k mejores al fusionar grafo + vectores | insertar/extraer O(log n); top-k O(n log k) |
| Tabla hash (encadenamiento) | `hashtable.py` | Buscar entidades por ID (T1566, CVE-…); base del caché | buscar/insertar O(1) promedio |
| Caché LRU (lista doble + tabla hash) | `lru.py`, `linked.py` | Respuestas recientes en memoria (primer nivel; Redis es el segundo) | get/put O(1) |
| AVL (árbol binario de búsqueda balanceado) | `avl.py` | CVEs por rango de riesgo («entre 9.0 y 10») | buscar O(log n); rango O(log n + k) |
| Trie | `trie.py` | Autocompletar técnicas, grupos y software mientras se escribe | prefijo O(m) |
| Arreglos / `Vector` | `vector.py` | Embeddings y similitud coseno | coseno O(d) |

## Decisiones de diseño que importan
- **Heap con comparador inyectado** (`before(a, b)`): un solo `BinaryHeap` sirve para mínimos, máximos, `PriorityQueue` estable (desempate por orden de llegada, resultado determinista) y `top_k` (heap acotado de tamaño k cuya raíz es el peor).
- **`top_k` es estable** y acepta iteradores (una sola pasada, O(k) de memoria). Rechaza NaN en el puntaje: un NaN rompe el orden total y produciría resultados silenciosamente erróneos.
- **Tabla hash**: capacidad potencia de 2 (el índice sale de una máscara), mezcla de bits altos (`h ^ h>>16`), redimensionado al superar carga 0.75 (O(1) amortizado), distingue «clave ausente» de «valor `None»` con un centinela, y se probó con **claves que colisionan todas** (peor caso) para verificar que sigue siendo correcta.
- **LRU**: TTL opcional con reloj inyectable (se prueba sin dormir), `on_evict`, estadísticas, y candado opcional para uso desde varios hilos (la API de FastAPI usa hilos).
- **AVL con claves repetidas**: cada nodo guarda la lista de valores de su clave (muchos CVEs comparten puntaje). Incluye `validate()` que comprueba orden BST, alturas, balance y conteo; **hay pruebas que corrompen el árbol a propósito** para comprobar que `validate()` detecta cada tipo de fallo (si respondiera siempre «bien», las demás pruebas no valdrían nada).
- **Trie con normalización** (minúsculas y sin tildes): «inyeccion» encuentra «Inyección». Resultados en orden alfabético y detención temprana al juntar `limit`.
- **Grafo sin recursión** en BFS, DFS y caminos (una cadena de 100 000 nodos no revienta la pila de Python; hay una prueba de ello). `all_paths` enumera caminos **simples** con tope de largo. Dijkstra rechaza pesos negativos y usa borrado perezoso en el heap.
- **`Vector` sobre `array('d')`** (doubles contiguos) con la norma en caché (el vector es inmutable): un coseno cuesta una pasada.

## Cómo se probó
- Cada estructura contra una **referencia independiente** con operaciones aleatorias de semilla fija: `heapq` (heap), `sorted` (top-k, con muchos empates a propósito), `dict` (tabla hash), `OrderedDict` (LRU), diccionario de listas ordenado (AVL, incluyendo todos los rangos abiertos/cerrados/sin límite), filtro lineal (trie), enumeración recursiva (caminos) y **Bellman-Ford** (Dijkstra, con pesos 0 y aristas paralelas).
- Casos borde: estructuras vacías, `IndexError`/`KeyError`/`ValueError`, claves no hasheables, NaN, vector nulo, dimensiones distintas, nodos ajenos a la lista, reutilización tras vaciar.
- Hilos: el LRU `thread_safe` se prueba con 8 hilos concurrentes.

## Resultados de los benchmarks (resumen; detalle y metodología en `BENCHMARKS_DS.md`)
Pendiente empírica log-log (≈1 lineal, ≈2 cuadrática, ≈0 constante):

| Estructura vs alternativa ingenua | Pendiente propia | Pendiente ingenua | Mayor tamaño medido |
|---|---|---|---|
| Cola vs `list.pop(0)` | 1.06 | 1.97 | n=80 000: 56 ms vs 794 ms |
| AVL (rango) vs filtro lineal | 0.03 | 0.95 | n=160 000: 165× más rápido |
| Trie vs recorrer nombres | 0.11 | 1.00 | n=80 000: 261× más rápido |
| Tabla hash vs lista de pares | 0.02 | 1.00 | n=32 000: 0.56 µs vs 451 µs |
| Dijkstra con heap vs O(V²) | 1.21 | 2.05 | V=4 000: 35× más rápido |
| LRU (carga uniforme) vs lista | 0.07 | 1.06 | capacidad 6 400: 43 ms vs 3 624 ms |
| `Vector` vs lista de floats | — | — | 4.0× menos memoria; top-10 coseno 1.8× más rápido |

**Limitaciones, dichas con franqueza** (los números completos están en `BENCHMARKS_DS.md`):
- **Contra las implementaciones en C de la biblioteca estándar no se gana en tiempo absoluto**, y no se pretende: `sorted()` (C) iguala al `top_k` propio con n grande (226 ms vs 242 ms a n=640 000, y es ~3× más rápido con n pequeño) y `heapq.nlargest` es unas 20× más rápido; `dict` es ~7 a 10× más rápido que la `HashTable` propia (0.08 µs vs 0.56 µs por búsqueda a n=32 000); `OrderedDict` es ~12 a 15× más rápido que el LRU propio. El valor del módulo es el **comportamiento asintótico y la comprensión de cada estructura**, no competir con C.
- **`top_k` contra ordenar todo en el mismo lenguaje (Python)** sí gana de forma clara (n=640 000: 242 ms vs 2 478 ms), con pendientes parecidas (≈1) porque n·log k con k=10 es casi lineal.
- **El LRU propio PIERDE contra la lista ingenua cuando la carga está muy sesgada** (pocas claves calientes, que la lista encuentra al frente): 14.9 ms vs 5.3 ms en el benchmark 2b. Su O(1) solo se nota cuando las consultas están repartidas (benchmark 2a). Es una advertencia real sobre cuándo vale la pena.
- Los benchmarks usan datos **reales de ATT&CK 20.1** donde hay (nombres para el trie; grafo de 1 764 nodos y 18 379 aristas para BFS/Dijkstra/caminos) y datos sintéticos de semilla fija para escalar el tamaño. No hay CVE reales cargados todavía, así que el AVL se midió con puntajes sintéticos.
- La similitud coseno en Python puro es O(n·d) por consulta; para producción se usa Qdrant (búsqueda vectorial indexada). `Vector` es el componente didáctico y de fusión, no el motor de búsqueda.
