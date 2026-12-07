# Parchapp — Entrega 3 (final)

**Asignatura:** Estructuras de Datos · Universidad Nacional de Colombia · 2026-2
**Lenguaje:** Java 17 o superior. El núcleo (`core`) no usa librerías externas.
**Interfaces:** app **Android** (versión 0.5.0) y **consola**. Ambas usan el mismo núcleo.

## Participantes

| Nombre | Correo |
|---|---|
| Juan Camilo Gomez Chacon | juagomezch@unal.edu.co |
| Santiago Cortes Espinosa | scortese@unal.edu.co |
| Pablo Alejandro Villa | pvilla@unal.edu.co |

## ¿Qué hace?

Parchapp sirve para descubrir lugares de Bogotá y armar planes en grupo, llamados **parches**.

**¿Qué hacemos hoy?** (app Android)
- Unas preguntas cortas: con quién vas, cuántos son, qué tipo de plan, si quieren tragos, si quieren comer
  y cuánto gastar. Al final muestra los 5 lugares que mejor encajan y por qué (**montículo de máximos**).

**Lugares**
- 68 lugares de Bogotá y alrededores en 10 categorías, con zona, precio y etiquetas.
- Explorar, buscar por nombre (sin importar tildes ni mayúsculas), filtrar por categoría y ordenar por
  nombre, cercanía o categoría.
- Detalle de un lugar y **"Cómo llegar" en Google Maps**. Historial de **vistos recientemente**.

**Parches**
- **Crear** (lugar, título, día, hora y capacidad), **unirse**, **salir** y **cancelar**.
- **Lista de espera**: si está lleno quedas en fila; cuando alguien sale, entra el primero de la fila.
- Estados: abierto, lleno, cancelado y finalizado (cuando pasa la fecha).

**Nuevo en la Entrega 3**
- **Los datos se guardan**: parches creados o cambiados, uniones, lista de espera, historial y la cuenta y
  ubicación elegidas siguen ahí al volver a abrir la app (Android y consola).
- **Búsqueda por id con tabla hash propia** (`TablaHash`), en lugar del recorrido lineal de la Entrega 2.
- **Recomendador más rápido**: el montículo se construye con el método de Floyd, O(n) en vez de O(n log n).
- **Experimentos de rendimiento** reproducibles, con sus resultados y gráficas en `docs/resultados/`.
- Pantalla **"Acerca de y licencias"** y botón para volver a los datos de ejemplo (pestaña Perfil).

**Solo en la consola**
- **Ruta del día**: lugares para visitar en orden, con la distancia de cada tramo.
- **"Ver estructuras de datos"**: muestra los nodos reales de cada lista y cola, el estado de las tablas
  hash (casillas, factor de carga, cadena más larga) y si se cumplen sus invariantes.

> Los lugares, 40 usuarios y los 49 parches iniciales son datos de prueba (los parches se generan con una
> semilla fija). Las coordenadas son aproximadas. Para probar cómo otra persona se une a tu parche, usa
> *Cambiar de cuenta* en Perfil.

## Cómo ejecutar

### Requisitos

- **JDK 17 o superior** (`java -version`). Es lo único que se necesita para la consola, las pruebas y
  los experimentos. Gradle se descarga solo la primera vez a través del *wrapper* (`gradlew`).
- Para la app Android: el SDK de Android (lo instala Android Studio). Ver más abajo.
- Para regenerar las gráficas (opcional): Python 3 con `matplotlib`.

### Consola, pruebas y experimentos

Desde la carpeta `Parchapp/` (en Windows, `gradlew.bat` en vez de `./gradlew`):

```bash
./gradlew :consola:run -q --console=plain                         # la app de consola
./gradlew :consola:run -q --console=plain --args="--simple"       # sin colores ni caracteres especiales
./gradlew :consola:run -q --console=plain --args="--reiniciar"    # borra lo guardado y empieza de cero
./gradlew :core:pruebas                                           # las 68 pruebas automáticas
./gradlew :core:experimentos                                      # experimentos (≈2 min) → docs/resultados/*.csv
python3 docs/resultados/graficas.py                               # gráficas → docs/resultados/figuras/
```

La consola guarda sus datos en `~/.parchapp/datos.txt`. Otras opciones: `--sin-guardar` (no lee ni
escribe el archivo) y `--datos=<ruta>` (usa otro archivo).

Sin Gradle, solo con `javac` (Linux/macOS; en Windows cambiar `:` por `;`):

