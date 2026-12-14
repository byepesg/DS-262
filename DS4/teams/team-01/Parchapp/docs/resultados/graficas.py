"""Genera las figuras de la Entrega 3 a partir de los CSV de ./gradlew :core:experimentos.

Uso (desde la carpeta Parchapp):  python3 docs/resultados/graficas.py
Requiere Python 3 y matplotlib (pip install matplotlib). Escribe PNG en docs/resultados/figuras/.
"""
import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CARPETA = os.path.dirname(os.path.abspath(__file__))
FIGURAS = os.path.join(CARPETA, "figuras")

# Paleta categórica validada (orden fijo): azul, naranja, aguamarina
AZUL, NARANJA, AGUA = "#257de0", "#f47230", "#00b894"
TEXTO, TEXTO2, REJILLA = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": TEXTO2, "axes.labelcolor": TEXTO,
    "xtick.color": TEXTO2, "ytick.color": TEXTO2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": REJILLA, "grid.linewidth": 0.6, "legend.frameon": False,
    "figure.dpi": 200, "savefig.bbox": "tight",
})


def leer(nombre):
    with open(os.path.join(CARPETA, nombre), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def col(filas, clave, tipo=float):
    return [tipo(f[clave]) for f in filas]


def serie(ax, x, y, color, nombre, marcador="o", rotular=True):
    ax.plot(x, y, color=color, linewidth=2, marker=marcador, markersize=5, label=nombre)
    if not rotular:  # cuando las curvas terminan juntas, basta la leyenda
        return
    ax.annotate(nombre, (x[-1], y[-1]), xytext=(6, 0), textcoords="offset points", va="center",
                fontsize=8, color=TEXTO)


def guardar(fig, nombre):
    fig.savefig(os.path.join(FIGURAS, nombre))
    plt.close(fig)
    print("->", nombre)


def figura_busqueda():
    d = leer("e1_busqueda_por_id.csv")
    n = col(d, "n")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    serie(ax, n, [v / 1000 for v in col(d, "ns_por_busqueda_lista")], AZUL, "ListaEnlazada (recorrido)")
    serie(ax, n, [v / 1000 for v in col(d, "ns_por_busqueda_hash")], NARANJA, "TablaHash", "s")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("n (número de lugares)")
    ax.set_ylabel("µs por búsqueda (escala log)")
    ax.legend(loc="upper left")
    guardar(fig, "f1_busqueda_por_id.png")


def figura_topk():
    d = leer("e2_top_k.csv")
    n = col(d, "n")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    serie(ax, n, col(d, "comp_ordenar_todo"), AZUL, "Merge sort de todo", rotular=False)
    serie(ax, n, col(d, "comp_monticulo_insertando"), NARANJA, "Montículo insertando", "s", rotular=False)
    serie(ax, n, col(d, "comp_monticulo_floyd"), AGUA, "Montículo con Floyd", "^", rotular=False)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("n (valores)")
    ax.set_ylabel("comparaciones para el top-5 (log)")
    ax.legend(loc="upper left")
    guardar(fig, "f2_top_k_comparaciones.png")

    fig, ax = plt.subplots(figsize=(6, 3.4))
    serie(ax, n, [v / 1e6 for v in col(d, "ns_ordenar_todo")], AZUL, "Merge sort de todo", rotular=False)
    serie(ax, n, [v / 1e6 for v in col(d, "ns_monticulo_insertando")], NARANJA, "Montículo insertando", "s", rotular=False)
    serie(ax, n, [v / 1e6 for v in col(d, "ns_monticulo_floyd")], AGUA, "Montículo con Floyd", "^", rotular=False)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("n (valores)")
    ax.set_ylabel("ms para el top-5 (log)")
    ax.legend(loc="upper left")
    guardar(fig, "f3_top_k_tiempo.png")


def figura_recomendador():
    d = leer("e3_recomendador.csv")
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.plot(col(d, "n"), [v / 1e6 for v in col(d, "ns_recomendar")], color=AZUL, linewidth=2, marker="o", markersize=5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("n (lugares en el catálogo)")
    ax.set_ylabel("ms por recomendación (log)")
    guardar(fig, "f4_recomendador.png")


def figura_insertar():
    d = leer("e4_insertar_al_inicio.csv")
    n = col(d, "n")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    serie(ax, n, [v / 1e6 for v in col(d, "ns_total_lista")], AZUL, "ListaEnlazada")
    serie(ax, n, [v / 1e6 for v in col(d, "ns_total_arreglo")], NARANJA, "Arreglo (correr a la derecha)", "s")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("n (inserciones al inicio)")
    ax.set_ylabel("ms en total (log)")
    ax.legend(loc="upper left")
    guardar(fig, "f5_insertar_al_inicio.png")


def figura_mergesort():
    d = leer("e5_merge_sort.csv")
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(col(d, "n"), col(d, "comparaciones_sobre_nlog2n"), color=AZUL, linewidth=2, marker="o", markersize=5)
    ax.set_xscale("log")
    ax.set_ylim(0, 1.2)
    ax.set_xlabel("n (elementos)")
    ax.set_ylabel("comparaciones / (n·log₂ n)")
    guardar(fig, "f6_merge_sort.png")


def figura_persistencia():
    d = leer("e6_persistencia.csv")
    p = col(d, "parches")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    serie(ax, p, [v / 1e6 for v in col(d, "ns_guardar")], AZUL, "Guardar")
    serie(ax, p, [v / 1e6 for v in col(d, "ns_cargar")], NARANJA, "Cargar", "s")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("número de parches en el archivo")
    ax.set_ylabel("ms (log)")
    ax.legend(loc="upper left")
    guardar(fig, "f7_persistencia.png")


def figura_hash():
    d = leer("e7_calidad_hash.csv")
    n = col(d, "n")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    serie(ax, n, col(d, "comparaciones_promedio_suma"), NARANJA, "Suma de caracteres", "s")
    serie(ax, n, col(d, "comparaciones_promedio_polinomial"), AZUL, "Polinomial (String.hashCode)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("n (ids \"PCH-000000\"…)")
    ax.set_ylabel("comparaciones por búsqueda (log)")
    ax.legend(loc="upper left")
    guardar(fig, "f8_calidad_hash.png")


def figura_memoria():
    d = leer("e8_memoria.csv")
    nombres = [f["estructura"] for f in d]
    valores = col(d, "bytes_por_elemento")
    fig, ax = plt.subplots(figsize=(5.4, 2.6))
    barras = ax.barh(nombres, valores, color=AZUL, height=0.5)
    for b, v in zip(barras, valores):
        ax.text(v + 0.6, b.get_y() + b.get_height() / 2, f"{v:.1f} B", va="center", fontsize=8, color=TEXTO)
    ax.set_xlabel("bytes por elemento (sin contar el objeto guardado)")
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    guardar(fig, "f9_memoria.png")


if __name__ == "__main__":
    os.makedirs(FIGURAS, exist_ok=True)
    figura_busqueda()
    figura_topk()
    figura_recomendador()
    figura_insertar()
    figura_mergesort()
    figura_persistencia()
    figura_hash()
    figura_memoria()
