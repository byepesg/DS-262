# SISO-UNAL — Entrega 3 (final)

Proyecto semestral de Estructuras de Datos (DS3, grupo 03, 2026-2), **team-07**. Esta es la versión definitiva; continúa las entregas [1](../entrega-01/) y [2](../entrega-02/). El documento técnico está en [`docs/`](docs/).

## Para qué sirve

En la Universidad Nacional, cuando un grupo está lleno no hay lista de espera: el cupo que se libera se lo queda quien recargue primero el sistema. SISO-UNAL simula una inscripción en la que **el cupo liberado va a quien más prioridad tiene**.

- Cada grupo tiene cupo, horario y una lista de espera ordenada por la prioridad oficial (grupo de prelación, PAPA, avance o IPA, que son datos de entrada).
- Cuando alguien cancela, el cupo pasa solo al primero de la lista que pueda tomarlo.
- Las asignaturas pueden tener **prerrequisitos**: sin haberlos aprobado no se puede inscribir ni entrar a la lista de espera.
- No se permiten cruces de horario ni dos grupos de la misma asignatura.
- Al conseguir cupo, el estudiante sale de las demás esperas de esa asignatura.
- En la fase de solo cancelaciones no se inscribe ni se reasigna.
- Sugiere otros grupos cuando uno está lleno y muestra los grupos con más demanda.

## Qué cambió en la Entrega 3

| Cambio | Detalle |
|---|---|
| Prerrequisitos | Plan de estudios como grafo dirigido propio (`DirectedGraph`, `Curriculum`), sin ciclos. BFS para la cadena de prerrequisitos, DFS para detectar ciclos y ordenar el plan. |
| Lista de espera más rápida | El montículo se acompaña de una tabla hash propia (`HashTable`, arreglo de listas enlazadas) con la posición de cada estudiante. |
| Evaluación | 89 pruebas, benchmark de estructuras y simulación con 28.700 estudiantes. |

## Integrantes