```bash
javac -encoding UTF-8 -d out --source-path core/src/main/java:consola/src/main/java \
      consola/src/main/java/com/parchapp/Parchapp.java
java -cp out com.parchapp.Parchapp

javac -encoding UTF-8 -d out --source-path core/src/main/java:core/src/test/java \
      core/src/test/java/com/parchapp/pruebas/EjecutarPruebas.java
java -cp out com.parchapp.pruebas.EjecutarPruebas
```

Si la terminal muestra símbolos raros (`?`, `[1;36m`), usen `--simple`. **VS Code**, **IntelliJ IDEA** y
**NetBeans** abren el proyecto directamente como proyecto Gradle.

### App Android

- **Con Android Studio:** abrir la carpeta `Parchapp/` y ejecutar el módulo `app`. Android Studio crea
  `local.properties` con la ruta del SDK, y con eso Gradle incluye el módulo (`settings.gradle`).
- **Desde la terminal** (con el SDK instalado y `local.properties` apuntando a él):

```bash
./gradlew :app:assembleDebug                                      # APK en app/build/outputs/apk/debug/
adb install -r app/build/outputs/apk/debug/app-debug.apk          # instalar en un teléfono conectado
```

Requisitos del teléfono: Android 8.0 (API 26) o superior. Se compila contra la API 36 (Android 16).
Los datos de la app se guardan en su almacenamiento privado (`parchapp-datos.txt`).

## Pruebas

68 pruebas automáticas con un mini framework propio (`MiniTest`), sin JUnit. `./gradlew :core:check`
también las ejecuta y falla si alguna falla.

| Grupo | Qué cubre |
|---|---|
| ListaEnlazada, Cola | vacía, un elemento, varios, extremos, invariantes, merge sort estable |
| Parche, GestorParches | capacidad, repetidos, sobrecupo, lista de espera FIFO, estados, ids |
| Servicios | historial, ruta del día, búsqueda sin tildes, ordenamientos, enlace a Maps |
| MonticuloMax | vacío, repetidos, crecimiento, construcción de Floyd = inserción uno a uno |
| Recomendaciones | etiquetas como bits, filtros, desempates, top-k |
| **TablaHash** | colisiones, reemplazo, redimensionamiento con rehash, hash negativo, 10 000 claves |
| **Persistencia** | ida y vuelta de los 49 parches, títulos con caracteres especiales, archivos dañados o editados que rompen las reglas, parches vencidos |

## Experimentos y resultados

`./gradlew :core:experimentos` mide las operaciones principales con datos sintéticos (semilla fija),
calentamiento previo y la mediana de 11 repeticiones. Escribe un CSV por experimento en
`docs/resultados/` (y `entorno.csv` con la máquina y la JVM usadas). Las figuras están en
`docs/resultados/figuras/`.

| Experimento | Qué compara |
|---|---|
| E1 | Buscar por id: recorrido de la lista contra la tabla hash |
| E2 | Top-5 de n valores: ordenar todo contra montículo insertando contra montículo de Floyd |
| E3 | "¿Qué hacemos hoy?" completo con catálogos de hasta 100 000 lugares |
| E4 | Insertar al inicio: lista enlazada contra arreglo (por qué el historial es una lista) |
| E5 | Merge sort: comparaciones divididas por n·log₂ n |
| E6 | Guardar y cargar el archivo con hasta 30 000 parches |
| E7 | Calidad del hash: polinomial (`String.hashCode`) contra suma de caracteres |
| E8 | Memoria por elemento: arreglo, lista enlazada y tabla hash |

## Organización del código

```
core/       Núcleo en Java puro: no depende de Android ni de la consola
  src/main/java/com/parchapp/
    estructuras/   Nodo, ListaEnlazada, Cola, MonticuloMax, TablaHash (hechas por el equipo)
    dominio/       Lugar, Parche, Usuario, Ubicacion, Categoria, Etiqueta, Compania, EstadoParche, ResultadoUnion
    servicio/      CatalogoLugares, GestorParches, HistorialVistas, RutaDelDia, NavegacionMaps,
                   Preferencias, Recomendador, Recomendacion
    datos/         DatosDemo (datos de demostración), Almacen (guardar y cargar)
  src/test/java/com/parchapp/
    pruebas/       MiniTest y las pruebas automáticas
    experimentos/  Experimentos de rendimiento
consola/    Interfaz de texto: Pantalla, Sesion, App (menú), vistas y Navegador
app/        Aplicación Android: ParchappApp, Estado, Activities, Fragments, Adapters y recursos
docs/       arquitectura.md, decisiones.md, resultados/ (CSV, figuras y graficas.py)
```

