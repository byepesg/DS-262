# Residencias UNAL — Motor Genérico de Asignación Prioritaria (`ResidenciasUNALAbs`)

Sistema de gestión y asignación prioritaria de cupos para el programa de **Residencias Universitarias de la Universidad Nacional de Colombia (UNAL)**, desarrollado como proyecto semestral de la asignatura **Estructuras de Datos (2026-2)**.

## Descripción del Proyecto

La adjudicación de cupos en Residencias UNAL ordena a los solicitantes por vulnerabilidad socioeconómica mediante un puntaje entero en el rango `[0, 100]` (menor puntaje indica mayor prioridad), aplicando desempate determinístico por menor identificador único (`ID`).

El sistema evolucionó de forma incremental a lo largo de tres entregas:

1. **Entrega 1 (MVP):** prototipo funcional en memoria enfocado en la entidad `Estudiante`, respaldado por `HashMap` y `PriorityQueue`.
2. **Entrega 2 (Abstracción y Persistencia):** refactorización hacia un motor genérico reutilizable (`SistemaAsignacion<T>`), historial de auditoría acotado con `ArrayDeque`, persistencia atómica en disco (`.properties`) y exportación segura a `.csv`.
3. **Entrega 3 (Versión Final y Optimización):** sustitución de `PriorityQueue` por una implementación propia de **Montículo Binario Mínimo Indexado** (`MonticuloIndexado<T>`), reduciendo modificaciones y eliminaciones de $O(N)$ a $O(\log N)$, carga masiva desde disco a $\Theta(N)$ (algoritmo de Floyd) y consulta rápida de beneficiarios Top-$K$ a $O(K \log K)$.

---

## Equipo de Trabajo

| Integrante | Correo Institucional |
| :--- | :--- |
| Laura Victoria Flórez Forero | `lflorezf@unal.edu.co` |
| Juan Sebastian Manrique Mesa | `jumanriqueme@unal.edu.co` |
| Jhon Alexander Berdugo Pasachoa | `jberdugop@unal.edu.co` |

- **Institución:** Universidad Nacional de Colombia — Sede Bogotá, Facultad de Ingeniería
- **Asignatura:** Estructuras de Datos (Semestre 2026-2)
- **Docente:** Sebastián Yepes García

---

## Funcionalidades Implementadas y Alcance

La aplicación de consola ofrece **15 opciones operativas**:

1. Registrar estudiante (validando unicidad de ID y rango de puntaje `[0, 100]`).
2. Consultar estudiante por ID en tiempo promedio $\Theta(1)$.
3. Listar todos los estudiantes ordenados por prioridad.
4. Modificar puntaje socioeconómico en $O(\log N)$.
5. Eliminar estudiante por ID en $O(\log N)$.
6. Definir la cantidad de cupos disponibles.
7. Asignar cupos y mostrar beneficiarios y lista de espera.
8. Consultar posición exacta y estado (`BENEFICIARIO` / `EN ESPERA`) por ID.
9. Mostrar únicamente la lista de espera ordenada por prioridad.
10. Mostrar resumen estadístico del sistema (solicitudes, cupos, beneficiarios, espera, cupos libres y puntaje promedio).
11. Mostrar el historial de las últimas 100 operaciones de la sesión (`ArrayDeque`).
12. Guardar solicitudes y cupos de forma atómica (`.properties` con archivo temporal + `ATOMIC_MOVE`).
13. Cargar solicitudes y cupos de forma transaccional (`.properties`, conservando el estado anterior si hay corrupción o duplicados).
14. Exportar reporte tabular en formato `.csv` (UTF-8 con BOM, escape RFC 4180, etiquetas configurables y protección contra *CSV Injection*).
15. Consultar únicamente los $K$ beneficiarios asignados mediante extracción rápida Top-$K$ en $O(K \log K)$.

> **Alcance y limitaciones:** El sistema está diseñado para ejecución local monousuario en consola sobre JVM 21 con persistencia en archivos planos `.properties`. No incluye interfaz gráfica de usuario (GUI), concurrencia multiusuario ni base de datos relacional (elementos declarados como trabajo futuro en el informe técnico).

---

## Estructura del Repositorio

