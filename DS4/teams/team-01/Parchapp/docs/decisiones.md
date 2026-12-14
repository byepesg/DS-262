# Registro de decisiones técnicas

Cada decisión dice qué se eligió, qué alternativas se consideraron y por qué.

## D1 · Núcleo en Java puro con estructuras propias (Entrega 1)

- **Decisión:** toda la lógica vive en `core`, sin dependencias, y los datos se guardan solo en estructuras
  hechas por el equipo.
- **Alternativas:** usar `java.util` (ArrayList, HashMap…); poner la lógica dentro de las pantallas.
- **Motivo:** es el objetivo de la asignatura y permite probar las estructuras y reglas sin Android.

## D2 · Lista enlazada para el historial y los participantes (Entrega 1)

- **Decisión:** `ListaEnlazada` con referencias al primero y al último.
- **Alternativas:** arreglo dinámico.
- **Motivo:** el historial inserta siempre al inicio: Θ(1) en la lista contra Θ(n) en un arreglo, que tiene
  que correr todos los elementos. El experimento E4 lo confirma (con 30 000 inserciones el arreglo tarda
  más de 1 000 veces más).

## D3 · Cola FIFO para la lista de espera (Entrega 1)

- **Decisión:** `Cola` con frente y fin.
- **Alternativas:** lista ordenada por hora de llegada; montículo por prioridad.
- **Motivo:** la regla de negocio es "entra primero quien llegó primero": exactamente FIFO, con encolar y
  desencolar en Θ(1). Un montículo daría O(log n) sin ninguna ventaja.

## D4 · Montículo de máximos para el top-5 (Entrega 2) y construcción de Floyd (Entrega 3)

- **Decisión:** `MonticuloMax` sobre arreglo; desde la Entrega 3 se construye con el método de Floyd.
- **Alternativas:** ordenar todo el catálogo (merge sort, Θ(n log n)); insertar uno por uno en el
  montículo (Θ(n log n)); montículo de mínimos acotado a k (Θ(n log k)).
- **Motivo:** solo se muestran k = 5. Floyd arma el montículo en Θ(n) y luego se extraen 5 en O(k log n).
  En E2, con n = 300 000, ordenar todo hace 9 veces más comparaciones que Floyd (5,08 millones contra 0,56 millones). El montículo acotado a k
  sería igual de bueno asintóticamente para k fijo, pero exige un montículo de mínimos adicional; Floyd
  reutiliza la estructura que ya teníamos.

## D5 · Tabla hash con encadenamiento para buscar por id (Entrega 3)

- **Decisión:** `TablaHash<K,V>` con encadenamiento, índice `(hashCode & 0x7fffffff) mód m`, inserción al
  inicio de la casilla, factor de carga máximo 0.75 y crecimiento al doble con rehash.
- **Alternativas:** seguir con búsqueda lineal (Θ(n)); árbol AVL por id (O(log n) peor caso);
  direccionamiento abierto.
- **Motivo:** las búsquedas por id son por igualdad y no necesitan orden: la hash da O(1) esperado. Un AVL
  solo valdría la pena si hubiera que listar por id en orden o garantizar el peor caso ante un adversario,
  y no es el caso. Se eligió encadenamiento sobre direccionamiento abierto porque permite borrar sin
  lápidas y tolera mejor un α alto. Se usa `String.hashCode` (polinomial) y no una suma de caracteres: E7
  muestra que la suma produce cadenas de miles de claves con los ids "PCH-…".
- **Uso real:** `CatalogoLugares.buscarPorId`, `GestorParches.buscarPorId` y, sobre todo, la carga del
  archivo, donde cada parche nombra su lugar, su creador y sus participantes por id.

## D6 · Persistencia en un archivo de texto propio (Entrega 3)

- **Decisión:** `Almacen` guarda sesión, historial y parches en un archivo de texto UTF-8, una línea por
  registro. Android guarda cada vez que una pantalla se pausa; la consola, después de cada acción.
- **Alternativas:** SQLite/Room en Android; Firebase/Firestore; serialización de Java; JSON con una
  librería.
- **Motivo:** debía funcionar igual en Android y en la consola sin dependencias en `core`. Una base de
  datos haría el trabajo de las estructuras propias; Firebase exige cuentas, red y reglas de seguridad
  (fuera del alcance del semestre); la serialización de Java es frágil ante cambios de clase. El texto es
  legible, se puede probar con `StringReader`/`StringWriter` y se escribe de forma atómica (archivo
  temporal + renombrar).
- **Regla clave:** al cargar, cada parche se reconstruye con el constructor, `unirse` y `cancelar` del
  dominio, así un archivo dañado o editado a mano no puede crear parches con sobrecupo, repetidos o un
  estado incoherente. Si el archivo no se puede usar, se aparta como `.danado` y se arranca con los datos
  de demostración.

## D7 · Lo que queda fuera del semestre

- **Google Places, cuentas reales y parches compartidos entre teléfonos:** requieren claves de API,
  facturación, un servidor y validación atómica de cupos del lado del servidor. Quedan como trabajo
  futuro; la arquitectura los permite porque las pantallas solo hablan con `core`.
- **Tabla hash para los participantes de cada parche:** con una capacidad máxima de 30, recorrer la lista
  cuesta a lo sumo 30 comparaciones; una hash por parche gastaría más memoria que el tiempo que ahorra.
- **AVL para buscar parches por rango de fechas:** útil si hubiera miles de parches y consultas como "los
  de esta semana"; con los volúmenes actuales, recorrer la lista basta.
