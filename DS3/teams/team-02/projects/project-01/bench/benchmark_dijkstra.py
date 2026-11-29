"""Compara dijkstra() con MinHeap propio vs. dijkstra_naive() (busqueda
lineal del minimo), sobre grafos aleatorios dispersos de distintos tamanos.
Guarda resultados en results/benchmark_dijkstra.{csv,txt}.
"""

import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from aegis_ds.graph import Graph  # noqa: E402
from dijkstra_naive import dijkstra_naive  # noqa: E402


def grafo_aleatorio(n_nodos: int, grado_promedio: int, semilla: int) -> Graph:
    rng = random.Random(semilla)
    g = Graph()
    for i in range(n_nodos):
        g.agregar_nodo(i)
    for i in range(n_nodos):
        for _ in range(grado_promedio):
            j = rng.randrange(n_nodos)
            if j != i:
                g.agregar_arista(i, j, peso=rng.uniform(1, 10))
    return g


def medir(func, repeticiones=3):
    tiempos = []
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        func()
        tiempos.append(time.perf_counter() - t0)
    tiempos.sort()
    return tiempos[len(tiempos) // 2]  # mediana


def main():
    tamanos = [100, 500, 1000, 2000, 4000]
    filas = []
    print(f"{'n':>6} {'heap (s)':>12} {'ingenuo (s)':>14}")
    for n in tamanos:
        g = grafo_aleatorio(n, grado_promedio=4, semilla=42)
        t_heap = medir(lambda: g.dijkstra(0))
        # el ingenuo se vuelve muy lento rapido (O(V^2)); se omite para n grande
        t_naive = medir(lambda: dijkstra_naive(g, 0)) if n <= 2000 else None
        filas.append((n, t_heap, t_naive))
        print(f"{n:>6} {t_heap:>12.6f} {t_naive if t_naive is not None else 'omitido':>14}")

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(exist_ok=True)
    with open(out_dir / "benchmark_dijkstra.csv", "w") as f:
        f.write("n,heap_s,naive_s\n")
        for n, t_heap, t_naive in filas:
            f.write(f"{n},{t_heap:.6f},{'' if t_naive is None else f'{t_naive:.6f}'}\n")
    with open(out_dir / "benchmark_dijkstra.txt", "w") as f:
        f.write("Dijkstra con MinHeap propio vs. dijkstra ingenuo (O(V^2))\n")
        f.write("Grafo aleatorio disperso, grado promedio 4, semilla 42\n\n")
        f.write(f"{'n':>6} {'heap (s)':>12} {'ingenuo (s)':>14}\n")
        for n, t_heap, t_naive in filas:
            naive_str = f"{t_naive:.6f}" if t_naive is not None else "omitido (demasiado lento)"
            f.write(f"{n:>6} {t_heap:>12.6f} {naive_str:>14}\n")


if __name__ == "__main__":
    main()
