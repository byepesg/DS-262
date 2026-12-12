# Entrega 3 (final) — Curru

**Asignatura:** Estructuras de Datos (2026-2) · **Grupo:** DS3 · **Equipo:** team-02
**Proyecto:** Curru, un asistente de triaje para SOC escrito en Rust. Es la evolución de las entregas anteriores del equipo: SPA (Java, entrega 1) y AEGIS (Python, entrega 2).

## Integrantes

| Integrante | Usuario de GitHub | Contribución |
|---|---|---|
| Johan Adrian Torres Robles | jotorresro | Entrega 1 (SPA, Java), PR #20: sistema de priorización de atención del que parte el proyecto. |
| Esteban Mora Lopez | emoritax | Entrega 2 (AEGIS, Python), PR #38: versión del problema aplicada a seguridad, de la que Curru es la reescritura. |
| Miguel Angel Rodriguez Bohorquez | Maracuya4263 | Entrega 1 rehecha (PR #36). Entrega 3: diseño e implementación de Curru en Rust, experimentos, informe y este paquete. |

Las contribuciones de Johan y Esteban listadas son las que constan en los pull requests públicos de las entregas anteriores; el equipo puede ampliarlas.

## Contenido

```
informe/main.pdf      documento técnico final (8 páginas, 13 secciones del enunciado)
informe/main.tex      fuente LaTeX (IEEEtran; se compila con tectonic o pdfLaTeX)
curru/                código fuente completo (workspace de Rust)
resultados/           salidas crudas de cada experimento y RESULTADOS.md (todas las tablas)
```

## Problema y solución en breve

Un SOC recibe miles de hallazgos por hora. Curru los agrupa en incidentes (componentes conexas con un **Union-Find** con path halving y tope de duración), calcula un riesgo explicable, los ordena y relaciona cada técnica con el grafo de **MITRE ATT&CK** (listas de adyacencia, **Dijkstra** con montículo binario y **BFS**). Usa además *string interning* a `u32`, un vector ordenado con búsqueda binaria para el autocompletado y un índice disperso **TF-IDF** para comparar con casos cerrados.

## Requisitos

- Rust estable (se usó `rustc 1.100.1`) y `cargo`. Linux (probado en Arch).
- Para el catálogo ATT&CK: el archivo STIX público de MITRE (no está en el repositorio por su tamaño):

```bash
cd curru
mkdir -p data
curl -fsSL -o data/enterprise-attack.json \
  https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack-20.1.json
```

No se necesita Wazuh, Qdrant, Neo4j ni un modelo de lenguaje para las pruebas ni para los experimentos de este informe (son opcionales).

## Compilar y probar

```bash
cd curru
cargo build --release --workspace
cargo test --workspace --release
```

**Resultado esperado:** 49 pruebas, 0 fallos (30 en el paquete `curru` y 19 en `curru-core`; ver `resultados/cargo_test.txt`). Incluyen pruebas *golden* de la correlación, casos límite y pruebas de inyección.

## Reproducir los experimentos del informe

Todos se ejecutan desde `curru/`. Las mediciones del informe se hicieron en un AMD Ryzen 5 2400G (8 hilos), 29 GB de RAM, perfil `release` (`lto = "fat"`). Los tiempos absolutos variarán en otra máquina; las **proporciones** son lo comparable.

| Experimento | Comando |
|---|---|
| E2 Union-Find, E4 autocompletado, E6 ranking, E7 grafo, E3 internado | `cargo run --release -p curru --example paper_bench -- all data/enterprise-attack.json` |
| E2b cadena adversa | `cargo run --release -p curru --example paper_bench -- chain` |
| E3 internado (solo) | `cargo run --release -p curru --example paper_bench -- intern` |
| E5 índice TF-IDF | `cargo run --release -p curru --example mem_bench` |
| E1b datos generados | `cargo run --release -p curru-core --example gen_alerts -- 1000000 42 /tmp/g.json` y luego `CURRU_PROFILE=1 cargo run --release -p curru-core --example bench -- /tmp/g.json` |

Notas: `paper_bench all` tarda varios minutos porque incluye la variante ingenua del Union-Find. `gen_alerts` admite un cuarto argumento con el número de eventos distintos (por omisión cada hallazgo trae un `evento_id` único).

## Resultados principales (detalle en el informe y en `resultados/RESULTADOS.md`)

- `correlate()`: $10^6$ hallazgos en 0.87 s (datos de baja cardinalidad) a 3.6 s (un `evento_id` único por hallazgo). La fase más cara es el internado de columnas, no el Union-Find.
- Union-Find ingenuo en la entrada adversa: $n(n-1)/2$ saltos (127 976 001 con $n = 16\,000$); con path halving se mantiene lineal.
- Autocompletado: el vector ordenado consulta 3–6× más rápido que un trie con tablas hash.
- Índice TF-IDF: 112× menos tiempo por búsqueda con $10^5$ casos (426.2 ms → 3.79 ms).
- Top-20 por riesgo: `select_nth_unstable` 13× más rápido que `sort` con $10^6$; un AVL propio no se justifica para este uso.

## Complejidades (resumen; la tabla justificada está en la sección 7 del informe)

| Operación | Estructura | Tiempo | Espacio |
|---|---|---|---|
| `find` | Union-Find (path halving, sin rango) | O(log n) amortizado | Θ(n) |
| Correlación completa | Union-Find + ordenamiento + hash | Θ(n log n) | Θ(n) |
| Internar una columna | HashSet + ordenar + HashMap | O(n + d log d) esperado | Θ(d) |
| Dijkstra / BFS | lista de adyacencia + BinaryHeap / VecDeque | O((V+E) log V) / O(V+E) | Θ(V+E) |
| Autocompletado | vector ordenado | O(L log N + k) | Θ(N) |
| Consulta TF-IDF | filas dispersas | O(F/p + N log N) | Θ(N) |

Supuestos: hash uniforme (caso esperado); `p` hilos de `rayon`; `d` = valores distintos por columna.

## Limitaciones conocidas

- Los experimentos de escala usan datos sintéticos; sólo hay 848 alertas reales.
- Una sola máquina; E1 es la mejor de 5 corridas sin intervalo de confianza (el resto usa la mediana de 7).
- El trie y el AVL medidos son réplicas propias, no versiones optimizadas.
- Los archivos sintéticos de 20 000 / 200 000 / 10⁶ alertas usados en la tabla E1 del informe provienen de herramientas previas (AEGIS) que no se incluyen por su tamaño; `gen_alerts` produce datos equivalentes y reproducibles (E1b).
- No se midió el consumo de memoria ni se comparó Neo4j o Qdrant en rendimiento.

## Referencias y declaración de ayudas

Las referencias completas están en la sección 13 del informe. Se usó Claude (Anthropic), un asistente de inteligencia artificial, como apoyo en la implementación, en el diseño y ejecución de los experimentos y en la redacción; el equipo revisó, ejecutó y comprende el código y las decisiones presentadas.

Curru se distribuye bajo AGPL-3.0-or-later (ver `curru/LICENSE`).
