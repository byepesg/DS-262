# Pseudocódigo de las estructuras de datos

Pseudocódigo de las operaciones principales de cada estructura propia de `ecg.ml.estructuras`
(más `GrafoDerivaciones`). Es independiente del lenguaje: describe el algoritmo, no la sintaxis Java.
Convenciones: `//` comentario, `←` asignación, `A[i]` acceso por índice, indentación = bloque.

Índice:
1. DynamicArray (lista dinámica)
2. ListaEnlazada (lista doblemente enlazada)
3. CircularQueue (cola circular) y MovingMean (media móvil)
4. MinHeap (montículo de mínimo) y topK
5. TreeNode (árbol binario)
6. MapaHash (tabla hash con encadenamiento)
7. Grafo (lista de adyacencia)
8. UnionFind (conjuntos disjuntos)
9. Kruskal (árbol de expansión mínima)
10. GrafoDerivaciones (correlación + MST de canales)

---

## 1. DynamicArray — lista dinámica

Estado: `array` (arreglo), `len` (nº de elementos), `capacity` (tamaño del arreglo).

```
funcion add(elemento):               // O(1) amortizado
    si len == capacity:
        capacity ← (capacity == 0) ? 1 : capacity * 2
        nuevo ← arreglo de tamaño capacity
        copiar array[0..len-1] en nuevo[0..len-1]   // copia de bloque
        array ← nuevo
    array[len] ← elemento
    len ← len + 1

funcion get(i):                      // O(1)
    si i < 0 o i >= len: error "fuera de rango"
    retornar array[i]

funcion set(i, elemento):            // O(1)
    si 0 <= i < len: array[i] ← elemento

funcion removeIdx(i):                // O(n)
    si i < 0 o i >= len: retornar
    desplazar array[i+1..len-1] una posicion a la izquierda   // copia de bloque
    len ← len - 1
    array[len] ← nulo                // soltar la referencia
```

---

## 2. ListaEnlazada — doblemente enlazada

Nodo: `valor`, `anterior`, `siguiente`. Estado: `cabeza`, `cola`, `tamano`.

```
funcion agregarFinal(v):             // O(1)
    nuevo ← Nodo(v)
    si cola == nulo:
        cabeza ← cola ← nuevo
    si no:
        nuevo.anterior ← cola
        cola.siguiente ← nuevo
        cola ← nuevo
    tamano ← tamano + 1

funcion insertarOrdenado(v, clave):  // O(n) buscar, O(1) enlazar
    k ← clave(v)
    actual ← cabeza
    mientras actual != nulo y clave(actual.valor) <= k:
        actual ← actual.siguiente
    si actual == nulo:       agregarFinal(v)        // va al final
    sino si actual == cabeza: agregarInicio(v)      // va antes que todos
    sino:                                           // va en medio
        nuevo ← Nodo(v)
        previo ← actual.anterior
        nuevo.anterior ← previo ; nuevo.siguiente ← actual
        previo.siguiente ← nuevo ; actual.anterior ← nuevo
        tamano ← tamano + 1

funcion eliminar(v):                 // O(n) buscar, O(1) desenlazar
    actual ← cabeza
    mientras actual != nulo:
        si actual.valor == v:
            desenlazar(actual)
            retornar verdadero
        actual ← actual.siguiente
    retornar falso

funcion desenlazar(n):               // O(1)
    si n.anterior != nulo: n.anterior.siguiente ← n.siguiente  sino: cabeza ← n.siguiente
    si n.siguiente != nulo: n.siguiente.anterior ← n.anterior  sino: cola ← n.anterior
    tamano ← tamano - 1
```

---

## 3. CircularQueue y MovingMean

### CircularQueue — cola circular de capacidad fija

Estado: `data` (arreglo de tamaño fijo `cap`), `head` (índice del más antiguo), `size`.

```
funcion enqueue(x):                  // O(1); error si llena
    si size == cap: error "cola llena"
    data[(head + size) mod cap] ← x
    size ← size + 1

funcion dequeue():                   // O(1); error si vacía
    si size == 0: error "cola vacía"
    x ← data[head]
    data[head] ← nulo
    head ← (head + 1) mod cap
    size ← size - 1
    retornar x

funcion enqueueOverwrite(x):         // O(1): si está llena, descarta el más antiguo
    expulsado ← (size == cap) ? dequeue() : nulo
    enqueue(x)
    retornar expulsado

funcion get(i):                      // O(1): i desde el más antiguo (0)
    retornar data[(head + i) mod cap]
```

### MovingMean — media de los últimos k valores en O(1)

Estado: `q` (CircularQueue de capacidad k), `sum` (suma acumulada).

```
funcion push(x):                     // O(1)
    expulsado ← q.enqueueOverwrite(x)
    si expulsado != nulo: sum ← sum - expulsado
    sum ← sum + x

funcion mean():                      // O(1)
    n ← q.size()
    retornar (n == 0) ? NaN : sum / n
```

