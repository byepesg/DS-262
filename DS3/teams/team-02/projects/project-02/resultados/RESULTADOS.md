# Resultados medidos (2026-12-12). Maquina: 8 hilos (nproc=8), Rust release (lto fat), rayon activo.

## E1. Correlacion de alertas (DSU + ordenamiento), `correlate()` — mejor de 5, incluye parseo de marcas de tiempo
Comando: `./target/release/examples/bench data/synthetic_N.alerts.json` (crates/curru-core/examples/bench.rs)

| n alertas | incidentes | carga JSON | correlate (ms) | razon vs fila anterior (n x) |
|---|---|---|---|---|
| 848 (real) | 143 | 9.3 ms | 0.8 | — |
| 20 000 | 1 735 | 33 ms | 10.3 | — |
| 200 000 | 17 438 | 308 ms | 131.6 | tiempo x12.8 con n x10 |
| 1 000 000 | 87 423 | 1.51 s | 870.0 | tiempo x6.6 con n x5 |

Lectura (teoria O(n log n) por el sort + O(n a(n)) del DSU): n x10 -> x12.3 esperado para n log n entre 20k y 200k; medido x12.8 (coincide).
n x5 entre 200k y 1M -> x5.6 esperado; medido x6.6 (algo peor: efectos de cache al crecer las tablas). Es UNA medicion por tamano (mejor de 5), sin intervalo; los tamanos y las alertas son sinteticos salvo la fila real.
Pendiente: separar el costo del sort del costo del DSU (E1b), y E2..E7 del PLAN.md.

---
# Resultados de paper_bench (2026-12-12). Mediana de 7 corridas tras 1 de calentamiento. 8 hilos, release lto fat.
Codigo: ~/curru/crates/curru/examples/paper_bench.rs ; salida cruda: ~/curru-dev/paper/crudo/paper_bench.txt y dsu_cadena.txt
Reproducir: `cargo run --release -p curru --example paper_bench -- all data/enterprise-attack.json` (y `-- chain`)
OJO: DSU, trie y AVL son REPLICAS AISLADAS en el benchmark (no el codigo de Curru): la del DSU copia la logica de correlate.rs; el trie y
el AVL son lineas base para comparar. Lo que SI es codigo de Curru: Catalog::load/expand/autocomplete y memory::Index (mem_bench).

## E2 Union-Find (m = 1.5 n uniones aleatorias), ms
| n | halving+rango | halving solo | ingenuo (sin compresion ni rango) |
|---|---|---|---|
| 10 000 | 0.14 | 0.26 | 25.3 (660 saltos/union) |
| 100 000 | 3.20 | 4.40 | 4 661.7 (6 704 saltos/union) |
| 1 000 000 | 154.1 | 141.2 | no medido (O(n^2)) |
| 4 000 000 | 838.6 | 1 481.6 | no medido |
Ingenuo: x184 al pasar de 10^4 a 10^5 (n x10) -> crecimiento ~n^2.3, cuadratico. Con rango+halving: x23 de 10^4 a 10^5 (cache/n log?); casi lineal por tramos.
Cadena adversa (uniones (0,i)): ingenuo 2.8, 12.3, 44.8, 179.8 ms para n=2k,4k,8k,16k (x4 cada vez que n x2 = O(n^2));
saltos 1 997 001 / 7 994 001 / 31 988 001 / 127 976 001 = n(n-1)/2 exacto. Con rango+halving: 0.010, 0.020, 0.039, 0.078 ms (lineal).
HONESTO: en entrada aleatoria con n=1e6, halving solo (141 ms) fue igual o mas rapido que halving+rango (154 ms); con 4e6 el rango SI ayudo (839 vs 1482).
Curru usa path halving (correlate.rs); la ganancia de la union por rango no es uniforme en datos aleatorios, lo que coincide con que el analisis amortizado O(a(n)) es una cota del peor caso.

