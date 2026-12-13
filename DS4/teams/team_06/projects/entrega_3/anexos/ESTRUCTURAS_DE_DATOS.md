# Estructuras de datos de la asignatura

Todas las estructuras están implementadas a mano en el paquete `ecg.ml.estructuras`
(`src/main/java/ecg/ml/estructuras/`), **sin usar las colecciones de `java.util`** para su
funcionamiento interno. Cada una se prueba en `ecg.ml.EstructurasTest` comparándola contra la
colección estándar equivalente (misma secuencia de operaciones → mismo resultado).

Resumen:

| Estructura | Clase | Idea en una frase | Dónde se usa en el proyecto |
|---|---|---|---|
| Lista dinámica | `DynamicArray` | Arreglo que crece solo al llenarse. | Listas de picos en Pan-Tompkins; acumular latidos en `Datos`; adyacencia del grafo. |
| Lista enlazada | `ListaEnlazada` | Nodos encadenados; insertar/borrar en medio sin mover el resto. | Anotaciones manuales del visor, ordenadas por tiempo. |
| Cola circular | `CircularQueue` | Cola de tamaño fijo sobre un arreglo en anillo. | Ventana de los últimos *k* intervalos RR. |
| Media móvil | `MovingMean` | Media de los últimos *k* valores en O(1). | Media de los últimos 10 RR al extraer características. |
| Montículo (heap) | `MinHeap` | Siempre devuelve el mínimo primero. | Selección de los *k* latidos más sospechosos (`topK`). |
| Árbol binario | `TreeNode` | Nodo con dos hijos; sin balanceo. | Árbol de decisión del Random Forest. |
| Tabla hash | `MapaHash` | Clave → valor en O(1) medio, colisiones por encadenamiento. | Conteo de latidos por tipo; agrupar componentes en la fusión. |
| Grafo | `Grafo` | Vértices y aristas con lista de adyacencia (con peso). | Detecciones cercanas en el tiempo; grafo de derivaciones. |
| Conjuntos disjuntos | `UnionFind` | Agrupar elementos y preguntar si están juntos, casi O(1). | Componentes conexas del grafo de detecciones = latidos. |
| MST (Kruskal) | `Kruskal` | Árbol de menor peso que conecta todo sin ciclos. | Parentesco entre derivaciones del ECG. |

---

## 1. Lista dinámica — `DynamicArray<T>`

**Qué hace.** Una lista que crece sola, como `ArrayList`. Guarda los elementos en un arreglo normal y
lleva dos números: `len` (cuántos elementos hay de verdad) y `capacity` (tamaño real del arreglo).

**Cómo está implementada.**
- `add`: si el arreglo está lleno (`len == capacity`), crea uno del **doble** de tamaño, copia todo y
  luego escribe el elemento. Costo **O(1) amortizado** (solo O(n) cuando toca duplicar).
- `get` / `set`: acceso directo por índice, O(1).
- `removeIdx` / `remove`: corren a la izquierda los elementos posteriores, O(n).
- Implementa `Iterable`, así que se puede recorrer con `for (T x : lista)`.

**Dónde se usa.** Listas de picos candidatos y refinados en `DetectorPanTompkins`; acumular los
latidos de un registro en `Datos` (no se sabe de antemano cuántos hay); y la lista de vecinos de cada
vértice dentro de `Grafo`.

---

## 2. Lista enlazada — `ListaEnlazada<T>`

**Qué hace.** Guarda los elementos en **nodos** encadenados. A diferencia de `DynamicArray` (un
arreglo), aquí cada elemento vive en su propio nodo con un enlace al anterior y al siguiente
(doblemente enlazada). Su ventaja es **insertar y borrar en medio** en O(1) una vez localizado el
nodo, sin desplazar el resto.

**Cómo está implementada.**
- Punteros a `cabeza` y `cola`; cada `Nodo` tiene `anterior` y `siguiente`.
- `agregarInicio` / `agregarFinal`: enlazan en un extremo, O(1).
- `insertarOrdenado(valor, clave)`: recorre hasta el sitio correcto y enlaza, manteniendo la lista
  ordenada por una clave (O(n) para buscar, O(1) para enlazar).
- `eliminar(valor)`: busca el nodo (O(n)) y lo **desenlaza** arreglando los punteros de sus vecinos
  (O(1)).

**Dónde se usa.** Las **anotaciones manuales** que el usuario crea en el visor se guardan en una
`ListaEnlazada<AnotacionECG>` dentro de `RegistroECG`, ordenada por índice de muestra. El caso de uso
—dar de alta y de baja marcas intercaladas mientras se trabaja— es justo para lo que sirve una lista
enlazada. (En el visor: **Ctrl + doble clic** crea una anotación; **Supr** borra la seleccionada.)

---

## 3. Cola circular — `CircularQueue<T>`

