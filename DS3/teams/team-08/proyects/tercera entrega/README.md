# Hospital Universitario Nacional de Colombia — Asignación prioritaria de camas UCI

Proyecto semestral de Estructuras de Datos (Universidad Nacional de Colombia, 2026-2) — **Entrega 3 (versión final)**.
Informe técnico: `docs/DocumentoTecnico_Entrega3.pdf`.
Al abrir la aplicación aparece una pantalla de bienvenida con el logo del proyecto (insignia azul con cruz de salud y línea de pulso, dibujada con código), que también es el ícono de la ventana.
Evolución de la Entrega 1 («Residencias UNAL»): **misma arquitectura** (ABB propio + HashMap + cola + arreglos dinámicos), aplicada a triaje de camas UCI y ampliada con login, tarjetas NFC, interfaz gráfica, rúbrica de gravedad, validación de campos, persistencia y 180 pruebas.

## Integrantes
- Daniel Poveda
- Daniel Morales
- John Diaz


## Problema
Una UCI tiene pocas camas y más pacientes críticos que cupos. Cada paciente tiene un **índice de gravedad (0–100)**: a menor índice, mayor urgencia. El sistema ordena a los pacientes por prioridad, asigna las N camas a los más urgentes y mantiene la lista de espera, aun cuando el estado clínico cambia (empeoramiento/mejoría) o hay altas.

## Requisitos Java y ejecución
JDK 17 o superior (probado con 21 y 25). Sin Maven ni librerías externas. Desde la carpeta del proyecto:

| Acción | Windows | Linux/Mac |
|---|---|---|
| Interfaz gráfica | `ejecutar.bat` | `./ejecutar.sh` |
| Versión consola | `ejecutar-consola.bat` | `./ejecutar.sh --consola` |
| Pruebas | `pruebas.bat` | `./pruebas.sh` |
| Tiempos (benchmark) | `java -cp out uci.Benchmark` | igual |
| Restaurar datos de ejemplo | `restaurar-datos.bat` | `./restaurar-datos.sh` |

Manual: `javac -encoding UTF-8 -d out src/uci/*.java src/uci/*/*.java pruebas/uci/*.java` y `java -cp out uci.Main`.
**Ejecute siempre desde la carpeta que contiene `data/`.**

## Credenciales de ejemplo
**Funcionarios** (ID + clave; las claves se guardan como `salt$SHA-256`, no en texto plano):

| ID | Clave | Nombre | Cargo |
|---|---|---|---|
| 1010101010 | Uci#2026a | Laura Camila Gómez Rivera | Médica intensivista |
| 1020202020 | Hun2026*b | Andrés Felipe Moreno Díaz | Coordinador de la UCI |
| 1030303030 | Cuidado7!c | Marta Lucía Pardo Rojas | Enfermera jefe |
| 1040404040 | Turno2026d | Julián David Ortiz Peña | Jefe de turno |
| 1050505050 | Admis#2026e | Sandra Milena Herrera Cruz | Auxiliar de admisiones |
| 1060606060 | Morales#2026 | Daniel Morales | Administrador del sistema |
| 1070707070 | Diaz#2026x | John Diaz | Administrador del sistema |
| 1080808080 | Poveda#2026 | Daniel Poveda | Administrador del sistema |

Los ID de los tres integrantes son **ficticios** (no son cédulas reales); pueden cambiarse en `data/funcionarios.csv`.

**Pacientes:** 50 inventados en `data/pacientes.csv`; entran solo con su ID. Ejemplos: `6739875326` (índice 5, con cama UCI-01) y `257151433` (índice 30, en espera). Con 12 camas hay 12 con cama y 38 en espera. Hay empates de índice (15, 25, 30, 40…) para probar el desempate. Los datos son ficticios.

## Funcionalidades
- **Login general:** paciente = solo ID; funcionario = ID + clave (3 intentos, luego bloqueo en la sesión). El ID debe existir en la base de datos correspondiente.
- **Paciente:** consulta su estado, si tiene cama UCI, cuál y dónde, su posición y el índice. No puede modificar nada.
- **Funcionario:** registrar, buscar por ID, actualizar índice, dar de alta, definir camas, ejecutar asignación, listas con cama / en espera.
- **Validación de campos:** ID solo dígitos (5–12); nombre y diagnóstico solo letras y espacios; índice solo dígitos 0–100; camas 1–30. En la GUI el carácter inválido ni siquiera se escribe (`DocumentFilter`); además se valida al enviar.
- **Bases de datos:** `data/*.csv` + `config.properties`; cada operación consulta/guarda ahí (escritura segura con archivo temporal). Si el ID no existe o está repetido se informa.
- **Interfaz gráfica** azul y blanco (Swing) y versión de **consola** con el mismo login.

