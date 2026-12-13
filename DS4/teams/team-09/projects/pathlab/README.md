# PathLab - Entrega 3

Laboratorio de búsqueda de rutas en Java. Compara BFS (pesos unitarios), Dijkstra y A* sobre un grafo implícito de cuadrícula, con cola circular y heap mínimo propios.

**Autor:** Alfrek Arthur Pinto García ([@ArtFallen](https://github.com/ArtFallen)), integrante único de team-09 (DS4).

## Ejecutar (Java 17+)

Desde la carpeta del proyecto, en PowerShell:

```powershell
./compilar.ps1
java -cp out pathlab.Main maps/simple.txt all
java -cp out pathlab.Main maps/ponderado.txt all
java -cp out pathlab.Main maps/sin_ruta.txt all
./probar.ps1
```

Si PowerShell bloquea scripts, compila directamente:

```powershell
javac -encoding UTF-8 -d out (Get-ChildItem src/pathlab/*.java | ForEach-Object FullName)
javac -encoding UTF-8 -cp out -d out (Get-ChildItem tests/pathlab/*.java | ForEach-Object FullName)
java -cp out pathlab.PathLabTest
java -cp out pathlab.DifferentialTest
java -cp out pathlab.FinalTest
```

Linux/macOS: `bash probar.sh` compila y ejecuta las pruebas. Los parámetros del programa son `mapa [bfs|dijkstra|astar|all]`.

Resultados esperados: en `simple.txt` los tres algoritmos encuentran una ruta de 9 pasos y costo 9; en `ponderado.txt` Dijkstra y A* encuentran costo 5 y BFS se omite; en `sin_ruta.txt` los tres informan que no hay ruta. Los tiempos pueden variar.

Las pruebas deben terminar con 120 comprobaciones base, 200 comparaciones diferenciales sobre 80 mapas y 560 ejecuciones finales en 10 semillas, todas superadas.

## Formato del mapa

`S` origen, `E` destino, `#` obstáculo, `.` terreno unitario y `1`-`9` costos de entrada. Debe ser rectangular y contener exactamente un S y un E. Solo se admiten movimientos ortogonales. El origen no tiene costo inicial. BFS rechaza mapas con pesos no unitarios; en modo `all` se omite y se ejecutan las búsquedas ponderadas. Si no hay camino, costo y pasos valen -1.

## Evaluación reproducible

```powershell
./benchmark.ps1
python scripts/analyze.py
```

Linux/macOS: `bash benchmark.sh` y `python3 scripts/analyze.py`. Python 3 es necesario para resumir CSV; matplotlib es opcional para regenerar las figuras (`python -m pip install matplotlib`). El núcleo y las pruebas solo requieren Java. Las figuras y resultados de referencia ya vienen incluidos.

El experimento crea 200 casos (4 tamaños x 5 familias x 10 semillas), con 15 repeticiones medidas por algoritmo y caso, para un total de 8400 mediciones. Los tamaños son 20, 50, 100 y 200. Los extremos varían según la semilla; en los mapas desconectados también cambia la fila de la barrera. Se alterna el orden de los algoritmos y se calienta la JVM. Las mediciones originales se sobrescriben al repetir el experimento: conserva una copia si deseas compararlas. Si cambias datos, actualiza también tablas y texto del informe; las cifras LaTeX no se actualizan automáticamente. Para un mapa aislado: `java -cp out pathlab.Benchmark maps/simple.txt 30`.

- `resultados/muestras.csv`: muestras individuales.
- `resultados/resumen.csv`: medianas por caso y familia, extremos de medianas por semilla y métricas de frontera.
- `resultados/mapas_experimento/`: entradas exactas del experimento.
- `resultados/*.png`: gráficas regenerables.
- `evidencias/`: pruebas, ejemplos, entorno y ejecución experimental.

El tiempo se mide dentro de la búsqueda; excluye carga, impresión y validación de pesos de BFS. La memoria estructural se describe por el pico de entradas de frontera y la capacidad de su arreglo; no se mide la memoria total de JVM en bytes.

## Arquitectura

Flujo: `GridMap` / `Position` -> `PathFinder` (usa `CircularQueue` y `BinaryMinHeap`) -> `SearchResult` -> `Main` o `Experiment`. Los tests están en `tests/pathlab` y las fuentes en `src/pathlab`. `Benchmark` permite medir un mapa de manera individual.

## Complejidad

Sea `N` el número total de celdas, `V` el de celdas transitables y `E` el de conexiones entre ellas. La cuadrícula tiene hasta cuatro vecinos por celda, por lo que `E = O(V)`.

| Operación | Tiempo | Espacio |
| --- | --- | --- |
| Consultar una celda o generar sus vecinos | `O(1)` | `O(1)` |
| Insertar o extraer de la cola circular | `O(1)` | `O(N)` de capacidad |
| Insertar en el heap de hasta `H` entradas | `O(log H)` amortizado | `O(H)` de capacidad |
| Extraer el mínimo del heap | `O(log H)` | `O(H)` de capacidad |
| BFS | `O(N + V + E)` | `O(N)` |
| Dijkstra o A* | `O(N + E log V)` | `O(N + E)` |

Las cotas de búsqueda son de peor caso para `V >= 2` e incluyen la inicialización de matrices de tamaño `N`. BFS encola cada celda a lo sumo una vez; Dijkstra y A* pueden insertar estados repetidos en el heap y descartan los obsoletos al extraerlos. El crecimiento geométrico del heap amortiza las copias, aunque una inserción con redimensionamiento puede costar `O(H)`. El análisis y sus supuestos se detallan en el informe.

## Limitaciones

Los mapas son rectangulares y estáticos, con movimientos ortogonales y costos enteros de 1 a 9; no hay interfaz gráfica ni cambios dinámicos del mapa. La evaluación usa diez semillas, extremos restringidos a bordes y un corredor artificial en las familias conectadas. No mide la memoria total de la JVM, y los tiempos dependen del entorno. Las conclusiones no se deben generalizar a cualquier mapa o máquina.

## Informe y entrega

`docs/PathLab_Entrega.tex` y `docs/PathLab_Entrega.pdf` contienen el artículo IEEE de tres páginas. Para compilar localmente, desde `docs` ejecuta `pdflatex PathLab_Entrega.tex` dos veces (requiere IEEEtran y los paquetes indicados). En Overleaf conserva `resultados/` y `docs/` y selecciona el archivo tex como principal. Consulta `docs/GUIA_SUSTENTACION.md`.

La Entrega 2 queda en el historial del proyecto; este README describe la Entrega 3. DFS, AVL y una interfaz gráfica no forman parte del alcance definido. Se sigue el flujo de contribución del curso: https://github.com/byepesg/DS-262/ (fork, rama de trabajo y PR hacia main).

## Referencias

- M. T. Goodrich, R. Tamassia y M. H. Goldwasser, *Data Structures and Algorithms in Java*, 6.a ed., Wiley, 2014.
- E. W. Dijkstra, "A note on two problems in connexion with graphs", *Numerische Mathematik*, vol. 1, pp. 269-271, 1959.
- P. E. Hart, N. J. Nilsson y B. Raphael, "A formal basis for the heuristic determination of minimum cost paths", *IEEE Transactions on Systems Science and Cybernetics*, vol. 4, pp. 100-107, 1968.

## Autoría y asistencia

Se usaron herramientas de IA como apoyo durante el desarrollo.