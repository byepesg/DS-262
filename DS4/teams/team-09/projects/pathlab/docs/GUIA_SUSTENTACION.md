# Sustentación final de PathLab

## Demostración de 3 a 5 minutos (ajustar al tiempo oficial)

- Problema (30 s): encontrar rutas óptimas no significa minimizar siempre pasos; depende de los pesos.
- Arquitectura (45 s): matriz, grafo implícito de cuatro vecinos, cola FIFO para BFS, heap mínimo para Dijkstra/A*, distancias y predecesores.
- Demostración (60 s): ejecuta `java -cp out pathlab.Main maps/ponderado.txt all` y `java -cp out pathlab.Main maps/sin_ruta.txt all`. En el ponderado el camino directo cuesta 11, la alternativa de cinco pasos cuesta 5. BFS se omite porque hay pesos no unitarios.
- Evaluación (60 s): muestra figuras del artículo y tabla de frontera. Con lado 200 y obstáculos al 30% A* exploró una mediana de 2898 celdas frente a 20798 de Dijkstra; en mapas ponderados redujo la mediana de 20089 a 13486. Explica por qué el tiempo y la frontera son métricas distintas.
- Cierre (30 s): la elección depende de pesos y calidad de heurística; los resultados son reproducibles, no universales. Indica las limitaciones y la asistencia requerida por el curso.

## Preguntas que debes poder responder

**¿Por qué no usar una matriz de adyacencia?** La matriz del mapa no es una matriz de adyacencia. Cada celda tiene como máximo cuatro vecinos que se generan bajo demanda. Una matriz de adyacencia V x V sería innecesaria.

**¿Por qué BFS encuentra el mínimo número de pasos?** Su cola FIFO procesa niveles por distancia no ponderada; al marcar al encolar no se vuelve a descubrir el mismo vértice. No asegura costo mínimo si los pesos varían.

**¿Por qué Manhattan es consistente?** Entre vecinos ortogonales la distancia Manhattan varía en una unidad y cada movimiento cuesta al menos uno. Por eso h(u) ≤ w(u,v)+h(v). La política de cierre es válida.

**¿Cómo se actualiza el heap?** No hay decrease-key. Se inserta el estado mejorado y al extraer se descartan entradas obsoletas. El arreglo crece geométricamente; insertar es O(log H) amortizado y extraer mínimo O(log H).

**¿Por qué A* explora todo en mapas abiertos?** Con extremos en esquinas, muchas posiciones tienen igual f; el desempate por orden de inserción puede obligar a recorrerlas antes del destino. Con pesos altos, Manhattan tampoco modela el costo real.

**¿Qué mediste de memoria?** Pico de entradas y capacidad de referencias del arreglo de frontera. No bytes totales, ni RSS ni heap JVM completo. BFS reserva N celdas incluso con una frontera pequeña.

**¿Qué cambió de Entrega 2 a 3?** Instrumentación, escenarios, orden intercalado, calentamiento, datos crudos, medianas, validación adicional, discusión y conclusiones. Los tres algoritmos se conservaron.

**¿Qué es reproducible?** Semillas, mapas, código, comandos y datos; las métricas deterministas deben coincidir, los tiempos pueden variar. Las familias son controladas: los mapas abiertos no tienen obstáculos y los desconectados usan una barrera horizontal, aunque varíen sus extremos y la fila de la barrera.