## Estructuras de datos y complejidad
| Estructura | Tema del curso | Dónde está | Para qué | Costo |
|---|---|---|---|---|
| `ArbolBinarioBusqueda<T>` (**propio**, genérico) y `Nodo<T>` | árboles: terminología, recorridos | `estructuras/` | lista de prioridad ordenada por (índice, ID) | insertar / eliminar / buscar O(h); inorden y altura O(n) |
| `HashMap<String,Paciente>` | tabla hash (adicional al temario) | `SistemaUCI` | existencia y acceso por ID | O(1) promedio |
| `HashMap` (UID↔ID) | tabla hash | `RegistroTarjetas` | tarjeta → persona y persona → tarjeta | O(1) promedio |
| `HashMap` (ID→Funcionario) | tabla hash | `Autenticacion` | validar el ID del funcionario | O(1) promedio |
| `ArrayDeque` como **cola** | colas, arreglo circular | `SistemaUCI.asignar`, `altura()` | camas libres (FIFO); recorrido por niveles | O(1) por operación |
| `ArrayDeque` como **pila** | pilas | `enOrden()` | inorden iterativo sin recursión | O(1) por operación |
| `ArrayList` | arreglos dinámicos, costo amortizado | listados | resultado de `enOrden()`, `conCama()`, `enEspera()` | agregar O(1) amortizado; acceso O(1) |

*h* = altura del árbol: O(log n) con datos aleatorios, O(n) si llegan ordenados. Solo el árbol está implementado desde cero; el resto son clases de `java.util` usadas con su análisis de costo.

| Operación | Costo |
|---|---|
| Registrar | O(h) (+ O(1) hash) |
| Buscar por ID / validar existencia | O(1) promedio |
| Actualizar índice | O(h): sacar con clave vieja, cambiar, reinsertar |
| Dar de alta | O(h) |
| Listar ordenado | O(n) |
| Asignar N camas | O(n + C), C = camas |
| Posición de un paciente | O(n) |

**Por qué un ABB y no un heap:** el heap da el mínimo, pero no permite listar ordenado ni quitar/reubicar a un paciente cualquiera sin estructuras auxiliares. **Por qué (índice, ID):** el índice se repite; el ID desempata y la clave es única. **Por qué además un HashMap:** el ABB está ordenado por (índice, ID), así que no sirve para buscar por ID solo; sin el HashMap esa búsqueda sería O(n).
**Todas las operaciones del árbol son iterativas** (también `eliminar`), por lo que un árbol degenerado de decenas de miles de nodos no desborda la pila.
**Limitación conocida:** el ABB no se balancea (ver el informe, sección de limitaciones).

## Analogía Residencias UNAL → Camas UCI
| Residencias UNAL | Camas UCI | Nota |
|---|---|---|
| Estudiante | Paciente | + diagnóstico y cama |
| puntaje socioeconómico | índice de gravedad | menor = más prioridad |
| cupos N | camas disponibles N | 1–30 |
| `Estudiante.compareTo` (puntaje, ID) | `Paciente.compareTo` (índice, ID) | desempate por ID |
| `SistemaResidencias` | `SistemaUCI` | misma lógica |
| `ArbolBinarioBusqueda` / `Nodo` | igual (genéricos) | |
| modificar puntaje | actualizar índice (cambio de signos vitales) | O(h) |
| eliminar estudiante | alta médica | O(h) |
| asignar cupos | asignar camas | O(n) |
| `Main` | `Main` + GUI + consola | |

`compareTo`: `Integer.compare(indiceGravedad)`; si es 0, `id.compareTo(otro.id)`.