```text
.
├── .gitignore                                     # Exclusiones de Git (target/, temporales, etc.)
├── pom.xml                                        # Configuración Maven (Java 21, JUnit 5, plugins)
├── nbactions.xml                                  # Acciones de ejecución para NetBeans
├── README.md                                      # Documentación del proyecto
├── rendimiento_v3.csv                             # Resultados reproducibles del benchmark V2 vs. V3
├── docs/
│   └── DS3_G5_Proyectov3.pdf                      # Documento técnico final (Entrega 3)
├── ejemplos/
│   ├── datos-demo.properties                      # Archivo de datos de ejemplo para carga (.properties)
│   ├── entrada-archivos.txt                       # Flujo de entrada de prueba para persistencia y exportación
│   └── entrada-demo.txt                           # Flujo de entrada de demostración general
└── src/
    ├── main/java/co/edu/unal/asignacion/
    │   ├── Main.java                              # Interfaz de consola (15 opciones)
    │   ├── GestorAsignacion.java                  # Lógica de dominio Residencias UNAL + historial ArrayDeque
    │   ├── SistemaAsignacion.java                 # Motor genérico abstracto de asignación prioritaria
    │   ├── MonticuloIndexado.java                 # Montículo binario mínimo indexado (ArrayList + HashMap)
    │   ├── Candidato.java                         # Entidad del dominio (ID, nombre, puntaje)
    │   ├── GestorArchivo.java                     # Persistencia atómica (.properties)
    │   ├── ExportadorReporte.java                 # Exportación segura a CSV con etiquetas personalizables
    │   ├── DatosGuardados.java                    # Registro auxiliar para carga de archivos
    │   ├── EstadoSolicitud.java                   # DTO de consulta de posición y estado
    │   ├── Movimiento.java                        # Registro inmutable para el historial de auditoría
    │   ├── ResultadoAsignacion.java               # DTO con listas de asignados y en espera
    │   └── ResumenSistema.java                    # DTO con estadísticas del sistema
    └── test/java/co/edu/unal/asignacion/
        ├── ArchivosTest.java                      # 16 pruebas: persistencia atómica, corrupción y CSV
        ├── EvaluacionRendimiento.java             # Benchmark reproducible V2 vs. V3 (genera rendimiento_v3.csv)
        ├── GestorAsignacionAmpliadoTest.java      # 8 pruebas: estados, resumen, copias defensivas e historial
        ├── GestorAsignacionTest.java              # 6 pruebas: reglas de negocio y desempates
        ├── MainConsolaTest.java                   # 1 prueba de integración de extremo a extremo por consola
        ├── MonticuloIndexadoTest.java             # 4 pruebas: invariantes, Floyd, Top-K y estrés (2 000 ops)
        └── SistemaAsignacionTest.java             # 1 prueba de reutilización del motor genérico
```

---

## Estructuras de Datos y Análisis de Complejidad

Sea $N$ el número de solicitudes registradas, $K = \min(\text{cupos}, N)$ la cantidad de beneficiarios y $L \le 100$ el tamaño máximo del historial:

| Operación | Estructura / Algoritmo | Tiempo Promedio | Espacio Auxiliar | Mejora vs. V2 |
| :--- | :--- | :---: | :---: | :---: |
| `buscarPorId` | `HashMap` + `ArrayList` | $\Theta(1)$ | $\Theta(1)$ | Igual |
| `registrarCandidato` | `MonticuloIndexado` (`flotar`) | $O(\log N)$ | $\Theta(1)$ | Igual |
| `modificarPuntaje` | `MonticuloIndexado` (`reubicar`) | $O(\log N)$ | $\Theta(1)$ | $O(N) \to O(\log N)$ |
| `eliminarCandidato` | `MonticuloIndexado` (`reubicar`) | $O(\log N)$ | $\Theta(1)$ | $O(N) \to O(\log N)$ |
| `restaurarSolicitudes` | Algoritmo de Floyd (*bottom-up*) | $\Theta(N)$ | $\Theta(N)$ | $O(N \log N) \to \Theta(N)$ |
| `listarAsignadosRapido` | Frontera Top-$K$ (`PriorityQueue` auxiliar) | $O(K \log K)$ | $\Theta(K)$ | $O(N \log N) \to O(K \log K)$ |
| `listarPorPuntaje` / `asignarCupos` | *Heapsort* sobre copia defensiva | $\Theta(N \log N)$ | $\Theta(N)$ | Igual |
| `registrarMovimiento` | `ArrayDeque` (buffer circular, $L=100$) | $\Theta(1)$ | $\Theta(1)$ | Igual |

---

## Requisitos y Dependencias