- [@BLlontopSec](https://github.com/BLlontopSec)
- [@DfCastilloa](https://github.com/DfCastilloa)
- [@hoverwars](https://github.com/hoverwars)

## Requisitos

- **Java 17 o superior** (JDK, con `javac` y `java`). Comprobar con `javac -version`.
- No hay librerías externas ni herramientas de construcción.
- La simulación usa unos 200 MB de memoria.

## Cómo compilar y ejecutar

Clonar el repositorio y entrar a la carpeta:

```bash
git clone https://github.com/byepesg/DS-262.git
cd DS-262/DS3/teams/team-07/projects/entrega-03
javac -encoding UTF-8 -d out src/*.java tests/*.java
java -cp out Menu
```

| Comando | Qué hace |
|---|---|
| `java -cp out Main` | Demostración guiada de todas las reglas |
| `java -cp out Menu` | Menú interactivo con datos de ejemplo |
| `java -cp out TestRunner` | Pruebas automáticas |
| `java -cp out Benchmark` | Mediciones de las estructuras (cerca de un minuto) |
| `java -cp out Simulation` | Simulación con 28.700 estudiantes |

En Windows, si las tildes salen mal, ejecutar antes `chcp 65001`.

## Cómo usar el menú

Se escribe el número de la opción y se responde cada pregunta. `0` termina.

| Opción | Acción |
|---|---|
| 1, 2 | Ver todos los grupos o uno solo (clave `código-grupo`, por ejemplo `1000004-Gr-1`) |
| 3 | Ver un estudiante: inscripciones, esperas y asignaturas aprobadas |
| 4, 5 | Pedir o cancelar un grupo |
| 6 | Salir de una lista de espera |
| 7 | Sugerir otro grupo de la misma asignatura |
| 8 | Grupos con más demanda |
| 9 | Cambiar de fase (citas, adiciones y cancelaciones, solo cancelaciones) |
| 10, 11 | Ver los prerrequisitos de una asignatura o el orden del plan de estudios |

Datos de ejemplo (el plan de estudios es ficticio): estudiantes `2024101` a `2024107`. Las aprobadas son: Gabriela (`2024106`), Cálculo Diferencial; Hugo (`2024107`), Cálculo Diferencial, Álgebra Lineal y Cálculo Integral.

| Asignatura | Código | Prerrequisitos |
|---|---|---|
| Cálculo Diferencial | 1000004 | — |
| Álgebra Lineal | 1000003 | — |
| Cálculo Integral | 1000005 | 1000004 |
| Cálculo en Varias Variables | 1000006 | 1000005 y 1000003 |

Ejemplo: opción `4`, estudiante `2024101`, grupo `1000005-Gr-1`, respuesta `s`:

```text
Rechazado: no ha aprobado los prerrequisitos.
Le falta aprobar: [1000004 Cálculo Diferencial]
```

La misma solicitud con `2024106` responde `Inscrito.`

## Pruebas

```bash
javac -encoding UTF-8 -d out src/*.java tests/*.java
java -cp out TestRunner
```

Salida esperada al final: `89 pruebas correctas, 0 fallidas`. Si alguna falla, el programa termina con código de error.

Cubren el montículo simple e indexado, la tabla hash (con colisiones forzadas y redimensionamiento), el árbol AVL, el grafo (ciclos, BFS, orden topológico), los horarios, las reglas de inscripción y los prerrequisitos.

## Estructuras de datos y complejidad

Todas están implementadas por el equipo, sin colecciones de `java.util`.

| Estructura | Para qué |
|---|---|
| Montículo binario + tabla hash (`IndexedBinaryHeapPriorityQueue`) | Lista de espera de cada grupo |
| Tabla hash con encadenamiento (`HashTable`) | Posiciones del montículo, adyacencias del grafo, asignaturas aprobadas |
| Grafo dirigido (`DirectedGraph`) | Prerrequisitos |
| Árbol AVL (`AVLTreeDictionary`) | Estudiantes y grupos por código |
| Lista, cola y pila enlazadas | Inscritos y horarios, orden de llegada y BFS, carrito y DFS |

| Operación | Costo promedio |
|---|---|
| Entrar a la espera o sacar al primero | O(log w) |
| ¿Está en la espera? | O(1) (antes O(w)) |
| Salir de la espera | O(log w) (antes O(w)) |
| Revisar prerrequisitos | O(p) |
| Declarar un prerrequisito (revisa ciclos) | O(V + E) |
| Orden del plan de estudios | O(V + E) |
| Buscar estudiante o grupo por código | O(log n) |
| Revisar cruces de horario | O(k) |
| Reporte de los k grupos con más demanda | O(g log k) |

w = personas en espera; p = prerrequisitos directos; V, E = asignaturas y relaciones de prerrequisito; n = estudiantes o grupos; k = grupos inscritos por un estudiante; g = grupos. Los costos promedio suponen que la función hash reparte bien las llaves; en el peor caso las operaciones de la tabla son lineales.

## Resultados principales

Medidos en un AMD Ryzen 5 5600H con OpenJDK 25; las salidas completas están en [`resultados/`](resultados/). Los tiempos cambian según el equipo.

| Espera de 20.000 (por operación) | Montículo | Con tabla hash |
|---|---|---|
| `contains` | 208 µs | 0,02 µs |
| sacar y volver a meter | 131 µs | 0,33 µs |

| Simulación, cupo 100 | Montículo | Con tabla hash |
|---|---|---|
| Citas | 472 ms | 243 ms |
| Adiciones y cancelaciones | 301 ms | 136 ms |

El índice no es gratis: llenar y vaciar una espera sin buscar a nadie tarda cerca del doble (16 ms contra 8 ms con 20.000).

## Limitaciones

- Datos simulados; no hay base de datos, interfaz gráfica ni conexión con el SIA. El menú no permite cargar datos propios.
- El plan de estudios y las asignaturas aprobadas se cargan antes de las inscripciones.
- No se modelan correquisitos, equivalencias ni prerrequisitos alternativos ("A o B"), y no se impide pedir una asignatura ya aprobada.
- No se implementaron el reporte de demanda por asignatura, el conteo de cupos perdidos ni la comparación con la asignación "gana quien recarga primero": quedan como trabajo futuro.

## Referencias

- T. H. Cormen, C. E. Leiserson, R. L. Rivest y C. Stein, *Introduction to Algorithms*, 4.ª ed., MIT Press, 2022.
- M. T. Goodrich, R. Tamassia y M. H. Goldwasser, *Data Structures and Algorithms in Java*, 6.ª ed., Wiley, 2014.

La lista completa está en el documento técnico.

## Declaración de uso de IA

Se usó Claude (Anthropic). En las entregas anteriores propuso e implementó parte del código y de las pruebas. En esta entrega implementó la tabla hash, el montículo indexado, el grafo de prerrequisitos, las pruebas nuevas y los programas de medición, y redactó este README y el documento técnico a partir de las decisiones del equipo. Los integrantes son responsables del contenido y deben poder explicarlo.
