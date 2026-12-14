# FretGraph Engine — Motor Computacional Generativo de Teoría Musical y Optimización Ergonómica

## Descripción

**FretGraph Engine** es un motor algorítmico escrito en Java 17+ (sin dependencias externas en su núcleo) que modela instrumentos de cuerda pulsada con trastes (guitarra de 6 y 7 cuerdas, bajo eléctrico, ukelele y afinaciones alternativas o reentrantes) como estructuras de datos procesables.

A diferencia de las aplicaciones comerciales basadas en diccionarios estáticos de diagramas, este motor deduce digitaciones ejecutables en tiempo real, optimiza la conducción de voces (*voice leading*) en progresiones armónicas completas, reconoce acordes e inversiones a partir de coordenadas físicas en el mástil y organiza jerarquías modales mediante recorridos sobre árboles. El sistema expone tanto una interfaz de consola como una **vitrina web interactiva** sobre un servidor HTTP nativo (`com.sun.net.httpserver`).

Proyecto desarrollado para la asignatura **Estructuras de Datos** — Universidad Nacional de Colombia, Sede Bogotá (2026-2).

## Integrantes (Equipo 04)

- **Samuel Stiven Escobar Rodriguez** — `sescobarro@unal.edu.co`
- **Cristian Daniel Silva Rodriguez** — `crsilva@unal.edu.co`
- **Santiago Cedeño Sabogal** — `scedeno@unal.edu.co`
- **Diego Alejandro Acosta** — `diacostamo@unal.edu.co`

## Estructuras de Datos y Complejidad Asintótica

Todas las estructuras fueron implementadas usando exclusivamente la biblioteca estándar de Java (`java.util`), seleccionadas según los requerimientos operacionales de cada problema:

| Operación / Módulo | Estructura de Datos | Representación | Tiempo | Espacio |
| :--- | :--- | :--- | :--- | :--- |
| Consulta de nota / MIDI `(s, f)` | Matriz Bidimensional Estática (`Fretboard`) | `Note[][]` y `int[][]` de $S \times (F+1)$ | $\Theta(1)$ | $\Theta(S \cdot F)$ |
| Modelado e identificación de acordes | Conjuntos Hash (`HashSet<Note>`) y $\mathbb{Z}_{12}$ | Clases de altura únicas + bajo MIDI | $\Theta(p + 12T)$ | $\Theta(p)$ |
| Generación y ranking de digitaciones | Árbol de Búsqueda + Cola de Prioridad | Backtracking con poda + `PriorityQueue` (*Min-Heap*) | $O(W(\Delta_{\max}+3)^{S-1})$ | $O(N_v + S)$ |
| Optimización de progresiones | Grafo Acíclico Dirigido Ponderado (DAG) | Grafo multicapa + Dijkstra con *Min-Heap* | $O(KM^2 \log(KM))$ | $\Theta(KM)$ |
| Jerarquía de modos y pentatónicas | Árbol $N$-ario (`ScaleTree`) | 3 niveles (Raíz $\to$ Modos $\to$ Pentatónicas) con BFS/DFS | $\Theta(V_T)$ | $\Theta(V_T)$ |

## Algoritmos y Funcionalidades Principales

- **Aritmética Modular ($\mathbb{Z}_{12}$) y Ortografía Enarmónica (`Note`, `Interval`, `NoteFormatter`):** Transposición circular de clases de altura y resolución contextual de sostenidos/bemoles según la tonalidad.
- **Búsqueda con Poda y Diversificación por Arquetipos (`VoicingFinder`):** Exploración recursiva acotada por ventana espacial $[f_{\min}, f_{\max}]$ y apertura máxima de mano ($\Delta_{\max}$), seguida de clasificación ergonómica en un *Min-Heap* y diversificación entre posturas CAGED, tríadas y *spreads*.
- **Conducción de Voces Global (`ProgressionOptimizer`):** Construcción de un DAG por capas entre los mejores candidatos de cada acorde y cálculo de la ruta de mínimo desplazamiento biomecánico mediante Dijkstra.
- **Reconocimiento Inverso e Inversiones (`ChordIdentifier`):** Deducción de acordes y *slash chords* (ej. `C/E`) desde posiciones pisadas, soportando afinaciones reentrantes como el ukelele (`g4-C4-E4-A4`).
- **Análisis Armónico y Árbol Modal (`HarmonyAnalyzer`, `ScaleTree`):** Generación de acordes diatónicos, intercambio modal (acordes prestados) y exploración de modos griegos y pentatónicas mediante BFS y DFS.

## Requisitos

- **Java JDK 17** o superior.
- **Apache Maven 3.8+** (para compilación, ejecución y pruebas unitarias con JUnit 5).

## Estructura del Proyecto

```text
FretGraph/
├── pom.xml
├── README.md
└── src/
    ├── main/
    │   ├── java/
    │   │   ├── Main_proyect.java          # Demostración integral por consola (Fases 1 a 4D)
    │   │   ├── WebDemoServer.java         # Servidor HTTP nativo (:8080) y API REST JSON
    │   │   ├── model/
    │   │   │   ├── Chord.java
    │   │   │   ├── ChordIdentifier.java
    │   │   │   ├── ChordType.java
    │   │   │   ├── Fretboard.java
    │   │   │   ├── HarmonyAnalyzer.java
    │   │   │   ├── Interval.java
    │   │   │   ├── Note.java
    │   │   │   ├── ProgressionOptimizer.java
    │   │   │   ├── Scale.java
    │   │   │   ├── ScaleTree.java
    │   │   │   ├── ScaleType.java
    │   │   │   ├── Tuning.java
    │   │   │   ├── VoicingFinder.java
    │   │   │   └── VoicingScore.java
    │   │   └── util/
    │   │       ├── MusicConstants.java
    │   │       └── NoteFormatter.java
    │   └── resources/
    │       └── index.html                 # Interfaz web interactiva (Mástil compartido + 4 módulos)
    └── test/
        └── java/
            └── model/
                ├── ChordTest.java
                ├── EngineIntegrationTest.java
                ├── FretboardTest.java
                ├── IntervalTest.java
                ├── NoteTest.java
                └── ScaleTest.java
```

## Cómo Compilar y Ejecutar

Ubíquese en la carpeta del proyecto (`DS3/teams/team-04/project/FretGraph`):

### 1. Ejecutar la suite completa de pruebas (32 tests unitarios y de integración)
```bash
mvn clean test
```

### 2. Ejecutar la aplicación web interactiva (Recomendado)
```bash
mvn clean compile exec:java "-Dexec.mainClass=WebDemoServer"
```
Luego abra en su navegador: **`http://localhost:8080`**

### 3. Ejecutar la demostración por consola
```bash
mvn clean compile exec:java "-Dexec.mainClass=Main_proyect"
```