---

## 4. MinHeap — montículo de mínimo (heap binario)

Arreglo `a` de entradas. Entrada = (clave, seq, item); `seq` = nº de inserción (desempate FIFO).
Padre de `i`: `(i-1)/2`. Hijos de `i`: `2i+1`, `2i+2`.

```
funcion less(x, y):                  // x menor que y; empate -> menor seq
    c ← comparar(x.clave, y.clave)
    retornar c < 0 o (c == 0 y x.seq < y.seq)

funcion push(item):                  // O(log n)
    a.add( Entrada(clave(item), seq++, item) )
    siftUp(a.len - 1)

funcion pop():                       // O(log n): extrae el mínimo (raíz)
    top ← a[0]
    ultimo ← a[a.len - 1] ; quitar a[a.len - 1]
    si el heap no quedó vacío:
        a[0] ← ultimo
        siftDown(0)
    retornar top.item

// Sube con "patrón de hueco": la entrada que viaja se escribe una sola vez al final.
funcion siftUp(i):
    x ← a[i]
    mientras i > 0:
        padre ← (i - 1) / 2
        si less(x, a[padre]):
            a[i] ← a[padre]          // baja el padre al hueco
            i ← padre
        sino: salir
    a[i] ← x

// Baja eligiendo el menor hijo en cada nivel; una sola escritura final.
funcion siftDown(i):
    x ← a[i] ; n ← a.len
    repetir:
        izq ← 2i + 1
        si izq >= n: salir
        menor ← izq ; hijo ← a[izq]
        der ← izq + 1
        si der < n y less(a[der], hijo): menor ← der ; hijo ← a[der]
        si no less(hijo, x): salir
        a[i] ← hijo
        i ← menor
    a[i] ← x

// Los k elementos de mayor clave, de mayor a menor. O(n log k), memoria O(k).
funcion topK(items, k, clave):
    si k <= 0: retornar vacio
    heap ← MinHeap vacío (ordena por clave ascendente)
    para pos de 0 a |items|-1:
        x ← items[pos]
        si heap.size < k:           heap.push(x)
        sino si clave(x) > heap.peekKey(): heap.replace(x)   // supera al menor de los k -> entra
    // el heap tiene los k mejores en orden ascendente; se invierte para devolver de mayor a menor
    sacar todo del heap a una lista y retornarla invertida
```

---

## 5. TreeNode — árbol binario (del árbol de decisión)

Nodo interno: `caracteristica`, `umbral`, `left`, `right`. Hoja: `conteos[N,S,V,F]`, `caracteristica = -1`.

```
funcion esHoja(nodo):
    retornar nodo.caracteristica == -1

funcion height(nodo):                // altura
    si nodo == nulo: retornar 0
    retornar 1 + max(height(nodo.left), height(nodo.right))

funcion countNodes(nodo):
    si nodo == nulo: retornar 0
    retornar 1 + countNodes(nodo.left) + countNodes(nodo.right)

funcion countLeaves(nodo):
    si nodo == nulo: retornar 0
    si nodo.left == nulo y nodo.right == nulo: retornar 1
    retornar countLeaves(nodo.left) + countLeaves(nodo.right)

// Predecir en el árbol de decisión: bajar hasta una hoja.
funcion predecir(nodo, x):
    mientras no esHoja(nodo):
        si x[nodo.caracteristica] <= nodo.umbral: nodo ← nodo.left
        sino:                                     nodo ← nodo.right
    retornar nodo.conteos        // distribución de clases de la hoja
```

---

## 6. MapaHash — tabla hash con encadenamiento

`buckets`: arreglo; cada bucket es una cadena enlazada de Entrada(clave, valor, siguiente).
Índice de una clave: `(hash(clave) Y 0x7fffffff) mod capacidad`. Factor de carga máx = 0.75.

```
funcion put(clave, valor):           // O(1) medio
    i ← indiceDe(clave)
    para cada e en la cadena buckets[i]:
        si e.clave == clave: e.valor ← valor ; retornar     // ya existía: actualizar
    buckets[i] ← Entrada(clave, valor, buckets[i])          // insertar a la cabeza
    tamano ← tamano + 1
    si tamano > 0.75 * |buckets|: rehash()

funcion get(clave):                  // O(1) medio
    i ← indiceDe(clave)
    para cada e en la cadena buckets[i]:
        si e.clave == clave: retornar e.valor
    retornar nulo

// Contador en una sola pasada del bucket (busca-y-actualiza o inserta).
funcion sumar(clave, delta):
    i ← indiceDe(clave)
    para cada e en la cadena buckets[i]:
        si e.clave == clave: e.valor ← e.valor + delta ; retornar
    buckets[i] ← Entrada(clave, delta, buckets[i])
    tamano ← tamano + 1
    si tamano > 0.75 * |buckets|: rehash()

funcion rehash():                    // O(n): duplica capacidad y reubica
    nuevos ← arreglo de tamaño 2*|buckets|
    para cada cadena en buckets:
        para cada e en la cadena:
            i ← (hash(e.clave) Y 0x7fffffff) mod |nuevos|
            mover e a la cabeza de nuevos[i]
    buckets ← nuevos
```