## Caso de uso (verificado ejecutando el código)
Pacientes: Ana Torres 35, Carlos Pérez 12, Laura Gómez 48, Juan Díaz 12, Valentina Ruiz 60, Andrés Mora 22.
1. **Orden:** Carlos(12), Juan(12, empate: gana el ID menor), Andrés(22), Ana(35), Laura(48), Valentina(60). Altura del ABB = 4.
2. **3 camas:** UCI-01 Carlos, UCI-02 Juan, UCI-03 Andrés; el resto en espera.
3. **Valentina empeora 60 → 8:** pasa de la posición 6 a la 1 y recibe la UCI-03; Andrés sale a lista de espera.
4. **Alta de Carlos:** libera la UCI-01, que ocupa Andrés. Ana queda 4.ª de 5, en espera.

## Rúbrica del índice de gravedad
Al registrar un paciente (botón **Calcular índice con la rúbrica**) o al actualizar su índice (botón **Rúbrica**) se abre una ventana con cinco criterios. Cada criterio se califica en cinco niveles: **0** (el estado más grave), **5**, **10**, **15** y **20** (el más estable). El índice es la **suma** (0 a 100); a menor índice, mayor urgencia. Se pulsa «Usar este índice» y el valor pasa al campo.

| Criterio | 0 pts (más grave) | 10 pts | 20 pts (más estable) |
|---|---|---|---|
| Respiratorio | Falla respiratoria grave, ventilación con soporte máximo | Oxígeno de alto flujo o dificultad marcada | Respira sin ayuda ni oxígeno |
| Circulatorio | Shock grave, riesgo de paro | Presión inestable que responde a líquidos | Estable |
| Neurológico | Sin respuesta (coma) | Somnoliento o confuso, responde a la voz | Alerta y orientado |
| Renal y metabólico | Falla renal que requiere diálisis urgente | Alteración moderada | Normal |
| Estado general | Riesgo de muerte inmediato | Inestable, vigilancia continua | Estable y en recuperación |

Lectura rápida: 0–25 muy urgente, 26–50 urgente, 51–75 moderado, 76–100 bajo. **Es una rúbrica académica propia del proyecto, no una escala clínica real** (no reemplaza SOFA ni APACHE II ni el criterio médico).

## Tarjetas NFC con Arduino (ingreso con tarjeta)
Opcional: el sistema funciona igual sin lector (ingreso escribiendo el ID).

**Materiales:** Arduino Uno/Nano/Mega, módulo RC522, tarjetas o llaveros Mifare 13,56 MHz, 7 cables.

**Conexión RC522 → Arduino Uno/Nano** (el RC522 se alimenta solo con **3,3 V**):

| RC522 | Arduino |
|---|---|
| SDA (SS) | D10 |
| SCK | D13 |
| MOSI | D11 |
| MISO | D12 |
| RST | D9 |
| GND | GND |
| 3.3V | 3.3V |
| IRQ | sin conectar |

(Mega: SCK=52, MOSI=51, MISO=50, SDA=53, RST=9.)

**Pasos**
1. En el Arduino IDE: *Herramientas → Administrar bibliotecas →* instalar **MFRC522** (GithubCommunity).
2. Abrir `arduino/lector_nfc/lector_nfc.ino`, elegir la placa y el puerto, y **cargarlo**. En el Monitor Serie (9600) debe salir `LISTO` y, al acercar una tarjeta, `UID:04A3B2C1`.
3. **Cerrar el Monitor Serie** (si queda abierto, ocupa el puerto).
4. Ver el número de puerto (Windows: Administrador de dispositivos → Puertos, por ejemplo `COM3`; Linux: `/dev/ttyUSB0` o `/dev/ttyACM0`) y escribirlo en `data/lector.properties` (`puerto=COM3`) o ejecutar `java -cp out uci.Main --puerto=COM3`.
5. Ingresar como funcionario → **Tarjetas NFC** → escribir el ID de la persona → *Vincular: acercar tarjeta al lector* → acercar la tarjeta. (Sin lector se puede escribir el UID a mano.)
6. En el login, acercar la tarjeta: el **paciente** entra directo y el **funcionario** también (por defecto la tarjeta basta). Si se prefiere exigir la clave, poner `funcionarioConTarjeta=false` en `data/lector.properties`: entonces la tarjeta solo completa el ID y se escribe la clave.

**Cómo funciona:** el Arduino envía una línea `UID:XXXXXXXX` por USB. `LectorTarjetas` la lee sin librerías externas (configura el puerto con `mode`/`stty` y lo lee como archivo). `RegistroTarjetas` guarda la relación en dos `HashMap` (UID→ID e ID→UID): buscar la persona de una tarjeta es O(1) promedio y una tarjeta pertenece a una sola persona. Se guarda en `data/tarjetas.csv`.

