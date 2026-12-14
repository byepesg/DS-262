"""
Benchmark experimental de complejidad temporal y espacial (Entrega 3 - Final).
Contrasta las cotas teoricas frente al comportamiento empirico de:
  1. ColaCircular: encolar/desencolar en Theta(1) y obtener_ventana en Theta(w)
  2. MapeadorHash: insercion/busqueda en O(1) promedio, colisiones y rehashing
  3. ArbolCinematico + ExtractorEscenaPreorden: preorden en Theta(V) y swap en Theta(1)

Ejecutar desde DS4/teams/team-05/projects:
    $env:PYTHONPATH="src"
    .\.venv\Scripts\python.exe tests/benchmark_complejidad.py
"""

import math
import time
import tracemalloc

from ColaCircular import ColaCircular
from arbol_cinematico import ArbolCinematico
from mapeador_hash import MapeadorHash
from nodo_articulacion import NodoArticulacion
from visor_protesis_3d import ExtractorEscenaPreorden


def _medir_memoria_bytes(funcion) -> tuple[object, int]:
    tracemalloc.start()
    resultado = funcion()
    actual, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return resultado, max(actual, pico)


def benchmark_cola_circular() -> None:
    print("\n=== 1. BENCHMARK COLA CIRCULAR (RF-02) ===")
    print(f"{'Capacidad w':>12} | {'Encolar/Des. (us)':>18} | {'Ventana (us)':>14} | {'Memoria (KB)':>13}")
    print("-" * 66)

    for w in (50, 150, 500, 1000, 5000):
        cola, mem_bytes = _medir_memoria_bytes(lambda cap=w: ColaCircular(capacidad=cap))
        assert isinstance(cola, ColaCircular)
        for i in range(w):
            cola.encolar(float(i))

        n_ops = 5000
        t0 = time.perf_counter_ns()
        for i in range(n_ops):
            cola.desencolar()
            cola.encolar(float(i))
        t_ops_us = ((time.perf_counter_ns() - t0) / n_ops) / 1000.0

        n_vent = 500
        t1 = time.perf_counter_ns()
        for _ in range(n_vent):
            cola.obtener_ventana()
        t_vent_us = ((time.perf_counter_ns() - t1) / n_vent) / 1000.0

        print(f"{w:>12d} | {t_ops_us:>18.3f} | {t_vent_us:>14.3f} | {mem_bytes / 1024.0:>13.2f}")


def benchmark_mapeador_hash() -> None:
    print("\n=== 2. BENCHMARK TABLA HASH - MAPEADORMHASH (RF-03) ===")
    print(
        f"{'Canales m':>10} | {'Cap.':>6} | {'Alpha':>6} | {'Rehashes':>8} | "
        f"{'MaxCad':>6} | {'Buscar (us)':>12} | {'Memoria (KB)':>12}"
    )
    print("-" * 78)

    nodo_dummy = NodoArticulacion("TEST", 0.0, 90.0)
    for m in (8, 32, 128, 512, 2048):
        def _construir(total=m):
            mp = MapeadorHash(capacidad_inicial=17)
            for k in range(total):
                mp.registrar_canal(f"EMG_{k}", 10.0, 100.0, nodo_dummy, umbral_ruido=15.0)
            return mp

        mapeador, mem_bytes = _medir_memoria_bytes(_construir)
        assert isinstance(mapeador, MapeadorHash)

        claves = [f"EMG_{k}" for k in range(m)]
        n_busq = 5000
        t0 = time.perf_counter_ns()
        for i in range(n_busq):
            mapeador.procesar_y_actualizar_articulaciones(claves[i % m], 55.0)
        t_busq_us = ((time.perf_counter_ns() - t0) / n_busq) / 1000.0

        print(
            f"{m:>10d} | {mapeador.capacidad:>6d} | {mapeador.factor_de_carga:>6.2f} | "
            f"{mapeador.total_rehashes:>8d} | {mapeador.obtener_longitud_maxima_cadena():>6d} | "
            f"{t_busq_us:>12.3f} | {mem_bytes / 1024.0:>12.2f}"
        )


def _crear_arbol_sintetico(num_dedos: int, falanges_por_dedo: int) -> ArbolCinematico:
    muneca = NodoArticulacion("MUNECA", -45.0, 45.0, max_hijos=1, eje_rotacion="X")
    palma = NodoArticulacion("PALMA", -15.0, 15.0, max_hijos=max(1, num_dedos), eje_rotacion="Z")
    muneca.agregar_hijo(palma)

    for d in range(num_dedos):
        padre = palma
        for f in range(falanges_por_dedo):
            nodo = NodoArticulacion(f"D{d}_F{f}", 0.0, 90.0, max_hijos=1, eje_rotacion="X")
            padre.agregar_hijo(nodo)
            padre = nodo
    return ArbolCinematico(muneca)


def benchmark_arbol_y_extraccion_3d() -> None:
    print("\n=== 3. BENCHMARK ARBOL N-ARIO + EXTRACCION 3D (RF-04 / RF-05) ===")
    print(
        f"{'Nodos V':>8} | {'Preorden (us)':>14} | {'Extrac. 3D (us)':>16} | "
        f"{'Swap (us)':>10} | {'Memoria (KB)':>12}"
    )
    print("-" * 72)

    configuraciones = (
        ("Estandar 17", None),
        ("Sintetico 52", (10, 5)),
        ("Sintetico 102", (20, 5)),
        ("Sintetico 252", (50, 5)),
        ("Sintetico 502", (100, 5)),
    )

    for _etiqueta, params in configuraciones:
        def _construir(cfg=params):
            if cfg is None:
                a = ArbolCinematico.crear_protesis_transradial_estandar()
            else:
                a = _crear_arbol_sintetico(cfg[0], cfg[1])
            e = ExtractorEscenaPreorden(a)
            return a, e

        (arbol, extractor), mem_bytes = _medir_memoria_bytes(_construir)
        v = arbol.contar_nodos()

        n_iter = 300
        acum_preorden_ns = 0
        acum_ext_ns = 0
        acum_swap_ns = 0

        for k in range(n_iter):
            arbol.raiz_muneca.actualizar_angulo(20.0 * math.sin(k * 0.1))
            arbol.actualizar_topologia()
            acum_preorden_ns += arbol.ultimo_tiempo_propagacion_ns

            t0 = time.perf_counter_ns()
            extractor.producir_frame()
            acum_ext_ns += time.perf_counter_ns() - t0
            acum_swap_ns += extractor.ultimo_tiempo_swap_ns

        print(
            f"{v:>8d} | {(acum_preorden_ns / n_iter) / 1000.0:>14.2f} | "
            f"{(acum_ext_ns / n_iter) / 1000.0:>16.2f} | "
            f"{(acum_swap_ns / n_iter) / 1000.0:>10.3f} | "
            f"{mem_bytes / 1024.0:>12.2f}"
        )


if __name__ == "__main__":
    print("Evaluacion Experimental - Sistema sEMG y Simulacion 3D (DS-262 / team-05)")
    benchmark_cola_circular()
    benchmark_mapeador_hash()
    benchmark_arbol_y_extraccion_3d()