**Regla de dependencias:** `consola` y `app` usan `core`; `core` no conoce ninguna interfaz. Dentro de
`core`, `dominio`, `servicio` y `datos` usan `estructuras`, y `estructuras` no depende de nada. Los
diagramas están en [`docs/arquitectura.md`](docs/arquitectura.md).

## Estructuras de datos

Ninguna usa `ArrayList`, `LinkedList`, `HashMap`, `PriorityQueue` ni otra colección de `java.util` para
guardar datos. Análisis completo (tiempo y espacio, peor caso, esperado y amortizado) en el documento
técnico y en [`docs/arquitectura.md`](docs/arquitectura.md).

| Estructura | Dónde se usa | Operaciones principales |
|---|---|---|
| `ListaEnlazada<T>` (primero y último) | catálogo, resultados, todos los parches, participantes, **historial** | insertar al inicio/final O(1); buscar/eliminar O(n); merge sort O(n log n) |
| `Cola<T>` (frente y fin) | **lista de espera** de cada parche, ruta del día | encolar, desencolar, ver frente O(1) |
| `MonticuloMax<T>` (arreglo) | top-5 de **¿Qué hacemos hoy?** | construir (Floyd) Θ(n); extraer máximo O(log n) |
| `TablaHash<K,V>` (encadenamiento) | buscar **lugares, parches y usuarios por id**; cargar el archivo | poner/obtener/eliminar O(1) esperado (α ≤ 0.75), O(n) peor caso; crecer O(1) amortizado |
| Etiquetas como bits (`int`) | filtrar y puntuar en el recomendador | unión, intersección, conteo O(1) |

### Invariantes (se verifican con `invariantesValidos()`)

- Lista y cola: `primero == null ⇔ ultimo == null ⇔ tamano == 0`; el siguiente del último es `null`;
  `tamano` es igual a los nodos alcanzables.
- Montículo: ningún hijo es mayor que su padre; las casillas después de `tamano` son `null`.
- Tabla hash: cada clave está en la casilla `hash mód m`, no hay claves repetidas, `tamano` coincide con
  los nodos y α = n/m ≤ 0.75. El índice por id de `CatalogoLugares` y `GestorParches` tiene los mismos
  elementos que su lista.

## Reglas de los parches

- La capacidad (de 2 a 30) **incluye a quien crea** el parche, que entra como primer participante.
- Nadie puede estar dos veces, ni como participante ni en la lista de espera.
- Al llegar a la capacidad, el parche pasa a **LLENO** y quien quiera entrar va a la lista de espera.
- Si alguien sale, el primero de la lista de espera toma su cupo; si no hay nadie esperando, vuelve a **ABIERTO**.
- Quien crea el parche no puede salirse, pero puede **cancelarlo**. Cuando pasa la fecha queda **FINALIZADO**.
- Las reglas están en `Parche` y `GestorParches`. Al cargar el archivo, cada parche se reconstruye pasando
  por esas mismas reglas, así un archivo editado a mano no puede dejar un parche inválido.

## Estado de implementación

| Función | Estado |
|---|---|
| Explorar, buscar, filtrar y ordenar lugares; detalle y "Cómo llegar" | Implementado |
| Historial de vistos (lista enlazada) | Implementado |
| Crear, unirse, salir y cancelar parches; estados; lista de espera (cola) | Implementado |
| ¿Qué hacemos hoy? (montículo con Floyd y etiquetas) | Implementado |
| Búsqueda por id con tabla hash | Implementado (Entrega 3) |
| Datos guardados entre ejecuciones (Android y consola) | Implementado (Entrega 3) |
| Experimentos de rendimiento | Implementado (Entrega 3) |
| Ruta del día | Implementado en consola (se retiró de Android en la Entrega 2) |
| Google Places, cuentas reales, parches compartidos entre teléfonos | Fuera de alcance (trabajo futuro) |
| Amistades, ranking, reseñas | Fuera de alcance (trabajo futuro) |

## Créditos

- Tipografía de títulos: **DM Serif Display** (Google Fonts), licencia SIL Open Font License 1.1. El
  texto de la licencia está en `licencias/OFL-DM-Serif-Display.txt`.
- Íconos: **Material Symbols Rounded** de Google, licencia Apache 2.0. Cada archivo
  `app/src/main/res/drawable/ic_*.xml` dice de qué ícono viene.