**Límites:** el UID de una tarjeta Mifare no es secreto y puede clonarse, por eso, con `funcionarioConTarjeta=true`, quien tenga o copie la tarjeta de un funcionario entra como él. Es una decisión de comodidad para el proyecto académico; en un sistema real se exigiría además la clave (`funcionarioConTarjeta=false`). Cualquier funcionario con sesión puede vincular tarjetas.

## Pruebas y resultados preliminares
- `PruebasSistema`: **88 pruebas** (árbol, incluida la comparación aleatoria contra `java.util.TreeSet` y la eliminación en un árbol degenerado de 50 000 nodos; validaciones, registro/alta/modificación, asignación, seguridad, persistencia y base de ejemplo). Total: **180 pruebas**.
- `PruebasInterfaz`: **21 pruebas** de GUI sin pantalla (filtros de teclado, login, registro, gestión y asignación).
- `PruebasRubrica`: **22 pruebas** (cálculo de la rúbrica, coherencia con `nivelUrgencia`, panel y logo).
- `PruebasTarjetas`: **49 pruebas** (lectura de líneas del Arduino simulada, captura de tarjeta, registro y persistencia de tarjetas, login con tarjeta y vinculación desde el panel). El sketch del Arduino se verificó con el Monitor Serie del IDE (lectura de UID); la lectura desde la aplicación usa el puerto indicado en `data/lector.properties`.
- Nota: ejecuten las pruebas y el benchmark en su computador para obtener sus propios números.

Benchmark (`uci.Benchmark`; una ejecución, JVM 21, 2 CPU, mejor de 3 repeticiones; los tiempos varían entre equipos y sirven como orden de magnitud):

| Datos | n | Altura ABB | log2(n) | Insertar n (ms) | Inorden (ms) | 1000 búsq. por ID con HashMap (µs) | 1000 búsq. por ID recorriendo la lista (µs) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Aleatorios | 1 000 | 21 | 10,0 | 0,5 | 0,08 | 39 | 4 665 |
| Aleatorios | 10 000 | 29 | 13,3 | 3,4 | 0,38 | 42 | 16 024 |
| Aleatorios | 100 000 | 37 | 16,6 | 99,9 | 3,79 | 225 | 519 781 |
| Ya ordenados | 1 000 | 1 000 | 10,0 | 1,5 | 0,04 | 81 | 2 583 |
| Ya ordenados | 5 000 | 5 000 | 12,3 | 37,4 | 0,05 | 56 | 10 217 |
| Ya ordenados | 20 000 | 20 000 | 14,3 | 668,4 | 0,15 | 177 | 21 291 |

Con datos aleatorios la altura crece como O(log n); con datos ordenados el árbol degenera en una lista (altura = n) y insertar n datos pasa a costar O(n²). La búsqueda por ID con `HashMap` casi no depende de n; recorriendo la lista crece linealmente. El informe analiza estos resultados.

## Estado y pendiente
Versión final entregada. Trabajo futuro (fuera del alcance): árbol balanceado (AVL), reportes y estadísticas, historial de cambios por paciente.

## Estructura
```
src/uci/{Main}  modelo/ estructuras/ servicio/ persistencia/ tarjetas/ ui/
pruebas/uci/    PruebasSistema, PruebasInterfaz, PruebasTarjetas, PruebasRubrica, Benchmark
arduino/        lector_nfc/lector_nfc.ino (sketch del lector RC522)
docs/           DocumentoTecnico_Entrega3.pdf (informe técnico) y su fuente .tex
data/           pacientes.csv, funcionarios.csv, config.properties, lector.properties (+ tarjetas.csv al vincular)
data-inicial/   copia de respaldo de la base de ejemplo
```

## Herramientas y declaración de ayuda
- Java (JDK), Swing, `HashMap`, `ArrayDeque` y `ArrayList` de la biblioteca estándar.
- **Asistencia de IA:** se utilizó un asistente de inteligencia artificial (Claude, de Anthropic) como apoyo para diseñar y redactar el código, las pruebas y esta documentación. El equipo revisó, ejecutó y probó el resultado, y todos los integrantes deben poder explicar su funcionamiento.

Aviso: proyecto académico con datos ficticios; no es un sistema clínico real.