## E4 Autocompletado: vector ordenado + partition_point (lo que usa Curru) vs trie con HashMap (claves aleatorias de 6-19 letras)
| claves | construir vec | construir trie | consulta vec (us) | consulta trie (us) | resultados iguales |
|---|---|---|---|---|---|
| 1 000 | 0.1 ms | 1.5 ms | 0.14 | 0.43 | si |
| 10 000 | 1.5 | 20.0 | 0.25 | 1.09 | si |
| 100 000 | 28.9 | 230.8 | 0.81 | 4.57 | si |
| 1 000 000 | 684.4 | 2 686.2 | 3.40 | 14.34 | si |
El vector gana 4-8x en construccion y 3-6x en consulta (localidad de cache; el trie con HashMap por nodo dispersa memoria).
Consulta vec crece 24x de 1e3 a 1e6 (n x1000): consistente con O(log n + k), no O(n). Cota del trie O(L+k) no se nota: L<=19 pequeno frente a las constantes.

## E5 Ranking: top-20 por riesgo, ms
| n | sort | par_sort | heap top-20 | select_nth | AVL construir | AVL top-20 | altura AVL | log2 n |
|---|---|---|---|---|---|---|---|---|
| 1 000 | 0.025 | 0.048 | 0.025 | 0.003 | 0.150 | 0.0005 | 12 | 10.0 |
| 10 000 | 0.349 | 0.325 | 0.256 | 0.029 | 2.061 | 0.0005 | 16 | 13.3 |
| 100 000 | 6.679 | 1.817 | 2.536 | 0.496 | 39.771 | 0.0005 | 20 | 16.6 |
| 1 000 000 | 86.455 | 25.336 | 25.551 | 6.655 | 1 244.0 | 0.0006 | 24 | 19.9 |
Altura AVL <= 1.44 log2(n) (24 <= 28.7 con n=1e6). Top-20 del AVL coincide con el de sort (verificado en cada n).
select_nth_unstable (O(n) esperado) es 13x mas rapido que sort a 1e6 y ~4x que par_sort. par_sort solo gana a sort a partir de ~1e5.
El AVL es el peor para calcular el top-k UNA vez (14x mas lento que sort a 1e6) PERO responde top-20 en 0.5 us fijo.
Incremental (n ordenados + 1000 altas, lista siempre ordenada): re-ordenar cada vez 187 ms (n=1e5) vs vector+insercion binaria 16.6 ms vs AVL 41 ms (incluye construir los 1e5).
Conclusion para el informe: Curru ordena UNA vez por consulta (par_sort_by sobre n incidentes) -> arbol no se justifica; seria util solo si la lista se mantuviera viva con altas/bajas.
Aclaracion: mi AVL es recursivo con Box (no optimizado); la comparacion es de orden de magnitud, no de estructura optima.

## E6 Grafo ATT&CK real (Catalog)
Carga + construccion de todo el catalogo: 624 ms (enterprise-attack.json). 706 tecnicas con nombre.
expand() (que ejecuta Dijkstra solo si la tecnica no tiene mitigacion directa + BFS a 2 saltos) para las 706: 414 ms total = 587 us por consulta.
106 de 706 tecnicas necesitaron Dijkstra (ruta a mitigacion); alcance a 2 saltos: medio 298 nodos, maximo 1078.
autocomplete(prefijo, 8): ~7.4 us (prefijos cortos con muchos resultados), 0.8 us con prefijo selectivo ("lateral").
NOTA: el catalogo guarda adj: HashMap<String, Vec<Edge>> con String como clave -> cada arista clona Strings; el interning a u32 que usa correlate.rs NO se aplica aqui (candidato a mejora, a mencionar en Discusion con honestidad).

## E3 Indice TF-IDF (memory::Index, ejemplo mem_bench ya existente)
| casos | busqueda lineal | busqueda con indice | construir indice |
|---|---|---|---|
| 1 000 | 4.0 ms | 0.16 ms | 2.8 ms |
| 10 000 | 42.7 | 0.55 | 26.6 |
| 100 000 | 426.2 | 3.79 | 265.2 |
Lineal crece x10.7 por cada x10 (O(n)); indice x3.4 y x6.9 (paralelo con rayon + filas dispersas). Acelera 112x a 1e5.

