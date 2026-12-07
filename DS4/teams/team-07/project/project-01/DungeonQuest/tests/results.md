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
| SkillTree | 27 | 27 |
| SkillTree (guardado) | 7 | 7 |
| Integración | 7 | 7 |
| **Total** | **101** | **101** |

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
| 1000 | 27.0 | 13.48 | 1.353 |
| 10000 | 318.1 | 15.90 | 1.197 |
| 100000 | 2814.9 | 14.07 | 0.847 |

### CircularQueue: n encolados seguidos de n desencolados

| n | tiempo total (ms) | µs por operación |
|---|---|---|
| 1000 | 1.0 | 0.505 |
| 10000 | 10.0 | 0.500 |
| 100000 | 202.2 | 1.011 |

### DungeonGraph: generación (Kruskal + Union-Find) y BFS según el número de salas

| Salas | generación (ms) | aristas | BFS entrada→salida (µs, promedio de 20) | salas en el camino |
|---|---|---|---|---|
| 8 | 0.18 | 8 | 14.8 | 5 |
| 32 | 1.16 | 39 | 90.0 | 10 |
| 128 | 20.22 | 159 | 219.1 | 25 |
| 512 | 185.03 | 639 | 1917.5 | 46 |

### SkillTree: n habilidades (cadena de dos ramas)

| n | n inserciones (ms) | find del último (µs) | levels() (ms) |
|---|---|---|---|
| 100 | 15.7 | 120 | 0.39 |
| 500 | 566.7 | 574 | 6.67 |
| 2000 | 7934.3 | 3024 | 6.23 |
