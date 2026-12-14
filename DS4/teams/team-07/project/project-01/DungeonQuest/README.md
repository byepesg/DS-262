# Dungeon Quest

## macOS

### Instalar

El proyecto usa **Godot 4.7** (probado con **4.7.2**) y no necesita complementos.

No necesitas instalar Godot manualmente. El primer uso de `run_project_macos.sh` requiere conexión a Internet: descarga Godot 4.7.2 desde la publicación oficial, verifica el SHA-256 e instala la aplicación en `~/Applications`. No requiere permisos de administrador. Si ya hay una copia compatible de Godot 4.7.2 en el sistema, la reutiliza.

### Ejecutar con el script

Abre Terminal en la carpeta `DungeonQuest` y ejecuta:

```bash
bash ./run_project_macos.sh
```

El script instala Godot si hace falta y luego abre el proyecto de esta carpeta. No necesitas escribir ni arrastrar una ruta. macOS puede pedir autorización la primera vez que se abre la aplicación; confirma el diálogo del sistema. El script no desactiva Gatekeeper.

### Ejecutar las pruebas

El mismo script instala/reutiliza Godot y reenvía los argumentos de prueba. Desde la carpeta raíz `DungeonQuest`, ejecuta:

```bash
bash ./run_project_macos.sh --headless --import || exit $?
bash ./run_project_macos.sh --headless --script res://tests/run_tests.gd || exit $?
```

