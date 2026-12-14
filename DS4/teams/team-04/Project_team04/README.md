# Editor de Texturas de Minecraft — Equipo 04

Aplicación de escritorio desarrollada en Java (Swing y Java2D) para la edición, gestión y previsualización en tiempo real de texturas de bloques de Minecraft ($n \times n$ píxeles por cara) sin dependencias externas. El sistema integra edición bidimensional por píxel y por regiones, transformaciones en el espacio de color HSB, historial incremental de acciones y previsualización interactiva en un cubo 3D mediante trazado de rayos (*ray casting*).

Proyecto desarrollado para la asignatura **Estructuras de Datos (DS-262)** — Universidad Nacional de Colombia, Semestre 2026-2.

---

## Integrantes del Equipo

* **Juan Sebastián Mendoza Cabrera** — `juamendozaca@unal.edu.co`
* **Lev Lebedev** — `lelebedev@unal.edu.co`
* **Harold Andrey Benavides Pulido** — `hbenavidesp@unal.edu.co`

---

## Funcionalidades Principales

* **Edición 2D de precisión:** Soporte para resoluciones estándar y personalizadas (desde $1 \times 1$ y $16 \times 16$ hasta $512 \times 512$ píxeles por cara) con zoom dinámico y desplazamiento (paneo) en el lienzo.
* **Herramientas de dibujo y selección:**
  * Lápiz (`PencilTool`) y borrador.
  * Bote de pintura (`BucketTool`) y varita mágica (`WandTool`) basados en búsqueda en anchura (*Flood Fill* / BFS) dentro de la cara activa.
  * Cuentagotas / Gotero (`PickerTool`) para muestreo rápido de color RGBA.
  * Selección rectangular y selección a mano alzada (`BrushSelectTool`).
* **Vista 3D Interactiva (`View3DPanel`):** Renderizado por trazado de rayos (*ray casting*) independiente de la resolución de la textura, con rotación libre mediante el ratón, líneas de referencia y modo de vista dividida (`SPLIT`) entre 2D y 3D.
* **Manipulación de Color (`ColorSpaceUtils` y `ColorPickerPanel`):** Selector RGBA en tiempo real, historial de colores recientes y ajustes de matiz (*Hue*), saturación (*Saturation*) y brillo (*Brightness*) a nivel de bits aplicables sobre regiones seleccionadas.
* **Historial Undo/Redo (`UndoRedoManager`):** Deshacer y rehacer hasta 100 operaciones incrementales mediante el patrón *Command*.
* **Importación y Exportación (`TextureIO`):** Lectura y escritura de texturas en formato estándar `.png`.

---

## Estructuras de Datos y Algoritmos Implementados

| Estructura / Algoritmo | Clase Principal | Propósito y Complejidad |
| :--- | :--- | :--- |
| **Arreglo unidimensional (1D)** | `BlockModel` | Almacena los texels de las 6 caras del bloque en un arreglo contiguo de primitivos (`int[]`), garantizando acceso y modificación en tiempo constante $O(1)$. |
| **Pilas (Stacks)** | `UndoRedoManager` | Dos pilas (`undoStack` y `redoStack`) con límite acotado de 100 acciones que gestionan objetos `PixelChangeCommand` con operaciones `push` y `pop` en $O(1)$. |
| **Cola Circular + BFS** | `IntQueue` / `RegionFinder` | Recorrido en anchura (*Breadth-First Search*) iterativo sobre una cola circular de enteros primitivos (sin *boxing*) para el bote de pintura y la varita mágica en $O(V + E)$. |
| **Cola doblemente terminada** | `EditorState` (`ArrayDeque`) | Administración eficiente en $O(1)$ de la paleta de colores recientes utilizados por el usuario. |
| **Máscara de Selección** | `Selection` | Representación compacta de conjuntos de texels seleccionados para aplicar filtros HSB en tiempo lineal respecto al área seleccionada. |
| **Trazado de Rayos (*Ray Casting*)** | `View3DPanel` | Proyección e intersección rayo-cubo unificada para renderizado (`render()`) y selección directa (`pick()`) en $O(1)$ respecto al tamaño de la textura. |

