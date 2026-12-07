# Resultados de las pruebas

Generado con `tests/run_tests.gd` (Godot 4.7.2-stable (official)).

## Verificaciones por estructura

| Estructura | Aprobadas | Total |
|---|---|---|
| MinHeap | 11 | 11 |
| CircularQueue | 10 | 10 |
| ComboTrie | 11 | 11 |
| DungeonGraph (grafo) | 5 | 5 |
| BFS | 9 | 9 |
| Union-Find | 4 | 4 |
| Generación procedural | 10 | 10 |
| Aparición del jefe | 5 | 5 |
| Alerta del enemigo | 2 | 2 |
| Encuentro del jefe | 3 | 3 |
| Enemigo jefe | 5 | 5 |
| SkillTree | 30 | 30 |
| SkillTree (guardado) | 7 | 7 |
| Integración | 7 | 7 |
| **Total** | **119** | **119** |

## Generación procedural (n = 8 salas, 16 combinaciones de paredes de entrada/salida, 150 semillas c/u)

| Métrica | Resultado |
|---|---|
| Generaciones probadas | 2400 |
| Éxito a la primera | 2398 (99.9 %) |
| Éxito con hasta 30 reintentos | 2400 (100.0 %) |
| Mapas con alguna violación (conexo, simétrico, celdas únicas, hojas, direcciones) | ninguno |

## Mediciones de tiempo

### MinHeap: n inserciones seguidas de n extracciones

| n | tiempo total (ms) | µs por operación | µs/op ÷ log₂(n) |
|---|---|---|---|
| 1000 | 40.5 | 20.27 | 2.034 |
| 10000 | 316.5 | 15.83 | 1.191 |
| 100000 | 4004.9 | 20.02 | 1.206 |

### CircularQueue: n encolados seguidos de n desencolados

| n | tiempo total (ms) | µs por operación |
|---|---|---|
| 1000 | 1.7 | 0.850 |
| 10000 | 17.6 | 0.878 |
| 100000 | 217.5 | 1.088 |

### DungeonGraph: generación (Kruskal + Union-Find) y BFS según el número de salas

| Salas | generación (ms) | aristas | BFS entrada→salida (µs, promedio de 20) | salas en el camino |
|---|---|---|---|---|
| 8 | 0.45 | 8 | 30.8 | 5 |
| 32 | 1.84 | 39 | 73.5 | 10 |
| 128 | 16.67 | 159 | 283.1 | 25 |
| 512 | 221.54 | 639 | 1304.7 | 46 |

### SkillTree: n habilidades (cadena de dos ramas)

| n | n inserciones (ms) | find del último (µs) | levels() (ms) |
|---|---|---|---|
| 100 | 16.1 | 136 | 0.38 |
| 500 | 312.5 | 554 | 1.59 |
| 2000 | 6000.2 | 2444 | 7.12 |