La importación solo es necesaria la primera vez o después de cambios en los recursos. Para ver los comandos de prueba de Windows, ve a [Pruebas (Windows)](#pruebas-windows).

La suite se enfoca en las estructuras de datos y algoritmos del proyecto, informa las verificaciones y mediciones de rendimiento y regenera `tests/results.md`. Devuelve código de salida `1` si hay verificaciones fallidas. El script respalda el progreso guardado (`user://dungeon_save.json`) y lo restaura al terminar. Al probar una carga corrupta puede aparecer `ERROR: Parse JSON failed`; es esperado. Godot también puede mostrar avisos de recursos al salir; revisa el total de verificaciones y el código de salida para confirmar el resultado.

## Windows

### Instalación

El proyecto usa **Godot 4.7** y no necesita complementos. Se ha probado con Godot **4.7.2**.

1. Descarga la versión estándar para Windows desde [godotengine.org/download/windows](https://godotengine.org/download/windows/).
2. Extrae el archivo descargado. Godot se distribuye como aplicación portable; no hace falta ejecutar un instalador.
3. Indica dónde está `Godot.exe`. El lanzador de Windows busca la ruta en este orden:
   - El archivo local `.godot-path`, en la carpeta raíz del proyecto.
   - `godot.exe` disponible en el `PATH`.
   - Una ruta que puedes escribir cuando el lanzador la solicite.

Para configurar `.godot-path`, abre PowerShell en la carpeta `DungeonQuest` y ejecuta este comando, sustituyendo el ejemplo por la ruta real al ejecutable:

```powershell
Set-Content -Path .godot-path -Value 'C:\ruta\a\Godot.exe'
```

El archivo contiene una sola línea con la ruta completa y **sin comillas**. Está excluido de Git, así que cada integrante puede guardar su propia ruta local.

El archivo de Godot para Windows también incluye una versión de consola cuyo nombre termina en `_console.exe`. Se usa para correr pruebas y ver sus resultados en la terminal.

### Ejecutar

#### Lanzador de Windows — recomendado

Haz doble clic en `run_project_windows.bat`. También puedes ejecutarlo desde PowerShell, ubicado en la carpeta del proyecto:

```powershell
.\run_project_windows.bat
```

El lanzador abre este proyecto y deja la ventana de consola disponible para mostrar errores. Si no configuraste `.godot-path` ni tienes Godot en el `PATH`, te pedirá la ruta al ejecutable.

#### Desde el editor de Godot

Abre Godot, importa el archivo `project.godot` de esta carpeta y ejecuta el proyecto con **F6** (escena actual) o **F5** (proyecto).

#### Desde PowerShell

Desde la carpeta del proyecto, usa `.godot-path`:

```powershell
$godot = (Get-Content .godot-path -Raw).Trim()
& $godot --path .
```

Si `godot.exe` ya está en el `PATH`, también puedes ejecutar `godot --path .`.

### Pruebas (Windows)

Las pruebas son automatizadas, se ejecutan sin abrir la ventana del juego y se enfocan en las estructuras de datos y algoritmos del proyecto. Se recomienda ejecutarlas desde PowerShell en la carpeta raíz `DungeonQuest`.

En Windows, ejecuta las pruebas con la versión de consola de Godot, cuyo nombre termina en `_console.exe`. Si `.godot-path` apunta al ejecutable normal, estos comandos localizan la versión de consola que viene junto a él:

```powershell
$godotExe = (Get-Content .godot-path -Raw).Trim()
$godotConsole = Join-Path (Split-Path $godotExe) (([IO.Path]::GetFileNameWithoutExtension($godotExe)) + '_console.exe')
if (-not (Test-Path $godotConsole)) { throw "No se encontró Godot Console: $godotConsole" }

& $godotConsole --headless --path . --import
if ($LASTEXITCODE -ne 0) { throw "Falló la importación de recursos." }

& $godotConsole --headless --path . --script res://tests/run_tests.gd
if ($LASTEXITCODE -ne 0) { throw "Fallaron las pruebas." }
```

Si no configuraste `.godot-path`, asigna `$godotConsole` directamente a la ruta del ejecutable `_console.exe`. También puedes usar el comando `godot` solo si en el `PATH` apunta a la versión de consola:

```powershell
$godotConsole = 'C:\ruta\a\Godot_v4.7.2-stable_win64_console.exe'
& $godotConsole --headless --path . --import
if ($LASTEXITCODE -ne 0) { throw "Falló la importación de recursos." }
& $godotConsole --headless --path . --script res://tests/run_tests.gd
if ($LASTEXITCODE -ne 0) { throw "Fallaron las pruebas." }
```


## Descripción

Dungeon Quest es un videojuego 2D de exploración y combate. Cada partida genera una mazmorra de ocho salas conectadas mediante un grafo no dirigido y no ponderado. El jugador explora las salas, combate enemigos, desbloquea habilidades y busca la salida.

Creado para el curso de Estructuras de Datos, el proyecto aplica grafos, búsqueda BFS, Union-Find, colas, montículos y árboles de prefijos. El [roadmap y las ideas pendientes](docs/README.md) describen el estado de desarrollo y la preparación de las entregas académicas.

## Ajustar el balance del juego

Los parámetros editables están centralizados en `scripts/core/game_config.gd`. Ahí puedes cambiar el número de salas, la probabilidad y cantidad de enemigos por sala, la distancia mínima entre encuentros, la velocidad de movimiento, las estadísticas del jugador y los enemigos, los puntos de acción, el tiempo de combo, las ventanas de parry, los poderes y los puntos ganados al vencer. La generación de la mazmorra valida esos valores y muestra un error si encuentra una combinación inválida; el mapa requiere al menos tres salas.

El tamaño y la separación de las salas también aparecen en `GameConfig`, pero las escenas de habitación están diseñadas para el tamaño actual de 480 × 270. Si modificas esas dimensiones, actualiza también las escenas y su distribución visual.

## Funcionalidades

- Mazmorra procedural de ocho salas, con entrada, salida y conexiones validadas mediante un grafo.
- Movimiento con teclado, minimapa y pistas hacia la salida calculadas con BFS.
- Enemigos colocados en salas intermedias; al encontrarlos comienza un combate por turnos.
- Árbol de habilidades persistente entre partidas, con poderes que se desbloquean usando puntos.
- Pantallas de inicio, victoria y derrota.
- Transiciones de combate y feedback de impacto para parries y combos, con colores asociados al resultado o al tipo de poder.

## Controles

| Acción | Control |
|---|---|
| Moverse | Flechas o WASD |
| Mostrar una pista hacia la salida | H (halo de puerta y sonido) |
| Abrir/cerrar el árbol de habilidades | K |
| Seleccionar objetivo | Clic en el enemigo durante tu turno (marca y sonido breves) |
| Ataque normal | Seleccionar primero un enemigo y pulsar **Ataque normal** |
| Iniciar un poder | Seleccionar primero un enemigo, pulsar **Poder** e ingresar la secuencia de flechas |
| Consultar los combos | Menú **Combos** (no aparece durante la batalla contra Zorro) |
| Hacer parry | Espacio, cuando el aro del golpe enemigo se acerca al centro; pulsarlo demasiado pronto durante el ataque cuenta como fallo |
| Cancelar el ingreso de un combo | Esc |

En el árbol de habilidades, haz clic en un nodo para desbloquearlo. Usa clic derecho sobre una habilidad desbloqueada para reiniciar esa rama y recuperar sus puntos. Puedes mover la vista con el ratón o las flechas/WASD; la rueda del ratón cambia el zoom y **Home** centra el árbol.

## Combate y enemigos

El combate es por turnos; el orden se determina según la velocidad de cada combatiente. En el turno del jugador, primero selecciona al enemigo y después elige **Ataque normal** o **Poder**; un aro bajo sus pies confirma el objetivo. Los poderes de objetivo único golpean al enemigo seleccionado, mientras que los poderes de área conservan su alcance indicado. Los enemigos anuncian sus golpes con un aro que se cierra hacia la zona perfecta: un parry perfecto con Espacio evita el daño y contraataca; un bloqueo cercano reduce el daño; pulsar demasiado pronto o tarde durante el ataque consume el golpe como fallo, sin almacenar la tecla para un intento posterior. El escudo de resultado aparece frente al jugador, separado del texto y del indicador de tiempo.

| Enemigo | Vida | Ataque | Velocidad | Golpes por turno |
|---|---:|---:|---:|---:|
| Rata | 20 | 5 | 14 | 3 |
| Serpiente | 45 | 7 | 9 | 2 |
| Búho | 70 | 10 | 5 | 1 |

La variedad de enemigos posibles aumenta con la distancia de la sala desde la entrada: rata y búho pueden aparecer desde el inicio; serpiente se agrega a partir de una distancia de 2.

## Audio

El proyecto incluye `AudioManager` para los efectos y `MusicManager` para las pistas musicales. La música se enruta por `Music` y los efectos por `SFX`. El volumen se configura en `resources/audio/audio_volume_config.tres`, sin un menú en el juego. En Godot, abre ese recurso desde el panel **FileSystem**; en el **Inspector**, modifica `music_volume_percent` o el valor del efecto concreto dentro de `sfx_volume_percent`. 100 % conserva el nivel que ya tenía esa llamada de sonido, 50 % lo reduce a la mitad y 0 % lo silencia. Guarda el recurso para conservar los cambios.

Los archivos de audio están en `assets/audio/` y pueden reemplazarse sin modificar las llamadas de código. El lanzamiento de poderes reproduce `sfx/skills/power_cast.wav`; seleccionar un enemigo usa `sfx/ui/target_select.wav`. La tecla H reproduce `sfx/world/help_hint.wav`; su duración objetivo es 1 s para acompañar el halo, aunque la última ejecución automatizada detectó una diferencia de duración (ver `tests/results.md`). El WAV se conserva sin cambios. Las especificaciones de duración, volumen, formato y tipo de sonido de cada pista se encuentran en `assets/audio/README.md`.

Las transiciones entre escenas incluyen `scene_transition.wav`; al entrar o salir del combate se utiliza `combat_transition.wav`. El botón de inicio y otras acciones principales reproducen `ui_confirm.wav`.

## HUD

Durante la exploración, el HUD muestra el nombre del jugador, su vida y sus puntos de habilidad. El minimapa permite orientarse por la mazmorra. En combate se muestran la vida de los combatientes, los puntos de acción (PA), el orden de turnos, los mensajes y los indicadores de combo y parry. El panel inferior agrupa estadísticas, acciones y registro de combate; al seleccionar un enemigo, el aro y el clic confirman el objetivo. Contra Zorro, el borde superior muestra una barra enmarcada y el nombre, en lugar del orden de turnos y el menú **Combos**.

## Combos ocultos

Los poderes se desbloquean en el árbol de habilidades. Los desbloqueados aparecen en el menú desplegable **Combos** (arriba a la izquierda, en tu turno), con su secuencia y su costo; los que no alcanzas por falta de PA salen en gris. El menú está oculto durante la batalla contra Zorro; los poderes siguen disponibles desde el botón **Poder**.

Después de seleccionar el objetivo y pulsar **Poder**, el juego **no muestra la secuencia**: solo ves las flechas que llevas y una barra de tiempo, así que hay que recordarla. Cada tecla debe ingresarse en menos de 2 segundos; si se agota el tiempo, **pierdes el turno**. Una tecla equivocada rompe el combo y **también pierdes el turno**; **Esc** lo cancela sin perderlo. Completar un poder sin los PA necesarios muestra **SIN PA** y también consume el turno. El botón **Poder** se desactiva cuando no hay objetivo, no se desbloquearon poderes o los PA no alcanzan ni para el poder más barato.

Al completar un combo, el nombre del poder se presenta en un impacto visual de su color y permanece en pantalla alrededor de un segundo. Las flechas completadas también toman el color del tipo de poder.

| Poder | Secuencia | Efecto | Costo |
|---|---|---|---:|
| Corte | ↓ → | 16 de daño a un enemigo | 2 PA |
| Llamarada | ↑ ↑ → | 14 de daño a todos los enemigos | 3 PA |
| Sanación | ↓ ↓ ↑ | Recupera 20 de vida | 3 PA |
| Tormenta | ← → ← → | 30 de daño a un enemigo | 4 PA |

Las habilidades requieren desbloquear primero su habilidad padre. El árbol incluye las ramas Espada, Luz y Fuego; el progreso se guarda entre partidas.

## Estructuras de datos y algoritmos

### Grafo, BFS y generación de la mazmorra

`scripts/structures/dungeon_graph.gd` representa las salas como vértices y sus puertas como aristas. `bfs_path(inicio, meta)` busca la ruta más corta en cantidad de conexiones en **O(V + E)**; se utiliza para las pistas y para calcular distancias.

La generación procedural construye un mapa conexo con Union-Find, compresión de caminos y aristas adicionales para ofrecer rutas alternativas. `scripts/world/map_builder.gd` instancia las salas y puertas a partir del grafo.

### Estructuras adicionales

- `scripts/structures/min_heap.gd`: cola de prioridad para programar el orden de los turnos.
- `scripts/structures/circular_queue.gd`: cola circular utilizada para los golpes del parry, el búfer de teclas del combo y el recorrido por niveles del árbol de habilidades.
- `scripts/structures/combo_trie.gd`: trie que identifica los poderes a partir de sus secuencias de flechas.
- `scripts/skills/skill_tree.gd`: árbol general de habilidades, recorrido por niveles con BFS, desbloqueo, reinicio de ramas y guardado de progreso.

## Estructura del proyecto

```text
DungeonQuest/
├── project.godot
├── README.md
├── run_project_macos.sh
├── run_project_windows.bat
├── archive/
│   └── legacy/
│       └── duplicate_scenes/  # Copias antiguas preservadas, fuera de las escenas activas
├── assets/
│   ├── fonts/
│   ├── source/
│   │   └── aseprite/           # Fuentes editables
│   └── sprites/
│       ├── characters/
│       │   ├── enemies/
│       │   └── player/
│       ├── environment/
│       │   ├── doors/
│       │   └── tiles/
│       ├── skills/
│       └── ui/
│           ├── backgrounds/
│           └── buttons/
├── scenes/
│   ├── actors/
│   ├── game/
│   ├── objects/
│   ├── rooms/
│   └── ui/
│       ├── components/
│       └── screens/
├── docs/                       # Roadmap y documentación del proyecto
├── scripts/
│   ├── actors/
│   ├── combat/
│   ├── core/
│   ├── skills/
│   ├── structures/
│   └── world/
└── tests/
    ├── run_tests.gd
    └── results.md
```