---

## Arquitectura del Repositorio

```text
Project_team04/
├── src/unal/ds/textureeditor/
│   ├── command/
│   │   ├── Command.java               # Interfaz del patrón Command
│   │   ├── PixelChangeCommand.java    # Registro incremental de píxeles modificados
│   │   └── UndoRedoManager.java       # Gestión de pilas de historial (Undo/Redo)
│   ├── graph/
│   │   ├── IntQueue.java              # Cola circular de enteros primitivos para BFS
│   │   └── RegionFinder.java          # Búsqueda en anchura (Flood Fill y Varita Mágica)
│   ├── io/
│   │   └── TextureIO.java             # Lectura y exportación de texturas en formato PNG
│   ├── model/
│   │   ├── BlockModel.java            # Modelo contiguo 1D de las 6 caras del bloque
│   │   ├── ColorSpaceUtils.java       # Conversiones y filtros a nivel de bits en espacio HSB
│   │   ├── Face.java                  # Definición y geometría de las caras del cubo
│   │   └── Selection.java             # Gestión de regiones seleccionadas
│   ├── tools/
│   │   ├── BrushSelectTool.java       # Herramienta de selección a mano alzada
│   │   ├── BucketTool.java            # Herramienta de relleno (Flood Fill)
│   │   ├── PencilTool.java            # Herramienta de dibujo por píxel
│   │   ├── PickerTool.java            # Herramienta cuentagotas / gotero
│   │   ├── Tool.java                  # Interfaz base para herramientas de edición
│   │   ├── ToolRegistry.java          # Registro y gestión de herramientas activas
│   │   └── WandTool.java              # Herramienta de selección por similitud (Varita Mágica)
│   ├── view/
│   │   ├── Canvas2DPanel.java         # Lienzo interactivo 2D con zoom y paneo
│   │   ├── ColorPickerPanel.java      # Selector RGBA, sliders HSB y paleta reciente
│   │   ├── FlatButton.java            # Botón personalizado estilo plano
│   │   ├── FlatToggle.java            # Botón de alternancia para barra de herramientas
│   │   ├── Inputs.java                # Gestión de atajos de teclado y entradas
│   │   ├── MainFrame.java             # Ventana principal, menús y modos de vista (2D/3D/SPLIT)
│   │   ├── Theme.java                 # Paleta de colores y tema oscuro de la interfaz
│   │   ├── ToolIcons.java             # Íconos vectoriales trazados con primitivas Java2D
│   │   └── View3DPanel.java           # Vista previa 3D interactiva por trazado de rayos
│   ├── EditorState.java               # Estado centralizado (herramienta, color, cara activa)
│   └── Main.java                      # Punto de entrada de la aplicación
├── test/unal/ds/textureeditor/
│   ├── Benchmark.java                 # Medición de tiempos de ejecución y memoria por tamaño n
│   ├── GuiSmokeTest.java              # Suite de 17 pruebas automatizadas de interfaz gráfica
│   └── TestRunner.java                # Suite de 123 pruebas unitarias y casos límite de lógica
├── resultados.txt                     # Salida registrada de pruebas y benchmarks
└── README.md                          # Documentación del proyecto

---

## Requisitos y Dependencias

* **Java Development Kit (JDK):** Versión **17 o superior** (probado en JDK 17, 21, 25 LTS y 27).
* **Dependencias externas:** Ninguna. Construido íntegramente con la biblioteca estándar de Java (`java.awt`, `javax.swing`, `javax.imageio`) para garantizar portabilidad entre Windows, Linux y macOS[cite: 3].

---

## Compilación y Ejecución

Ubíquese en la raíz del proyecto (`Project_team04/`) y ejecute los siguientes comandos en su terminal:

### 1. Compilar el código fuente y las pruebas
```bash
javac --release 17 -encoding UTF-8 -d out -sourcepath "src;test" src/unal/ds/textureeditor/Main.java test/unal/ds/textureeditor/TestRunner.java test/unal/ds/textureeditor/GuiSmokeTest.java test/unal/ds/textureeditor/Benchmark.java