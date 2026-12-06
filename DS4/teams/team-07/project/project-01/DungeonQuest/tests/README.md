# Pruebas y benchmarks de DungeonQuest

## Benchmark de estructuras

El benchmark es una herramienta independiente: se ejecuta por separado del
juego y **no lee los datos de las partidas**, ni modifica el nivel, el estado
del dungeon o el progreso guardado. Genera casos de prueba propios con tamaños
definidos en `benchmark_structures.gd`.

Los datos de entrada se mantienen iguales entre ejecuciones. Las pruebas de
generación procedural usan semillas válidas seleccionadas de forma
determinista; las demás estructuras usan grafos, prioridades, secuencias y
árboles creados por el script. Por eso, lo que varía principalmente entre
ejecuciones son los **tiempos**, que dependen del equipo, otros procesos y la
carga del sistema. El script hace una ejecución de calentamiento y luego
promedia siete mediciones; los mínimos y máximos muestran la variación
observada en esas siete repeticiones.

Ejecuta estos comandos desde la raíz del repositorio. La importación solo es
necesaria la primera vez que se abre el proyecto en ese equipo:

```powershell
godot --headless --path "DS4\teams\team-07\project\project-01\DungeonQuest" --import
godot --headless --path "DS4\teams\team-07\project\project-01\DungeonQuest" --script "res://tests/benchmark_structures.gd"
```

Mide `DungeonGraph.bfs_path`, generación procedural (incluye Union-Find),
compresión de caminos de Union-Find, `MinHeap`, `CircularQueue`, inserción y
recorrido de `ComboTrie`, y recorrido, búsqueda, desbloqueo y reinicio de ramas
en `SkillTree`. Cada prueba usa varios tamaños. La preparación de los datos
queda fuera del tramo cronometrado; la generación del mapa sí se mide completa.

La salida muestra, por operación y tamaño, el tiempo total promedio y el
promedio por operación, en microsegundos, además de los tiempos mínimo y
máximo. `operaciones_por_corrida` indica cuántas operaciones se incluyeron en
cada medición; por ejemplo, el heap cuenta inserciones y extracciones.

Al finalizar, el archivo CSV se guarda en
`user://structure_benchmark.csv`, dentro de la carpeta de datos de Godot del
usuario (no en el repositorio). Cada ejecución reemplaza el CSV anterior. Las
operaciones de `SkillTree` se hacen sobre árboles temporales con persistencia
desactivada, por lo que no sobrescriben `user://dungeon_save.json`.
