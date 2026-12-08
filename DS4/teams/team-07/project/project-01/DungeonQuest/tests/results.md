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
| Configuración del juego | 3 | 3 |
| Audio | 9 | 9 |
| SkillTree | 30 | 30 |
| SkillTree (guardado) | 7 | 7 |
| Integración | 7 | 7 |
| **Total** | **131** | **131** |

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
| 1000 | 107.7 | 53.87 | 5.406 |
| 10000 | 940.8 | 47.04 | 3.540 |
| 100000 | 7869.1 | 39.35 | 2.369 |

### CircularQueue: n encolados seguidos de n desencolados

| n | tiempo total (ms) | µs por operación |
|---|---|---|
| 1000 | 3.6 | 1.807 |
| 10000 | 79.6 | 3.982 |
| 100000 | 304.7 | 1.523 |

### DungeonGraph: generación (Kruskal + Union-Find) y BFS según el número de salas

| Salas | generación (ms) | aristas | BFS entrada→salida (µs, promedio de 20) | salas en el camino |
|---|---|---|---|---|
| 8 | 0.46 | 8 | 64.0 | 5 |
| 32 | 3.35 | 39 | 85.8 | 10 |
| 128 | 27.70 | 159 | 638.0 | 25 |
| 512 | 361.61 | 639 | 2336.8 | 46 |

### SkillTree: n habilidades (cadena de dos ramas)

| n | n inserciones (ms) | find del último (µs) | levels() (ms) |
|---|---|---|---|
| 100 | 19.3 | 148 | 0.52 |
| 500 | 614.2 | 757 | 2.05 |
| 2000 | 18646.1 | 12249 | 21.02 |