- **Java Development Kit (JDK):** versión **21** o superior.
- **Apache Maven:** versión **3.9+** (gestiona compilación, pruebas y ejecución).
- **Dependencias en producción:** ninguna externa (únicamente biblioteca estándar de Java 21).
- **Dependencias de pruebas:** JUnit Jupiter `5.11.4` (descargada automáticamente por Maven).

Verificación rápida del entorno:

```bash
java -version
mvn -version
```

---

## Compilación y Ejecución

Ubíquese en el directorio donde se encuentra `pom.xml` y ejecute:

### 1. Compilar y ejecutar la suite de pruebas (36 tests)

```bash
mvn clean test
```

### 2. Ejecutar la aplicación interactiva de consola

```bash
mvn exec:java
```

> **Nota para Windows (CMD / PowerShell):** para visualizar tildes correctamente en la terminal de Windows, ejecute previamente `chcp 65001` o lance Maven con `-Dfile.encoding=UTF-8`.

### 3. Generar el paquete JAR ejecutable (opcional)

```bash
mvn clean package
java -cp target/residencias-unalabs-2.0-SNAPSHOT.jar co.edu.unal.asignacion.Main
```

### 4. Reproducir el benchmark comparativo (V2 vs. V3)

```bash
mvn test-compile exec:java -Dexec.classpathScope=test -Dexec.mainClass=co.edu.unal.asignacion.EvaluacionRendimiento
```

Este comando ejecuta el experimento con semilla determinística `Random(262)` (3 iteraciones de calentamiento y mediana de 5 mediciones), imprime la tabla CSV en consola y guarda el archivo `rendimiento_v3.csv`.

---

## Ejemplo de Uso en Consola

Flujo básico de registro, definición de cupos, asignación y consulta de estado (también se incluyen archivos de prueba listos en la carpeta `ejemplos/`):

```text
=== RESIDENCIAS UNAL ===
1. Registrar estudiante
...
15. Consultar únicamente asignados (Top-K rápido)
0. Salir
Seleccione una opción: 1
ID: 30
Nombre completo: Ana
Puntaje socioeconómico (0-100): 5
Estudiante registrado.

Seleccione una opción: 1
ID: 10
Nombre completo: Beto
Puntaje socioeconómico (0-100): 5
Estudiante registrado.

Seleccione una opción: 6
Cantidad de cupos: 1
Cupos configurados.

Seleccione una opción: 7
Cupos configurados: 1

--- BENEFICIARIOS ---
ID: 10 | Nombre: Beto | Puntaje: 5

--- NO BENEFICIARIOS / EN ESPERA ---
ID: 30 | Nombre: Ana | Puntaje: 5
```

*(Ante empate en el puntaje `5`, el sistema adjudica el cupo de forma determinística al ID menor: `10`.)*

---

## Pruebas y Resultados Experimentales

### Suite Automatizada (JUnit 5 / Surefire)

Al ejecutar `mvn clean test`, las **36 pruebas** distribuidas en las 6 clases finalizan con **0 fallos y 0 errores** (tiempo acumulado medido: `0.334 s`), incluyendo una prueba de estrés de `2 000` operaciones aleatorias en `MonticuloIndexadoTest` que valida `verificarInvariantes()` tras cada paso.

### Benchmark Reproducible V2 vs. V3 (`EvaluacionRendimiento.java`)

Medianas en milisegundos medidas sobre JDK 21 para `1 000` modificaciones, `1 000` eliminaciones y consulta de `K = 50` cupos (semilla `Random(262)`):

| $N$ | Mod. V2 (ms) | Mod. V3 (ms) | Elim. V2 (ms) | Elim. V3 (ms) | Asignar Completo (ms) | Top-$K$ ($K=50$) (ms) |
| ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 000 | 0.6568 | 0.5059 | 0.3297 | 0.3357 | 0.6700 | 0.0560 |
| 10 000 | 5.1530 | 0.2579 | 4.6444 | 0.1463 | 5.9433 | 0.0386 |
| 50 000 | 28.2835 | 0.4426 | 27.4023 | 0.2354 | 22.1824 | 0.0519 |
| **Aceleración ($N=50\,000$)** | — | **63.9x** | — | **116.4x** | — | **427.4x** |

---

## Documentación Técnica

El análisis completo de trabajo relacionado, arquitectura, pseudocódigos formales, demostración de complejidad, metodología experimental, gráficas comparativas y discusión se encuentra en el documento técnico final: [`docs/DS3_G5_Proyectov3.pdf`](docs/DS3_G5_Proyectov3.pdf).