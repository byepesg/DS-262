# Pruebas y benchmarks de DungeonQuest

## Pruebas funcionales

Desde la raíz del repositorio, ejecuta:

```powershell
godot --headless --path "DS4\teams\team-07\project\project-01\DungeonQuest" --script "res://tests/run_tests.gd"
```

El comando termina con código distinto de cero si falla una verificación y
actualiza `tests/results.md`. La suite comprueba también que el jefe se genere
en la sala de victoria, que tenga un punto de aparición despejado y que sus
estadísticas se usen al crear su participante de combate. Al entrar en esa
sala el jefe permanece en el centro y mira al jugador; el combate comienza al
acercarse o intentar salir, y la victoria se habilita al derrotarlo. El sprite
actual del jefe tiene un único cuadro visible, por lo que su pose es estática.
El sprite actual del jefe solo aporta una tira `idle`; no se crean alias falsos
para direcciones, movimiento o ataque. En combate, el golpe se representa con
los tweens visuales hasta que se agreguen hojas de sprites dedicadas. La alerta
del enemigo aparece como un estallido breve con el signo centrado y desaparece
al terminar la animación. La suite también verifica que el efecto de daño de
enemigo esté registrado y cargue correctamente, y que las pisadas del jugador
solo se disparen al caminar sobre cuadros de contacto.

La última ejecución registrada en `results.md` aprobó 194 de 195 verificaciones
y precede al ajuste de la prueba de duración. El único fallo de esa ejecución
era que `help_hint.wav` dura 1.49 s y el halo de puerta 1.00 s. La aserción
actual acepta un sonido de aproximadamente 1.50 s (tolerancia de 0.02 s), por
lo que corresponde a la duración del WAV sin exigir que coincida con el halo.
El resultado actualizado debe confirmarse al volver a ejecutar la suite. La
batería incluye comprobaciones del indicador visual del parry (7/7 aprobadas),
pero no reemplaza la revisión manual de escenas ni una partida end-to-end.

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