---

## 7. Grafo — lista de adyacencia (con peso)

Para cada vértice `v`: `adyacencia[v]` (vecinos) y `pesos[v]` (peso de cada arista, mismo índice).

```
funcion agregarArista(u, v, peso):   // O(1); grafo no dirigido
    adyacencia[u].add(v) ; pesos[u].add(peso)
    adyacencia[v].add(u) ; pesos[v].add(peso)
    numeroAristas ← numeroAristas + 1

funcion vecinos(v):                  // O(1)
    retornar adyacencia[v]

// Cada arista una sola vez (para Kruskal): se devuelven solo las u < v.
funcion aristas():                   // O(V + E)
    salida ← lista vacía
    para u de 0 a V-1:
        para k de 0 a |adyacencia[u]|-1:
            v ← adyacencia[u][k]
            si u < v: salida.add( Arista(u, v, pesos[u][k]) )
    retornar salida
```

---

## 8. UnionFind — conjuntos disjuntos

`padre[i]` (padre de i; raíz si `padre[i] == i`), `rango[i]` (cota de altura), `numeroComponentes`.

```
inicializar(n):
    para i de 0 a n-1: padre[i] ← i ; rango[i] ← 0
    numeroComponentes ← n

funcion find(x):                     // casi O(1): con compresión de caminos
    raiz ← x
    mientras padre[raiz] != raiz: raiz ← padre[raiz]
    mientras padre[x] != raiz:       // segunda pasada: colgar todo de la raíz
        sig ← padre[x] ; padre[x] ← raiz ; x ← sig
    retornar raiz

funcion union(a, b):                 // casi O(1): unión por rango
    ra ← find(a) ; rb ← find(b)
    si ra == rb: retornar falso      // ya estaban juntos
    si rango[ra] < rango[rb]: intercambiar ra, rb   // ra = mayor rango
    padre[rb] ← ra
    si rango[ra] == rango[rb]: rango[ra] ← rango[ra] + 1
    numeroComponentes ← numeroComponentes - 1
    retornar verdadero

funcion conectados(a, b):
    retornar find(a) == find(b)
```

---

## 9. Kruskal — árbol de expansión mínima (MST)

```
funcion mst(grafo):                  // O(E log E)
    ordenadas ← grafo.aristas() ordenadas por peso ascendente
    uf ← UnionFind(grafo.numeroVertices)
    arbol ← lista vacía ; total ← 0
    para cada arista (u, v, peso) en ordenadas:
        si uf.union(u, v):           // true si NO formaban ciclo -> se acepta
            arbol.add(arista) ; total ← total + peso
            si |arbol| == V - 1: salir    // MST completo
    conexo ← (V <= 1) o (|arbol| == V - 1)
    retornar (arbol, total, conexo)   // si no es conexo, es un bosque de expansión mínima
```

---

## 10. GrafoDerivaciones — correlación + MST de canales

```
funcion construir(registro):         // grafo completo ponderado de las derivaciones
    n ← registro.numeroCanales ; g ← Grafo(n)
    para i de 0 a n-1:
        a ← muestras del canal i
        para j de i+1 a n-1:
            b ← muestras del canal j
            disimilitud ← 1 - |correlacionPearson(a, b)|
            g.agregarArista(i, j, disimilitud)
    retornar g

funcion arbolMinimo(registro):
    retornar Kruskal.mst( construir(registro) )

funcion correlacionPearson(a, b):    // ignora posiciones con NaN; 0 si no hay varianza
    // 1ª pasada: medias sobre las muestras válidas en ambas señales
    sa ← 0 ; sb ← 0 ; m ← 0
    para i de 0 a min(|a|,|b|)-1:
        si a[i] o b[i] es NaN: continuar
        sa ← sa + a[i] ; sb ← sb + b[i] ; m ← m + 1
    si m < 2: retornar 0
    ma ← sa/m ; mb ← sb/m
    // 2ª pasada: covarianza y varianzas
    cov ← 0 ; va ← 0 ; vb ← 0
    para i de 0 a min(|a|,|b|)-1:
        si a[i] o b[i] es NaN: continuar
        da ← a[i]-ma ; db ← b[i]-mb
        cov ← cov + da*db ; va ← va + da*da ; vb ← vb + db*db
    si va <= 0 o vb <= 0: retornar 0        // alguna señal es constante
    retornar cov / raiz(va * vb)
```