## Pendiente de medir: E1b (separar sort y DSU dentro de correlate), memoria (RSS) de interning, analysis.rs iter().find vs HashMap.

## E1b Fases reales de correlate() (CURRU_PROFILE=1, bench sobre sinteticos; ms, una corrida representativa; crudo/correlate_fases.txt)
| fase | n=20k | n=200k | n=1M | % de 1M (suma ~836) |
|---|---|---|---|---|
| timestamps (parse paralelo) | 0.6 | 4.4 | 22.7 | 2.7 |
| intern columns (6 columnas + normalizar) | 4.4 | 58.6 | 406.6 | 48.6 |
| build rows | 0.7 | 6.1 | 31.5 | 3.8 |
| sort (par_sort_by tiempo) | 0.5 | 11.2 | 93.8 | 11.2 |
| link (2 pasadas en 2 hilos + sort pares + union_capped) | 1.0 | 10.2 | 105.3 | 12.6 |
| components (find + agrupar) | 0.5 | 6.1 | 37.2 | 4.4 |
| build incidents (paralelo por grupo) | 1.8 | 26.5 | 119.2 | 14.3 |
| order by risk (par_sort_by riesgo) | 0.3 | 2.8 | 19.7 | 2.4 |
Hallazgo: el interning (hash+normalizacion) es lo MAS caro, no el sort ni el DSU. Tamano de grupos (sintetico): 87 423 incidentes con 1M; el mayor tiene 450 903 hallazgos (IP compartida).
Union-Find (link+components) = ~15 % del total; ordenamiento por tiempo 11 %; ranking por riesgo solo 2.4 %.

## E-INTERN (1 hilo, ms; crudo/intern.txt): pasada "ultimo visto por clave" con ventana
| alertas | claves | a) HashMap<&str> | b) interning + Vec<u32> | c) solo pasada Vec<u32> |
|---|---|---|---|---|
| 100 000 | 10 000 | 7.93 | 4.64 | 0.28 |
| 1 000 000 | 100 000 | 252.28 | 154.33 | 6.96 |
| 1 000 000 | 1 000 | 68.54 | 37.02 | 2.33 |
Mismos pares en a) y b) (comprobado). Interning: 1.7x/1.6x/1.9x mas rapido en total aun pagando la construccion; la pasada sola 28-36x mas rapida.
Curru reutiliza los ids en ip, user, has_sequence, conteos -> el costo de interning se amortiza en varias pasadas (no lo medi separado: dato honesto).

## NOTA IMPORTANTE sobre E2 (DSU): el Dsu real de correlate.rs usa path halving SIN union por rango (parent[rb]=ra). La columna "halving solo" del benchmark es la que replica a Curru.

## E1b-gen: datos de gen_alerts (reproducibles). crates/curru-core/examples/gen_alerts.rs semilla 42; mejor de 5; crudo/correlate_generado.txt
| n | evento_id | incidentes | total ms | internado ms |
|---|---|---|---|---|
| 20 000 | unico | 904 | 30.4 | 22.3 |
| 200 000 | unico | 8 595 | 490.1 | 388.5 |
| 1 000 000 | unico | 42 772 | 3607-3654 | 2876-2994 |
| 1 000 000 | 1000 distintos | 42 468 | 1513 | 841 |
HALLAZGO CLAVE: el tiempo depende de la cardinalidad (d log d del internado). 10^6 alertas: 0.87 s (datos viejos de AEGIS), 1.5 s (1000 eventos), 3.6 s (evento unico por fila).
docs/EVALUATION.md del repo dice 1M en 0.88 s: cierto solo para baja cardinalidad. Informe lo dice asi.
Pruebas: 49 pasan (30 curru + 19 curru-core), 0 fallos (crudo/cargo_test.txt).