**Qué hace.** Una cola (FIFO) de **capacidad fija** sobre un arreglo tratado como un anillo: cuando
el índice llega al final, vuelve al principio. Útil como ventana deslizante de los últimos *k*
valores.

**Cómo está implementada.**
- Un arreglo de tamaño fijo, un índice `head` (el más antiguo) y un contador `size`.
- La posición de escritura es `(head + size) % capacidad`; al sacar (`dequeue`), `head` avanza con
  módulo. `enqueue` y `dequeue` son O(1).
- `enqueueOverwrite`: si está llena, descarta el más antiguo y mete el nuevo (ventana deslizante).

**Dónde se usa.** Mantener la ventana de los últimos *k* intervalos RR, tanto al construir el dataset
como al clasificar (mismo código en ambas fases).

---

## 4. Media móvil — `MovingMean`

**Qué hace.** Devuelve la media de los últimos *k* números en **O(1)** por actualización, sin volver
a sumar toda la ventana cada vez.

**Cómo está implementada.** Combina una `CircularQueue<Double>` con una **suma acumulada**: al meter
un valor suma, y si expulsa al más antiguo le resta ese. La media es `suma / cantidad`.

**Dónde se usa.** Media de los últimos 10 intervalos RR al extraer características de cada latido.

---

## 5. Montículo de mínimo — `MinHeap<T, K>`

**Qué hace.** Una cola de prioridad: siempre entrega primero el elemento de **menor clave**. Permite
sacar el mínimo o quedarse con los *k* mejores sin ordenar todo.

**Cómo está implementada.**
- Un **heap binario** sobre un `DynamicArray`: el padre del nodo `i` está en `(i-1)/2` y los hijos en
  `2i+1`, `2i+2`. Insertar y extraer reordenan con *sift-up* / *sift-down* en **O(log n)**.
- A igualdad de clave, sale primero el que entró antes (FIFO estable), usando un número de secuencia
  como desempate.
- `topK`: recorre los datos manteniendo un heap de tamaño *k*, O(n log k).

**Dónde se usa.** Seleccionar los *k* latidos más sospechosos y repartir registros en grupos
equilibrados.

---

## 6. Árbol binario — `TreeNode`

**Qué hace.** Un nodo de árbol binario: guarda un valor y enlaces a un hijo izquierdo y uno derecho.
No tiene inserción ni balanceo automáticos; la forma del árbol la decide quien lo construye.

**Cómo está implementada.** Dos tipos de nodo según el uso en el árbol de decisión:
- **Nodo interno**: `caracteristica` (qué variable mira), `umbral` (dónde corta), y dos hijos. La
  rama izquierda es "≤ umbral", la derecha "> umbral".
- **Hoja**: `conteos` por clase `[N, S, V, F]`; `caracteristica = -1` la marca como hoja.

Incluye utilidades recursivas: `height` (altura), `countNodes`, `countLeaves`, `isFull`.

**Dónde se usa.** Cada árbol de decisión del Random Forest (`ArbolDesicion`) es un árbol de
`TreeNode`; predecir es bajar desde la raíz siguiendo las comparaciones hasta una hoja.

---

## 7. Tabla hash — `MapaHash<K, V>`

**Qué hace.** Asocia **claves a valores** con acceso O(1) en media (un diccionario, como `HashMap`).

**Cómo está implementada (encadenamiento).**
- Un arreglo de **buckets**; cada bucket es una pequeña **lista enlazada** de pares (clave, valor).
- La posición de una clave es `(hashCode & 0x7fffffff) % capacidad`. Si dos claves caen en el mismo
  bucket (**colisión**), sus pares conviven en la misma cadena y se busca recorriéndola.
- Cuando el factor de carga (elementos / capacidad) pasa de **0.75**, se duplica la capacidad y se
  reubican los pares (**rehash**) para que las cadenas no se alarguen.
- `sumar(clave, delta)`: atajo para usarlo como contador.

**Dónde se usa.** Contar cuántos latidos hay de cada tipo WFDB (N, L, R, V, A, …) tras detectar
(`ControladorECG.conteoTiposLatido`), y agrupar las detecciones por componente dentro de
`FusionDetecciones`.

---

## 8. Grafo — `Grafo`

**Qué hace.** Representa un conjunto de **vértices** y las **aristas** (conexiones) entre ellos. Es
no dirigido: una arista `u—v` vale en los dos sentidos.

**Cómo está implementada (lista de adyacencia).** Para cada vértice guarda la **lista de sus
vecinos** en un `DynamicArray<Integer>` y, en paralelo, el **peso** de cada arista en otro
`DynamicArray<Double>`. Es eficiente cuando hay pocas aristas por vértice (grafo disperso).
`agregarArista(u, v, peso)` registra `v` en la lista de `u` y `u` en la de `v` (O(1)); `vecinos(v)`
devuelve su lista; `aristas()` devuelve cada arista una sola vez (para Kruskal).

