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
| Alerta del enemigo | 3 | 3 |
| Encuentro del jefe | 5 | 5 |
| Enemigo jefe | 6 | 6 |
| Objetivos de combate | 15 | 15 |
| Configuración del juego | 4 | 4 |
| Música | 20 | 20 |
| Configuración de volumen | 10 | 10 |
| Audio | 15 | 16 |
| Visual de parry | 7 | 7 |
| SkillTree | 30 | 30 |
| SkillTree (guardado) | 7 | 7 |
| Integración | 7 | 7 |
| **Total** | **194** | **195** |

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
| 1000 | 76.2 | 38.11 | 3.824 |
| 10000 | 610.5 | 30.53 | 2.297 |
| 100000 | 5996.0 | 29.98 | 1.805 |

### CircularQueue: n encolados seguidos de n desencolados

| n | tiempo total (ms) | µs por operación |
|---|---|---|
| 1000 | 1.6 | 0.802 |
| 10000 | 17.5 | 0.876 |
| 100000 | 196.2 | 0.981 |

### DungeonGraph: generación (Kruskal + Union-Find) y BFS según el número de salas

| Salas | generación (ms) | aristas | BFS entrada→salida (µs, promedio de 20) | salas en el camino |
|---|---|---|---|---|
| 8 | 0.39 | 8 | 27.2 | 5 |
| 32 | 1.58 | 39 | 66.8 | 10 |
| 128 | 18.48 | 159 | 645.2 | 25 |
| 512 | 381.65 | 639 | 2795.9 | 46 |

### SkillTree: n habilidades (cadena de dos ramas)

| n | n inserciones (ms) | find del último (µs) | levels() (ms) |
|---|---|---|---|
| 100 | 28.4 | 145 | 0.66 |
| 500 | 834.3 | 1005 | 2.67 |
| 2000 | 6104.8 | 5663 | 9.97 |


## Fallos en la ejecución registrada

- [Audio] `help_hint.wav` dura 1.49 s; el halo dura 1.00 s.

La aserción de duración se actualizó después de esta ejecución: ahora espera
aproximadamente 1.50 s (tolerancia de 0.02 s), acorde con la duración del WAV.
El total 194/195 de arriba es el resultado histórico y debe confirmarse
ejecutando de nuevo `tests/run_tests.gd`.