**Dónde se usa.** En la fusión de detecciones multicanal (aristas sin peso, por cercanía temporal) y
en el **grafo de derivaciones** (aristas ponderadas por disimilitud entre canales), que alimenta el
MST de Kruskal.

---

## 9. Conjuntos disjuntos — `UnionFind`

**Qué hace.** Mantiene elementos agrupados y responde rápido a dos cosas: **une** dos grupos
(`union`) y dice si dos elementos **están en el mismo grupo** (`conectados`). Sirve para hallar las
**componentes conexas** de un grafo.

**Cómo está implementada.** Cada grupo es un árbol y cada elemento apunta a su padre; la raíz
identifica al grupo. Dos optimizaciones lo dejan casi en O(1) amortizado por operación:
- **Unión por rango**: al unir, el árbol más bajo cuelga del más alto (no crecen en altura).
- **Compresión de caminos**: al buscar la raíz, se reengancha cada nodo visitado directamente a la
  raíz, aplanando el árbol.

**Dónde se usa.** Junto con `Grafo` en `FusionDetecciones` y dentro de `Kruskal` (sección siguiente).

---

## 10. Árbol de expansión mínima — `Kruskal`

**Qué hace.** Dado un grafo ponderado, halla el **MST**: el subconjunto de aristas que conecta todos
los vértices con el **menor peso total** y **sin ciclos**.

**Cómo está implementado.**
1. Ordena todas las aristas de menor a mayor peso.
2. Las recorre en ese orden y acepta una arista solo si sus extremos **aún no están conectados**
   (si lo están, formaría un ciclo y se descarta). Esa comprobación es `UnionFind.union`, que
   devuelve false cuando ya estaban juntos.
3. Para al reunir `V − 1` aristas. Si el grafo no es conexo, devuelve un bosque (un árbol por
   componente).

Reúne tres piezas propias: `Grafo` (de donde saca las aristas), un orden por peso y `UnionFind` para
evitar ciclos. Es el patrón clásico de Kruskal (ordenar aristas + conjuntos disjuntos).

**Dónde se usa.** Sobre el **grafo de derivaciones** (`ecg.ml.GrafoDerivaciones`): cada derivación es
un vértice y el peso de la arista entre dos es `1 − |correlación de Pearson|` de sus señales (dos
derivaciones casi idénticas → peso ≈ 0). El MST es el **esqueleto de parentesco**: une primero las
derivaciones más parecidas y descarta las conexiones redundantes, lo que ayuda a ver qué canales
aportan información repetida. `GrafoDerivaciones.resumen(registro)` imprime ese árbol.

---

## Grafo + Union-Find en la fusión de detecciones

El ECG se detecta **canal por canal**, así que el mismo latido aparece varias veces (una por canal)
en posiciones casi iguales. Reagruparlas es, exactamente, hallar las **componentes conexas** de un
grafo:

```
1. NODOS       cada detección (canal, índice de muestra) es un vértice.
2. ARISTAS     se une con una arista toda detección a las que caen dentro de la ventana temporal
               (como están ordenadas por tiempo, solo se compara con las siguientes cercanas).
3. COMPONENTES se recorren las aristas uniendo sus extremos con UnionFind; cada conjunto disjunto
               resultante es una componente conexa = un latido físico.
4. LATIDO      de cada componente con suficientes canales distintos (consenso) se toma el índice
               mediano.
```

Este diseño reúne tres estructuras de la asignatura trabajando juntas: el **grafo** (lista de
adyacencia) modela la cercanía, **Union-Find** colapsa lo conectado en componentes, y un **`MapaHash`**
reúne los índices de cada componente por su representante. La función pública
`FusionDetecciones.fusionar(...)` no cambió de firma, y una prueba (`fusionConGrafoEquivaleAlCortePorHueco`,
500 casos aleatorios) confirma que da el mismo resultado que el criterio anterior.

---

## Pruebas

`ecg.ml.EstructurasTest` prueba cada estructura contra su equivalente de `java.util`:

- `DynamicArray` ↔ `ArrayList`
- `ListaEnlazada` ↔ `LinkedList` (y la inserción ordenada)
- `CircularQueue` ↔ `ArrayDeque`; `MovingMean` contra la media directa
- `MinHeap` ↔ `PriorityQueue`; `topK` contra el orden total
- `MapaHash` ↔ `HashMap` (20 000 operaciones con colisiones y rehash)
- `Grafo` + `UnionFind`: lista de adyacencia, componentes conexas y equivalencia entre ambos
- `Kruskal`: MST conocido, bosque si no es conexo, y peso mínimo contra un oráculo (Prim) en 300 grafos
- `GrafoDerivaciones`: correlación de Pearson (casos conocidos, con NaN) y MST que une las señales más parecidas
- `TreeNode`: altura, número de nodos y de hojas

Ejecutar todo: `mvn test` (o `mvn package`, que además genera el JAR).
