"""
Modulo 5 (RF-05): Simulador Grafico 3D de la Protesis Transradial (Version Final).
Autor de modulo: Gestion grafica 3D e integracion (DS-262 / team-05).

Caracteristicas:
- Modelo 3D bionico procedural con iluminacion OpenGL (socket transradial con
  sensores sEMG, palma anatomica con eminencia tenar, falanges biseladas con
  almohadillas palmares, actuadores cilindricos y anillos LED dinamicos).
- Pantalla dividida: Panel lateral 2D con telemetria thread-safe + Visor 3D.
- Controles interactivos: Pausa, Velocidad, Paso de bloque, Modo de Vista
  (Bionica / Hibrida / Esqueleto), Ejes 3D y Centrar Camara.
- 100% libre de dict y set en toda la logica de datos, geometria y UI.
"""

from __future__ import annotations

import math
import os
import sys
import threading
import time
from typing import Callable, Optional

import numpy as np
from arbol_cinematico import ArbolCinematico
from nodo_articulacion import NodoArticulacion


class BufferEscena3D:
    """
    Contenedor preasignado (zero-allocation por frame) para el doble bufer
    Productor-Consumidor. Soporta V articulaciones en espacio Theta(V).
    """

    __slots__ = (
        "pos_segmentos",
        "col_segmentos",
        "pos_articulaciones",
        "col_articulaciones",
        "pos_ejes",
        "col_ejes",
        "rotaciones_nodos",
        "bases_nodos",
        "activaciones_nodos",
        "num_segmentos",
        "num_nodos",
        "num_ejes",
        "num_poses",
        "tiempo_propagacion_ns",
        "tiempo_extraccion_ns",
    )

    def __init__(self, max_nodos: int) -> None:
        max_segmentos = max_nodos * 2
        self.pos_segmentos = np.zeros((max_segmentos * 2, 3), dtype=np.float32)
        self.col_segmentos = np.ones((max_segmentos * 2, 4), dtype=np.float32)

        self.pos_articulaciones = np.zeros((max_nodos + 1, 3), dtype=np.float32)
        self.col_articulaciones = np.ones((max_nodos + 1, 4), dtype=np.float32)

        max_ejes = max_nodos * 3
        self.pos_ejes = np.zeros((max_ejes * 2, 3), dtype=np.float32)
        self.col_ejes = np.ones((max_ejes * 2, 4), dtype=np.float32)

        # Poses globales por nodo en preorden para transformar la malla bionica en GPU
        self.rotaciones_nodos = np.zeros((max_nodos, 3, 3), dtype=np.float32)
        self.bases_nodos = np.zeros((max_nodos, 3), dtype=np.float32)
        self.activaciones_nodos = np.zeros(max_nodos, dtype=np.float32)

        self.num_segmentos: int = 0
        self.num_nodos: int = 0
        self.num_ejes: int = 0
        self.num_poses: int = 0
        self.tiempo_propagacion_ns: int = 0
        self.tiempo_extraccion_ns: int = 0


class ExtractorEscenaPreorden:
    """
    Desacopla la extraccion cinematica en preorden Theta(V) y el doble bufer
    concurrente del backend grafico OpenGL.
    """

    _COLOR_MUNECA = (0.20, 0.72, 0.85, 1.0)
    _COLOR_PALMA = (0.30, 0.58, 0.88, 1.0)
    _COLOR_METACARPO = (0.45, 0.52, 0.62, 0.75)
    _COLOR_FALANGE = (0.85, 0.90, 0.95, 1.0)
    _COLOR_EJE_X = (1.0, 0.25, 0.25, 0.9)
    _COLOR_EJE_Y = (0.25, 1.0, 0.35, 0.9)
    _COLOR_EJE_Z = (0.30, 0.55, 1.0, 0.9)

    def __init__(self, arbol: ArbolCinematico) -> None:
        if arbol is None:
            raise ValueError("El ArbolCinematico no puede ser None.")
        self._arbol = arbol
        self._max_nodos = max(1, arbol.contar_nodos())
        self._lock = threading.Lock()
        self._buf_frontal = BufferEscena3D(self._max_nodos)
        self._buf_trasero = BufferEscena3D(self._max_nodos)
        self._frame_pendiente: bool = False
        self.frames_producidos: int = 0
        self.frames_consumidos: int = 0
        self.ultimo_tiempo_swap_ns: int = 0

    def producir_frame(self) -> None:
        t0 = time.perf_counter_ns()
        buf = self._buf_trasero
        buf.num_segmentos = 0
        buf.num_nodos = 0
        buf.num_ejes = 0
        buf.num_poses = 0
        buf.tiempo_propagacion_ns = self._arbol.ultimo_tiempo_propagacion_ns

        raiz = self._arbol.raiz_muneca
        buf.pos_articulaciones[0] = (raiz.base_x, raiz.base_y, raiz.base_z)
        buf.col_articulaciones[0] = self._COLOR_MUNECA
        buf.num_nodos = 1

        self._poblar_preorden(raiz, None, buf)
        buf.tiempo_extraccion_ns = time.perf_counter_ns() - t0

        t_swap = time.perf_counter_ns()
        with self._lock:
            self._buf_frontal, self._buf_trasero = self._buf_trasero, self._buf_frontal
            self._frame_pendiente = True
            self.frames_producidos += 1
        self.ultimo_tiempo_swap_ns = time.perf_counter_ns() - t_swap

    def consumir_frame(self) -> Optional[tuple]:
        """Retorna la tupla estandar de 8 elementos (compatible con pruebas unitarias)."""
        res = self.consumir_frame_con_poses()
        if res is None:
            return None
        return res[0]

    def consumir_frame_con_poses(self) -> Optional[tuple]:
        """Retorna geometria cinematica + poses 3x3/origen/activacion para mallas 3D."""
        with self._lock:
            if not self._frame_pendiente:
                return None
            buf = self._buf_frontal
            n_seg = buf.num_segmentos * 2
            n_nod = buf.num_nodos
            n_eje = buf.num_ejes * 2
            n_pos = buf.num_poses
            snapshot = (
                buf.pos_segmentos[:n_seg].copy(),
                buf.col_segmentos[:n_seg].copy(),
                buf.pos_articulaciones[:n_nod].copy(),
                buf.col_articulaciones[:n_nod].copy(),
                buf.pos_ejes[:n_eje].copy(),
                buf.col_ejes[:n_eje].copy(),
                buf.tiempo_propagacion_ns,
                buf.tiempo_extraccion_ns,
            )
            poses = (
                buf.rotaciones_nodos[:n_pos].copy(),
                buf.bases_nodos[:n_pos].copy(),
                buf.activaciones_nodos[:n_pos].copy(),
            )
            self._frame_pendiente = False
            self.frames_consumidos += 1
            return snapshot, poses

    def _poblar_preorden(
        self,
        nodo: Optional[NodoArticulacion],
        padre: Optional[NodoArticulacion],
        buf: BufferEscena3D,
    ) -> None:
        if nodo is None:
            return

        bx, by, bz = nodo.base_x, nodo.base_y, nodo.base_z
        ex, ey, ez = nodo.extremo_x, nodo.extremo_y, nodo.extremo_z
        act = self._normalizar_activacion(nodo)

        # Guardar pose global (R 3x3 de matriz_global + origen base) en O(1)
        idx_p = buf.num_poses
        if idx_p < buf.rotaciones_nodos.shape[0]:
            m = nodo.matriz_global.m
            r = buf.rotaciones_nodos[idx_p]
            r[0, 0], r[0, 1], r[0, 2] = m[0], m[1], m[2]
            r[1, 0], r[1, 1], r[1, 2] = m[4], m[5], m[6]
            r[2, 0], r[2, 1], r[2, 2] = m[8], m[9], m[10]
            buf.bases_nodos[idx_p] = (bx, by, bz)
            buf.activaciones_nodos[idx_p] = act
            buf.num_poses += 1

        if padre is not None:
            px, py, pz = padre.extremo_x, padre.extremo_y, padre.extremo_z
            if (bx - px) ** 2 + (by - py) ** 2 + (bz - pz) ** 2 > 1e-4:
                self._agregar_segmento(buf, px, py, pz, bx, by, bz, self._COLOR_METACARPO)

        color_seg = self._color_segmento(nodo)
        self._agregar_segmento(buf, bx, by, bz, ex, ey, ez, color_seg)

        if buf.num_nodos < buf.pos_articulaciones.shape[0]:
            buf.pos_articulaciones[buf.num_nodos] = (ex, ey, ez)
            buf.col_articulaciones[buf.num_nodos] = self._color_desde_t(act)
            buf.num_nodos += 1

        if padre is None or nodo.es_hoja:
            self._agregar_triada(buf, nodo, longitud=12.0)

        for i in range(nodo.num_hijos):
            self._poblar_preorden(nodo.get_hijo(i), nodo, buf)

    @staticmethod
    def _agregar_segmento(
        buf: BufferEscena3D,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        color: tuple[float, float, float, float],
    ) -> None:
        v = buf.num_segmentos * 2
        if v + 1 >= buf.pos_segmentos.shape[0]:
            return
        buf.pos_segmentos[v] = (x0, y0, z0)
        buf.pos_segmentos[v + 1] = (x1, y1, z1)
        buf.col_segmentos[v] = color
        buf.col_segmentos[v + 1] = color
        buf.num_segmentos += 1

    def _agregar_triada(self, buf: BufferEscena3D, nodo: NodoArticulacion, longitud: float) -> None:
        m = nodo.matriz_global.m
        ox, oy, oz = m[3], m[7], m[11]
        self._agregar_eje(buf, ox, oy, oz, ox + m[0] * longitud, oy + m[4] * longitud, oz + m[8] * longitud, self._COLOR_EJE_X)
        self._agregar_eje(buf, ox, oy, oz, ox + m[1] * longitud, oy + m[5] * longitud, oz + m[9] * longitud, self._COLOR_EJE_Y)
        self._agregar_eje(buf, ox, oy, oz, ox + m[2] * longitud, oy + m[6] * longitud, oz + m[10] * longitud, self._COLOR_EJE_Z)

    @staticmethod
    def _agregar_eje(
        buf: BufferEscena3D,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        color: tuple[float, float, float, float],
    ) -> None:
        v = buf.num_ejes * 2
        if v + 1 >= buf.pos_ejes.shape[0]:
            return
        buf.pos_ejes[v] = (x0, y0, z0)
        buf.pos_ejes[v + 1] = (x1, y1, z1)
        buf.col_ejes[v] = color
        buf.col_ejes[v + 1] = color
        buf.num_ejes += 1

    def _color_segmento(self, nodo: NodoArticulacion) -> tuple[float, float, float, float]:
        if nodo.id == "MUNECA":
            return self._COLOR_MUNECA
        if nodo.id == "PALMA":
            return self._COLOR_PALMA
        return self._COLOR_FALANGE

    @staticmethod
    def _normalizar_activacion(nodo: NodoArticulacion) -> float:
        rango = nodo.angulo_maximo - nodo.angulo_minimo
        if rango <= 1e-6:
            return 0.0
        t = (nodo.angulo_actual - nodo.angulo_minimo) / rango
        return max(0.0, min(1.0, t))

    @staticmethod
    def _color_desde_t(t: float) -> tuple[float, float, float, float]:
        return (0.12 + 0.88 * t, 0.86 - 0.44 * t, 0.92 - 0.82 * t, 1.0)


class ConstructorMallaBionica:
    """
    Genera y actualiza en tiempo real las mallas 3D solidas de la protesis bionica
    (chasis facetado + actuadores suaves con anillos LED) sin usar dict ni set.
    """

    # Paleta industrial: fibra de carbono, titanio cepillado, goma palmar y acentos LED
    _COL_CARBONO = (0.20, 0.24, 0.30, 1.0)
    _COL_CARBONO_OSC = (0.13, 0.16, 0.21, 1.0)
    _COL_TITANIO = (0.70, 0.75, 0.82, 1.0)
    _COL_TITANIO_CLARO = (0.82, 0.86, 0.91, 1.0)
    _COL_ACERO = (0.42, 0.48, 0.56, 1.0)
    _COL_PAD_PALMAR = (0.15, 0.18, 0.22, 1.0)
    _COL_LED_REPOSO = (0.12, 0.86, 0.92, 1.0)
    _COL_SENSOR_EMG = (0.18, 0.78, 0.68, 1.0)

    def __init__(self, arbol: ArbolCinematico) -> None:
        # Plantillas locales indexadas en el mismo orden exacto del preorden del arbol
        self._chasis_local_v: list[np.ndarray] = []
        self._chasis_slices: list[tuple[int, int]] = []
        self._juntas_local_v: list[np.ndarray] = []
        self._juntas_slices: list[tuple[int, int]] = []
        self._juntas_mascara_led: list[np.ndarray] = []

        chasis_v_partes: list[np.ndarray] = []
        chasis_f_partes: list[np.ndarray] = []
        chasis_c_partes: list[np.ndarray] = []

        juntas_v_partes: list[np.ndarray] = []
        juntas_f_partes: list[np.ndarray] = []
        juntas_c_partes: list[np.ndarray] = []

        # 1. Pieza estatica en mundo: Socket transradial del antebrazo (y = -68 -> -6)
        sv, sf, sc = self._construir_socket_antebrazo()
        chasis_v_partes.append(sv)
        chasis_f_partes.append(sf)
        chasis_c_partes.append(sc)
        self._offset_estatico_chasis = sv.shape[0]

        # 2. Recorrer el arbol en preorden para crear las piezas de cada articulacion
        nodos_orden: list[NodoArticulacion] = []
        self._recolectar_preorden(arbol.raiz_muneca, nodos_orden)

        offset_c = self._offset_estatico_chasis
        offset_j = 0

        for nodo in nodos_orden:
            cv, cf, cc = self._construir_chasis_nodo(nodo)
            self._chasis_local_v.append(cv)
            self._chasis_slices.append((offset_c, offset_c + cv.shape[0]))
            chasis_v_partes.append(cv)
            chasis_f_partes.append(cf + offset_c)
            chasis_c_partes.append(cc)
            offset_c += cv.shape[0]

            jv, jf, jc, jled = self._construir_junta_nodo(nodo)
            self._juntas_local_v.append(jv)
            self._juntas_slices.append((offset_j, offset_j + jv.shape[0]))
            self._juntas_mascara_led.append(jled)
            juntas_v_partes.append(jv)
            juntas_f_partes.append(jf + offset_j)
            juntas_c_partes.append(jc)
            offset_j += jv.shape[0]

        # Arreglos contiguos preasignados (reutilizados en cada frame a 60 FPS)
        self.chasis_vertices = np.vstack(chasis_v_partes).astype(np.float32)
        self.chasis_faces = np.vstack(chasis_f_partes).astype(np.uint32)
        self.chasis_colors = np.vstack(chasis_c_partes).astype(np.float32)

        self.juntas_vertices = np.vstack(juntas_v_partes).astype(np.float32)
        self.juntas_faces = np.vstack(juntas_f_partes).astype(np.uint32)
        self.juntas_colors = np.vstack(juntas_c_partes).astype(np.float32)

    @classmethod
    def _recolectar_preorden(cls, nodo: Optional[NodoArticulacion], salida: list[NodoArticulacion]) -> None:
        if nodo is None:
            return
        salida.append(nodo)
        for i in range(nodo.num_hijos):
            cls._recolectar_preorden(nodo.get_hijo(i), salida)

    def actualizar_desde_poses(
        self,
        rotaciones: np.ndarray,
        bases: np.ndarray,
        activaciones: np.ndarray,
    ) -> None:
        """Transforma los vertices locales al espacio mundo en O(V) vectorizado."""
        n = min(len(self._chasis_local_v), rotaciones.shape[0])
        for i in range(n):
            rot_t = rotaciones[i].T
            origen = bases[i]

            c0, c1 = self._chasis_slices[i]
            self.chasis_vertices[c0:c1] = self._chasis_local_v[i] @ rot_t + origen

            j0, j1 = self._juntas_slices[i]
            self.juntas_vertices[j0:j1] = self._juntas_local_v[i] @ rot_t + origen

            t = float(activaciones[i])
            color_led = (0.12 + 0.88 * t, 0.86 - 0.44 * t, 0.92 - 0.82 * t, 1.0)
            self.juntas_colors[j0:j1][self._juntas_mascara_led[i]] = color_led

    # ------------------------------------------------------------------
    # Primitivas geometricas watertight con normales salientes verificadas
    # ------------------------------------------------------------------
    @staticmethod
    def _unir_partes(partes: list[tuple[np.ndarray, np.ndarray, np.ndarray]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        vs: list[np.ndarray] = []
        fs: list[np.ndarray] = []
        cs: list[np.ndarray] = []
        offset = 0
        for v, f, c in partes:
            vs.append(v)
            fs.append(f + offset)
            cs.append(c)
            offset += v.shape[0]
        return (
            np.vstack(vs).astype(np.float32),
            np.vstack(fs).astype(np.uint32),
            np.vstack(cs).astype(np.float32),
        )

    @staticmethod
    def _generar_tubo_anillos(
        anillos: list[np.ndarray],
        colores_anillos: list[np.ndarray],
        cerrar_inicio: bool = True,
        cerrar_fin: bool = True,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Construye un solido cerrado conectando anillos ordenados CCW vistos desde +Y."""
        num_anillos = len(anillos)
        n_lados = anillos[0].shape[0]

        verts_list = list(anillos)
        cols_list = list(colores_anillos)
        caras: list[tuple[int, int, int]] = []

        for r in range(num_anillos - 1):
            base_a = r * n_lados
            base_b = (r + 1) * n_lados
            for k in range(n_lados):
                kn = (k + 1) % n_lados
                i0 = base_a + k
                i1 = base_a + kn
                i2 = base_b + k
                i3 = base_b + kn
                caras.append((i0, i1, i3))
                caras.append((i0, i3, i2))

        idx_extra = num_anillos * n_lados
        if cerrar_inicio:
            centro_ini = np.mean(anillos[0], axis=0, keepdims=True)
            col_ini = np.mean(colores_anillos[0], axis=0, keepdims=True)
            verts_list.append(centro_ini)
            cols_list.append(col_ini)
            for k in range(n_lados):
                kn = (k + 1) % n_lados
                caras.append((idx_extra, kn, k))
            idx_extra += 1

        if cerrar_fin:
            centro_fin = np.mean(anillos[-1], axis=0, keepdims=True)
            col_fin = np.mean(colores_anillos[-1], axis=0, keepdims=True)
            verts_list.append(centro_fin)
            cols_list.append(col_fin)
            base_ult = (num_anillos - 1) * n_lados
            for k in range(n_lados):
                kn = (k + 1) % n_lados
                caras.append((idx_extra, base_ult + k, base_ult + kn))

        return (
            np.vstack(verts_list).astype(np.float32),
            np.array(caras, dtype=np.uint32),
            np.vstack(cols_list).astype(np.float32),
        )

    @staticmethod
    def _anillo_elipse_biselada(
        y: float,
        rx: float,
        rz_dorsal: float,
        rz_palmar: float,
        n_lados: int = 12,
        cx: float = 0.0,
        cz: float = 0.0,
        exponente: float = 0.85,
    ) -> np.ndarray:
        """Superelipse ergonomica: permite caras dorsales/palmares diferenciadas."""
        angulos = np.linspace(0.0, 2.0 * math.pi, n_lados, endpoint=False)
        pts = np.zeros((n_lados, 3), dtype=np.float32)
        for k in range(n_lados):
            ca = math.cos(float(angulos[k]))
            sa = -math.sin(float(angulos[k]))  # z negativo = dorsal, z positivo = palmar
            rz = rz_palmar if sa >= 0.0 else rz_dorsal
            sx = math.copysign(abs(ca) ** exponente, ca)
            sz = math.copysign(abs(sa) ** exponente, sa)
            pts[k] = (cx + rx * sx, y, cz + rz * sz)
        return pts

    @staticmethod
    def _colorear_anillo_por_cara(
        anillo: np.ndarray,
        cz_centro: float,
        col_dorsal: tuple[float, float, float, float],
        col_lateral: tuple[float, float, float, float],
        col_palmar: tuple[float, float, float, float],
    ) -> np.ndarray:
        n = anillo.shape[0]
        cols = np.zeros((n, 4), dtype=np.float32)
        for k in range(n):
            dz = float(anillo[k, 2]) - cz_centro
            if dz > 1.8:
                cols[k] = col_palmar
            elif dz < -1.8:
                cols[k] = col_dorsal
            else:
                cols[k] = col_lateral
        return cols

    @classmethod
    def _generar_cilindro_orientado(
        cls,
        p_inicio: tuple[float, float, float],
        p_fin: tuple[float, float, float],
        r_inicio: float,
        r_fin: float,
        color: tuple[float, float, float, float],
        n_lados: int = 10,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Genera un cilindro/cono truncado entre dos puntos 3D cualesquiera."""
        pa = np.array(p_inicio, dtype=np.float64)
        pb = np.array(p_fin, dtype=np.float64)
        eje = pb - pa
        longitud = float(np.linalg.norm(eje))
        if longitud < 1e-5:
            eje = np.array([0.0, 1.0, 0.0], dtype=np.float64)
            longitud = 1.0
        v_dir = eje / longitud
        ref = np.array([0.0, 0.0, 1.0], dtype=np.float64) if abs(v_dir[2]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float64)
        u = np.cross(v_dir, ref)
        u /= float(np.linalg.norm(u))
        w = np.cross(u, v_dir)

        a0 = cls._anillo_elipse_biselada(0.0, r_inicio, r_inicio, r_inicio, n_lados=n_lados, exponente=1.0)
        a1 = cls._anillo_elipse_biselada(longitud, r_fin, r_fin, r_fin, n_lados=n_lados, exponente=1.0)
        c0 = np.tile(np.array(color, dtype=np.float32), (n_lados, 1))
        v, f, c = cls._generar_tubo_anillos([a0, a1], [c0, c0], True, True)

        # Transformacion ortonormal (det = +1)
        rot = np.column_stack((u, v_dir, w)).astype(np.float32)
        v_world = v @ rot.T + pa.astype(np.float32)
        return v_world, f, c

    # ------------------------------------------------------------------
    # Piezas anatomicas y mecanicas de la protesis transradial
    # ------------------------------------------------------------------
    def _construir_socket_antebrazo(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Socket transradial estatico (y = -68 -> -6) con collar de titanio y pods sEMG."""
        n = 16
        # Perfil del encaje protesico: ancho en antebrazo, afinado hacia la muneca
        especs = (
            (-68.0, 31.0, 25.0, 25.0, self._COL_CARBONO_OSC),
            (-62.0, 30.0, 24.0, 24.0, self._COL_CARBONO),
            (-42.0, 26.5, 20.5, 20.5, self._COL_CARBONO),
            (-22.0, 22.5, 16.5, 16.5, self._COL_CARBONO),
            (-12.0, 21.0, 15.0, 15.0, self._COL_TITANIO),
            (-6.5,  19.0, 13.5, 13.5, self._COL_TITANIO_CLARO),
        )
        anillos: list[np.ndarray] = []
        colores: list[np.ndarray] = []
        for y, rx, rzd, rzp, col in especs:
            an = self._anillo_elipse_biselada(y, rx, rzd, rzp, n_lados=n, exponente=0.92)
            anillos.append(an)
            colores.append(np.tile(np.array(col, dtype=np.float32), (n, 1)))

        cuerpo = self._generar_tubo_anillos(anillos, colores, True, True)

        # Dos modulos de electrodos sEMG superficiales en los costados del socket
        pod_izq = self._generar_cilindro_orientado(
            (-26.5, -46.0, 2.0), (-23.0, -24.0, 2.0), 3.2, 3.0, self._COL_SENSOR_EMG, n_lados=8
        )
        pod_der = self._generar_cilindro_orientado(
            (26.5, -46.0, 2.0), (23.0, -24.0, 2.0), 3.2, 3.0, self._COL_SENSOR_EMG, n_lados=8
        )
        # Costilla dorsal de refuerzo en titanio
        costilla = self._generar_cilindro_orientado(
            (0.0, -60.0, -23.5), (0.0, -10.0, -14.8), 3.8, 3.0, self._COL_ACERO, n_lados=8
        )
        return self._unir_partes([cuerpo, pod_izq, pod_der, costilla])

    def _construir_chasis_nodo(self, nodo: NodoArticulacion) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if nodo.id == "MUNECA":
            return self._construir_muneca(nodo.longitud_segmento)
        if nodo.id == "PALMA":
            return self._construir_palma(nodo.longitud_segmento)
        return self._construir_falange(nodo)

    def _construir_muneca(self, longitud: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Cuello mecanico de la muneca con doble actuador y brida superior."""
        n = 14
        especs = (
            (3.0,            14.5, 10.5, 10.5, self._COL_ACERO),
            (longitud * 0.45, 16.5, 11.0, 11.0, self._COL_CARBONO),
            (longitud - 2.0,  20.0, 11.5, 11.5, self._COL_TITANIO),
            (longitud,        19.0, 11.0, 11.0, self._COL_TITANIO_CLARO),
        )
        anillos: list[np.ndarray] = []
        colores: list[np.ndarray] = []
        for y, rx, rzd, rzp, col in especs:
            anillos.append(self._anillo_elipse_biselada(y, rx, rzd, rzp, n_lados=n, exponente=0.82))
            colores.append(np.tile(np.array(col, dtype=np.float32), (n, 1)))
        nucleo = self._generar_tubo_anillos(anillos, colores, True, True)

        # Pistones laterales esteticos de la muneca
        piston_izq = self._generar_cilindro_orientado(
            (-16.5, 2.0, 0.0), (-20.0, longitud - 2.0, 0.0), 3.2, 3.2, self._COL_TITANIO_CLARO, n_lados=10
        )
        piston_der = self._generar_cilindro_orientado(
            (16.5, 2.0, 0.0), (20.0, longitud - 2.0, 0.0), 3.2, 3.2, self._COL_TITANIO_CLARO, n_lados=10
        )
        return self._unir_partes([nucleo, piston_izq, piston_der])

    def _construir_palma(self, longitud: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Carcasa anatomica de la palma (y = 0 -> 69 en marco local de PALMA):
        conecta la muneca con los 4 nudillos superiores y la eminencia tenar del pulgar.
        """
        n = 14
        # (y, cx, cz, rx, rz_dorsal, rz_palmar)
        secciones = (
            (0.0,   0.0, 0.0, 20.5, 10.5, 10.5),
            (10.0, -1.5, 0.5, 24.5, 11.5, 12.0),
            (24.0, -3.5, 1.0, 29.0, 11.5, 13.0),
            (38.0, -3.5, 1.0, 31.5, 11.0, 13.0),
            (52.0, -1.5, 0.5, 30.5, 10.5, 11.5),
            (61.5,  0.0, 0.0, 29.5,  9.5,  9.5),
            (66.5, -2.0, 0.0, 23.0,  8.0,  8.0),
            (69.5, -6.0, 0.0, 13.0,  6.2,  6.2),
        )
        anillos: list[np.ndarray] = []
        colores: list[np.ndarray] = []
        for y, cx, cz, rx, rzd, rzp in secciones:
            an = self._anillo_elipse_biselada(
                y, rx, rzd, rzp, n_lados=n, cx=cx, cz=cz, exponente=0.72
            )
            anillos.append(an)
            colores.append(
                self._colorear_anillo_por_cara(
                    an, cz, self._COL_TITANIO, self._COL_CARBONO, self._COL_PAD_PALMAR
                )
            )
        carcasa = self._generar_tubo_anillos(anillos, colores, True, True)

        # Placa dorsal blindada (en relieve sobre -Z)
        placa_dorsal_anillos = [
            self._anillo_elipse_biselada(14.0, 16.0, 2.5, 2.5, n_lados=10, cx=-1.0, cz=-11.2, exponente=0.65),
            self._anillo_elipse_biselada(36.0, 21.0, 2.8, 2.5, n_lados=10, cx=-1.0, cz=-11.5, exponente=0.65),
            self._anillo_elipse_biselada(54.0, 19.5, 2.4, 2.2, n_lados=10, cx=0.0,  cz=-10.2, exponente=0.65),
        ]
        col_placa = [np.tile(np.array(self._COL_TITANIO_CLARO, dtype=np.float32), (10, 1)) for _ in range(3)]
        placa_dorsal = self._generar_tubo_anillos(placa_dorsal_anillos, col_placa, True, True)

        # Eminencia tenar (puente anatomico hacia la base del pulgar en (-36, 37, 10))
        y_pulgar = longitud - 28.0
        tenar = self._generar_cilindro_orientado(
            (-18.0, 14.0, 5.0), (-36.0, y_pulgar, 10.0), 11.5, 8.8, self._COL_CARBONO, n_lados=12
        )

        # Zocalos mecanicos en los 4 nudillos (alineados con los offsets del ArbolCinematico)
        zocalos = [
            self._generar_cilindro_orientado((-24.0, longitud - 6.0, 0.0), (-24.0, longitud, 0.0), 7.6, 6.8, self._COL_ACERO, 10),
            self._generar_cilindro_orientado((-8.0,  longitud - 3.0, 0.0), (-8.0,  longitud + 4.0, 0.0), 7.8, 7.0, self._COL_ACERO, 10),
            self._generar_cilindro_orientado((8.0,   longitud - 5.0, 0.0), (8.0,   longitud + 1.0, 0.0), 7.5, 6.7, self._COL_ACERO, 10),
            self._generar_cilindro_orientado((24.0,  longitud - 9.0, 0.0), (24.0,  longitud - 4.0, 0.0), 6.4, 5.8, self._COL_ACERO, 10),
        ]

        partes = [carcasa, placa_dorsal, tenar]
        for zoc in zocalos:
            partes.append(zoc)
        return self._unir_partes(partes)

    def _radios_falange(self, nodo: NodoArticulacion) -> tuple[float, float]:
        """Devuelve (radio_base, radio_extremo) con proporciones anatomicas reales."""
        nid = nodo.id
        if nid.startswith("PULGAR"):
            if "PROXIMAL" in nid:
                return (8.0, 7.2)
            if "MEDIA" in nid:
                return (7.1, 6.3)
            return (6.2, 4.6)
        if nid.startswith("MENIQUE"):
            if "PROXIMAL" in nid:
                return (5.8, 5.1)
            if "MEDIA" in nid:
                return (5.0, 4.3)
            return (4.2, 3.1)
        # Indice, medio, anular o generico
        if "PROXIMAL" in nid:
            return (7.0, 6.1)
        if "MEDIA" in nid:
            return (6.0, 5.2)
        return (5.1, 3.8)

    def _construir_falange(self, nodo: NodoArticulacion) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Falange bionica esculpida con armadura dorsal, goma palmar y punta redondeada."""
        L = max(4.0, nodo.longitud_segmento)
        r0, r1 = self._radios_falange(nodo)
        n = 12

        y_ini = min(2.4, L * 0.16)
        anillos: list[np.ndarray] = []
        colores: list[np.ndarray] = []

        if nodo.es_hoja:
            # Falange distal con domo tactil redondeado en la yema
            pasos = (
                (y_ini,     r0 * 0.96, r0 * 0.84, r0 * 0.90),
                (L * 0.35,  r0 * 0.94, r0 * 0.82, r0 * 0.88),
                (L * 0.70,  r1 * 1.05, r1 * 0.88, r1 * 0.94),
                (L * 0.88,  r1 * 0.82, r1 * 0.68, r1 * 0.72),
                (L * 0.98,  r1 * 0.38, r1 * 0.32, r1 * 0.34),
            )
            for y, rx, rzd, rzp in pasos:
                an = self._anillo_elipse_biselada(y, rx, rzd, rzp, n_lados=n, exponente=0.82)
                anillos.append(an)
                colores.append(
                    self._colorear_anillo_por_cara(
                        an, 0.0, self._COL_TITANIO_CLARO, self._COL_CARBONO, self._COL_PAD_PALMAR
                    )
                )
        else:
            y_fin = max(y_ini + 1.5, L - 2.2)
            pasos = (
                (y_ini,                    r0 * 0.94, r0 * 0.84, r0 * 0.88),
                (y_ini + (y_fin - y_ini) * 0.25, r0 * 1.02, r0 * 0.90, r0 * 0.92),
                (y_ini + (y_fin - y_ini) * 0.75, r1 * 1.02, r1 * 0.90, r1 * 0.92),
                (y_fin,                    r1 * 0.92, r1 * 0.82, r1 * 0.86),
            )
            for y, rx, rzd, rzp in pasos:
                an = self._anillo_elipse_biselada(y, rx, rzd, rzp, n_lados=n, exponente=0.76)
                anillos.append(an)
                colores.append(
                    self._colorear_anillo_por_cara(
                        an, 0.0, self._COL_TITANIO, self._COL_CARBONO, self._COL_PAD_PALMAR
                    )
                )

        return self._generar_tubo_anillos(anillos, colores, True, True)

    def _construir_junta_nodo(
        self, nodo: NodoArticulacion
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Construye el actuador cilindrico (tambor de acero + anillos LED de activacion)
        centrado en el origen local (0, 0, 0) y alineado con nodo.eje_rotacion.
        """
        if nodo.id == "MUNECA":
            r_tambor, semi_ancho = 12.5, 19.5
        elif nodo.id == "PALMA":
            r_tambor, semi_ancho = 9.5, 12.5
        else:
            r0, _ = self._radios_falange(nodo)
            r_tambor = r0 * 0.78
            semi_ancho = r0 * 1.06

        n = 14
        # Perfil a lo largo de Y local antes de alinear al eje real: tambor + 2 anillos LED
        an_cuerpo = [
            self._anillo_elipse_biselada(-semi_ancho,        r_tambor * 0.85, r_tambor * 0.85, r_tambor * 0.85, n, exponente=1.0),
            self._anillo_elipse_biselada(-semi_ancho * 0.75, r_tambor,        r_tambor,        r_tambor,        n, exponente=1.0),
            self._anillo_elipse_biselada(semi_ancho * 0.75,  r_tambor,        r_tambor,        r_tambor,        n, exponente=1.0),
            self._anillo_elipse_biselada(semi_ancho,         r_tambor * 0.85, r_tambor * 0.85, r_tambor * 0.85, n, exponente=1.0),
        ]
        col_cuerpo = [np.tile(np.array(self._COL_ACERO, dtype=np.float32), (n, 1)) for _ in range(4)]
        v_c, f_c, c_c = self._generar_tubo_anillos(an_cuerpo, col_cuerpo, True, True)

        # Dos anillos LED laterales que reflejan la activacion EMG del nodo
        r_led = r_tambor * 1.08
        an_led_a = [
            self._anillo_elipse_biselada(-semi_ancho * 0.88, r_led, r_led, r_led, n, exponente=1.0),
            self._anillo_elipse_biselada(-semi_ancho * 0.64, r_led, r_led, r_led, n, exponente=1.0),
        ]
        an_led_b = [
            self._anillo_elipse_biselada(semi_ancho * 0.64, r_led, r_led, r_led, n, exponente=1.0),
            self._anillo_elipse_biselada(semi_ancho * 0.88, r_led, r_led, r_led, n, exponente=1.0),
        ]
        col_led = [np.tile(np.array(self._COL_LED_REPOSO, dtype=np.float32), (n, 1)) for _ in range(2)]
        v_la, f_la, c_la = self._generar_tubo_anillos(an_led_a, col_led, False, False)
        v_lb, f_lb, c_lb = self._generar_tubo_anillos(an_led_b, col_led, False, False)

        v_tot, f_tot, c_tot = self._unir_partes([(v_c, f_c, c_c), (v_la, f_la, c_la), (v_lb, f_lb, c_lb)])

        mascara_led = np.zeros(v_tot.shape[0], dtype=bool)
        mascara_led[v_c.shape[0] :] = True

        # Alinear el eje Y de la primitiva con el eje de rotacion real (rotacion propia det=+1)
        if nodo.eje_rotacion == "X":
            v_rot = np.empty_like(v_tot)
            v_rot[:, 0] = v_tot[:, 1]
            v_rot[:, 1] = -v_tot[:, 0]
            v_rot[:, 2] = v_tot[:, 2]
            v_tot = v_rot
        elif nodo.eje_rotacion == "Z":
            v_rot = np.empty_like(v_tot)
            v_rot[:, 0] = v_tot[:, 0]
            v_rot[:, 1] = -v_tot[:, 2]
            v_rot[:, 2] = v_tot[:, 1]
            v_tot = v_rot

        return v_tot, f_tot, c_tot, mascara_led


class VisorProtesis3D:
    """
    Interfaz grafica 3D con modelo bionico iluminado, panel lateral 2D organizado
    en recuadros estancos y controles interactivos a 60 FPS.
    """

    _VELOCIDADES = (0.25, 0.50, 1.00, 2.00, 4.00)
    _NOMBRES_DEDOS = ("PULGAR", "INDICE", "MEDIO", "ANULAR", "MENIQUE")
    _MODOS_VISTA = ("BIONICA", "HIBRIDA", "ESQUELETO")

    def __init__(self, arbol: ArbolCinematico, fps: float = 60.0) -> None:
        from vispy import app, scene

        self._app = app
        self._scene = scene
        self._arbol = arbol
        self._extractor = ExtractorEscenaPreorden(arbol)
        self._malla = ConstructorMallaBionica(arbol)
        self._hud_lock = threading.Lock()
        self._num_articulaciones = arbol.contar_nodos()
        self._cerrado: bool = False

        # Estado interactivo (UI <-> Hilo EMG)
        self._pausado: bool = False
        self._idx_velocidad: int = 2  # 1.00x
        self._paso_bloque: int = 15
        self._idx_vista: int = 0      # 0=BIONICA, 1=HIBRIDA, 2=ESQUELETO
        self._mostrar_ejes: bool = False

        # Buffers de texto por celda (zero-dict / zero-set)
        self._texto_telemetria: str = "Ciclo: 0 | Canal: - | RMS: 0.00"
        self._texto_tiempo_canal: str = "Tiempo: 00:00.00 s  |  Canal activo: -"
        self._datos_fuerza_dedos: list[str] = ["0.0N (  0%)"] * 5
        self._datos_barra_dedos: list[str] = ["[........]"] * 5
        self._datos_angulos_dedos: list[str] = ["P:  0°  M:  0°  D:  0° "] * 5
        self._texto_movimiento: str = "Reposo / Sosteniendo postura"

        self._canvas = scene.SceneCanvas(
            title="Simulacion Cinematica 3D - Protesis Transradial Bionica (DS-262 team-05)",
            size=(1380, 760),
            bgcolor="#0d1117",
            show=True,
            keys="interactive",
        )

        # Pantalla dividida: Columna 0 = Panel lateral (480 px) | Columna 1 = Escena 3D
        grid = self._canvas.central_widget.add_grid(margin=0, spacing=0)
        self._panel_view = grid.add_view(
            row=0,
            col=0,
            bgcolor="#161b22",
            border_color="#30363d",
        )
        self._panel_view.width_min = 478
        self._panel_view.width_max = 482

        self._view = grid.add_view(row=0, col=1, bgcolor="#0a0e14")
        self._configurar_camara_3d()

        # Panel lateral 2D
        self._construir_panel_lateral()

        # Plataforma base de laboratorio en plano XZ (y = -68) bajo el socket
        self._crear_pedestal_laboratorio(y_piso=-68.0)

        # Mallas 3D bionicas iluminadas (Chasis facetado + Actuadores suaves)
        self._mesh_chasis = scene.visuals.Mesh(
            vertices=self._malla.chasis_vertices,
            faces=self._malla.chasis_faces,
            vertex_colors=self._malla.chasis_colors,
            shading="flat",
            parent=self._view.scene,
        )
        self._mesh_juntas = scene.visuals.Mesh(
            vertices=self._malla.juntas_vertices,
            faces=self._malla.juntas_faces,
            vertex_colors=self._malla.juntas_colors,
            shading="smooth",
            parent=self._view.scene,
        )
        self._configurar_iluminacion_mallas()

        # Primitivas cinematicas (modo Hibrido / Esqueleto / Ejes 3D)
        self._visual_segmentos = scene.visuals.Line(
            pos=np.zeros((2, 3), dtype=np.float32),
            color=np.ones((2, 4), dtype=np.float32),
            width=4.0,
            connect="segments",
            antialias=True,
            parent=self._view.scene,
        )
        self._visual_articulaciones = scene.visuals.Markers(
            pos=np.zeros((1, 3), dtype=np.float32),
            face_color=np.ones((1, 4), dtype=np.float32),
            edge_color=(0.05, 0.07, 0.10, 1.0),
            size=9.5,
            parent=self._view.scene,
        )
        self._visual_ejes = scene.visuals.Line(
            pos=np.zeros((2, 3), dtype=np.float32),
            color=np.ones((2, 4), dtype=np.float32),
            width=2.2,
            connect="segments",
            parent=self._view.scene,
        )
        self._aplicar_modo_visual()

        self.actualizar_escena()
        self._refrescar_gpu()

        self._timer = app.Timer(interval=1.0 / fps, connect=self._en_tick, start=True)
        self._canvas.events.close.connect(self._en_cierre)
        self._canvas.events.mouse_press.connect(self._en_clic_raton)
        self._canvas.events.key_press.connect(self._en_tecla)

    def _configurar_iluminacion_mallas(self) -> None:
        try:
            if getattr(self._mesh_chasis, "shading_filter", None) is not None:
                sf = self._mesh_chasis.shading_filter
                sf.shininess = 35.0
                sf.ambient_light = (0.42, 0.46, 0.52, 1.0)
                sf.diffuse_light = (0.85, 0.88, 0.92, 1.0)
                sf.specular_light = (0.35, 0.45, 0.55, 1.0)
            if getattr(self._mesh_juntas, "shading_filter", None) is not None:
                sf2 = self._mesh_juntas.shading_filter
                sf2.shininess = 70.0
                sf2.ambient_light = (0.48, 0.52, 0.58, 1.0)
                sf2.diffuse_light = (0.88, 0.90, 0.94, 1.0)
                sf2.specular_light = (0.55, 0.65, 0.75, 1.0)
        except Exception:
            pass

    def _crear_pedestal_laboratorio(self, y_piso: float) -> None:
        """Grilla sutil en plano XZ y aro base bajo el antebrazo transradial."""
        verts: list[tuple[float, float, float]] = []
        cols: list[tuple[float, float, float, float]] = []
        radio = 140.0
        paso = 20.0
        n_lin = int(radio / paso)

        for i in range(-n_lin, n_lin + 1):
            coord = i * paso
            c = (0.22, 0.30, 0.40, 0.42) if i == 0 else (0.16, 0.21, 0.28, 0.26)
            verts.append((-radio, y_piso, coord))
            verts.append((radio, y_piso, coord))
            cols.append(c)
            cols.append(c)
            verts.append((coord, y_piso, -radio))
            verts.append((coord, y_piso, radio))
            cols.append(c)
            cols.append(c)

        # Aro luminoso circular alrededor de la base del socket
        n_seg = 48
        r_aro = 42.0
        c_aro = (0.16, 0.65, 0.80, 0.65)
        for k in range(n_seg):
            a0 = 2.0 * math.pi * k / n_seg
            a1 = 2.0 * math.pi * (k + 1) / n_seg
            verts.append((r_aro * math.cos(a0), y_piso + 0.3, r_aro * math.sin(a0)))
            verts.append((r_aro * math.cos(a1), y_piso + 0.3, r_aro * math.sin(a1)))
            cols.append(c_aro)
            cols.append(c_aro)

        self._scene.visuals.Line(
            pos=np.array(verts, dtype=np.float32),
            color=np.array(cols, dtype=np.float32),
            width=1.2,
            connect="segments",
            antialias=True,
            parent=self._view.scene,
        )

    def _configurar_camara_3d(self) -> None:
        self._view.camera = self._scene.TurntableCamera(
            fov=44.0,
            distance=325.0,
            elevation=18.0,
            azimuth=28.0,
            center=(0.0, 56.0, 4.0),
            up="+y",
        )

    def _aplicar_modo_visual(self) -> None:
        modo = self._MODOS_VISTA[self._idx_vista]
        ver_malla = modo in ("BIONICA", "HIBRIDA")
        ver_esq = modo in ("HIBRIDA", "ESQUELETO")
        self._mesh_chasis.visible = ver_malla
        self._mesh_juntas.visible = ver_malla
        self._visual_segmentos.visible = ver_esq
        self._visual_articulaciones.visible = ver_esq
        self._visual_ejes.visible = self._mostrar_ejes or (modo == "ESQUELETO")

    def _crear_recuadro_2d(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        color_fondo: tuple[float, float, float, float] = (0.05, 0.07, 0.09, 1.0),
        color_borde: tuple[float, float, float, float] = (0.20, 0.25, 0.31, 1.0),
    ):
        verts = np.array(
            [[x0, y0], [x1, y0], [x1, y1], [x0, y1]],
            dtype=np.float32,
        )
        return self._scene.visuals.Polygon(
            pos=verts,
            color=color_fondo,
            border_color=color_borde,
            border_width=1.5,
            parent=self._panel_view,
        )

    def _crear_boton_2d(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        etiqueta: str,
        color_fondo: tuple[float, float, float, float] = (0.13, 0.17, 0.23, 1.0),
        color_borde: tuple[float, float, float, float] = (0.28, 0.34, 0.42, 1.0),
        font_size: float = 8.3,
    ):
        fondo = self._crear_recuadro_2d(x0, y0, x1, y1, color_fondo, color_borde)
        texto = self._scene.visuals.Text(
            text=etiqueta,
            color="#f0f6fc",
            font_size=font_size,
            anchor_x="center",
            anchor_y="center",
            pos=((x0 + x1) * 0.5, (y0 + y1) * 0.5),
            parent=self._panel_view,
        )
        return fondo, texto

    def _crear_etiqueta(
        self,
        texto: str,
        x: float,
        y: float,
        color: str = "#e6edf3",
        font_size: float = 8.0,
    ):
        return self._scene.visuals.Text(
            text=texto,
            color=color,
            font_size=font_size,
            anchor_x="left",
            anchor_y="center",
            pos=(x, y),
            parent=self._panel_view,
        )

    def _construir_panel_lateral(self) -> None:
        scene = self._scene
        parent = self._panel_view

        # ====================================================================
        # RECUADRO 1: RENDIMIENTO DEL ARBOL Y STREAM EMG (y = 14 -> 110)
        # ====================================================================
        self._crear_recuadro_2d(14.0, 14.0, 466.0, 110.0)
        self._crear_etiqueta(
            "TELEMETRIA BIOMECANICA & RENDIMIENTO",
            x=26.0, y=32.0, color="#58a6ff", font_size=9.0,
        )
        self._hud_rendimiento = self._crear_etiqueta(
            "V=17 | Preorden: 0.0 us | 3D: 0.0 us",
            x=26.0, y=58.0, color="#c9d1d9", font_size=8.0,
        )
        self._hud_stream = self._crear_etiqueta(
            self._texto_telemetria,
            x=26.0, y=84.0, color="#8b949e", font_size=8.0,
        )

        # ====================================================================
        # RECUADRO 2: FUERZA POR DEDO Y FALANGES ACTIVAS (y = 122 -> 420)
        # ====================================================================
        self._crear_recuadro_2d(14.0, 122.0, 466.0, 420.0)
        self._crear_etiqueta(
            "ESTADO ARTICULAR Y FUERZA ESTIMADA",
            x=26.0, y=140.0, color="#58a6ff", font_size=9.0,
        )
        self._lbl_tiempo_canal = self._crear_etiqueta(
            self._texto_tiempo_canal,
            x=26.0, y=166.0, color="#c9d1d9", font_size=8.0,
        )

        scene.visuals.Line(
            pos=np.array([[24.0, 184.0], [456.0, 184.0]], dtype=np.float32),
            color=(0.20, 0.25, 0.31, 1.0),
            width=1.0,
            parent=parent,
        )

        self._crear_etiqueta("DEDO", x=26.0, y=200.0, color="#8b949e", font_size=7.8)
        self._crear_etiqueta("FUERZA", x=106.0, y=200.0, color="#8b949e", font_size=7.8)
        self._crear_etiqueta("CARGA", x=198.0, y=200.0, color="#8b949e", font_size=7.8)
        self._crear_etiqueta("FALANGES (P / M / D)", x=278.0, y=200.0, color="#8b949e", font_size=7.8)

        scene.visuals.Line(
            pos=np.array([[24.0, 214.0], [456.0, 214.0]], dtype=np.float32),
            color=(0.20, 0.25, 0.31, 1.0),
            width=1.0,
            parent=parent,
        )

        self._celdas_fuerza: list = []
        self._celdas_barra: list = []
        self._celdas_angulos: list = []

        for d in range(5):
            y_fila = 232.0 + d * 25.0
            self._crear_etiqueta(
                self._NOMBRES_DEDOS[d], x=26.0, y=y_fila, color="#f0f6fc", font_size=7.8,
            )
            lbl_f = self._crear_etiqueta(
                self._datos_fuerza_dedos[d], x=106.0, y=y_fila, color="#79c0ff", font_size=7.8,
            )
            lbl_b = self._crear_etiqueta(
                self._datos_barra_dedos[d], x=198.0, y=y_fila, color="#56d364", font_size=7.8,
            )
            lbl_a = self._crear_etiqueta(
                self._datos_angulos_dedos[d], x=278.0, y=y_fila, color="#e6edf3", font_size=7.4,
            )
            self._celdas_fuerza.append(lbl_f)
            self._celdas_barra.append(lbl_b)
            self._celdas_angulos.append(lbl_a)

        scene.visuals.Line(
            pos=np.array([[24.0, 356.0], [456.0, 356.0]], dtype=np.float32),
            color=(0.20, 0.25, 0.31, 1.0),
            width=1.0,
            parent=parent,
        )

        self._crear_etiqueta(
            "FALANGES EN MOVIMIENTO:",
            x=26.0, y=374.0, color="#8b949e", font_size=7.8,
        )
        self._lbl_movimiento = self._crear_etiqueta(
            self._texto_movimiento,
            x=26.0, y=396.0, color="#ffa657", font_size=7.6,
        )

        # ====================================================================
        # RECUADRO 3: CONTROLES DE REPRODUCCION Y VISTA 3D (y = 432 -> 730)
        # ====================================================================
        self._crear_recuadro_2d(14.0, 432.0, 466.0, 730.0)
        self._crear_etiqueta(
            "CONTROLES DE REPRODUCCION Y VISTA 3D",
            x=26.0, y=450.0, color="#58a6ff", font_size=9.0,
        )

        self._rect_pausa = (26.0, 470.0, 274.0, 508.0)
        self._rect_reset_cam = (284.0, 470.0, 454.0, 508.0)

        self._rect_vel_menos = (195.0, 520.0, 245.0, 558.0)
        self._rect_vel_mas = (404.0, 520.0, 454.0, 558.0)

        self._rect_paso_menos = (195.0, 570.0, 245.0, 608.0)
        self._rect_paso_mas = (404.0, 570.0, 454.0, 608.0)

        self._rect_vista = (26.0, 622.0, 274.0, 660.0)
        self._rect_ejes = (284.0, 622.0, 454.0, 660.0)

        self._btn_pausa_bg, self._btn_pausa_txt = self._crear_boton_2d(
            26.0, 470.0, 274.0, 508.0,
            "PAUSAR  [Espacio]",
            color_fondo=(0.12, 0.32, 0.20, 1.0),
            color_borde=(0.22, 0.58, 0.36, 1.0),
        )
        self._crear_boton_2d(284.0, 470.0, 454.0, 508.0, "CENTRAR 3D [R]")

        self._crear_etiqueta("VELOCIDAD:", x=26.0, y=539.0, color="#c9d1d9", font_size=8.4)
        self._crear_boton_2d(195.0, 520.0, 245.0, 558.0, "-", font_size=10.5)
        _, self._lbl_velocidad = self._crear_boton_2d(
            253.0, 520.0, 396.0, 558.0,
            "1.00x",
            color_fondo=(0.09, 0.12, 0.17, 1.0),
        )
        self._crear_boton_2d(404.0, 520.0, 454.0, 558.0, "+", font_size=10.5)

        self._crear_etiqueta("PASO BLOQUE:", x=26.0, y=589.0, color="#c9d1d9", font_size=8.4)
        self._crear_boton_2d(195.0, 570.0, 245.0, 608.0, "-", font_size=10.5)
        _, self._lbl_paso_bloque = self._crear_boton_2d(
            253.0, 570.0, 396.0, 608.0,
            f"{self._paso_bloque} muestras",
            color_fondo=(0.09, 0.12, 0.17, 1.0),
        )
        self._crear_boton_2d(404.0, 570.0, 454.0, 608.0, "+", font_size=10.5)

        self._btn_vista_bg, self._btn_vista_txt = self._crear_boton_2d(
            26.0, 622.0, 274.0, 660.0,
            "VISTA: BIONICA [V]",
            color_fondo=(0.12, 0.22, 0.34, 1.0),
            color_borde=(0.28, 0.52, 0.78, 1.0),
        )
        self._btn_ejes_bg, self._btn_ejes_txt = self._crear_boton_2d(
            284.0, 622.0, 454.0, 660.0,
            "EJES 3D: OFF [E]",
        )

        self._crear_etiqueta(
            "[Espacio] Pausa | [+/-] Vel | [[/]] Paso | [V] Vista | [E] Ejes | [R] Cam",
            x=26.0, y=696.0, color="#8b949e", font_size=7.0,
        )

    @staticmethod
    def _punto_en_rect(x: float, y: float, rect: tuple[float, float, float, float]) -> bool:
        return rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]

    def _actualizar_etiquetas_controles(self) -> None:
        if self._pausado:
            self._btn_pausa_bg.color = (0.45, 0.26, 0.08, 1.0)
            self._btn_pausa_bg.border_color = (0.85, 0.55, 0.18, 1.0)
            self._btn_pausa_txt.text = "REANUDAR  [Espacio]"
        else:
            self._btn_pausa_bg.color = (0.12, 0.32, 0.20, 1.0)
            self._btn_pausa_bg.border_color = (0.22, 0.58, 0.36, 1.0)
            self._btn_pausa_txt.text = "PAUSAR  [Espacio]"

        vel = self._VELOCIDADES[self._idx_velocidad]
        self._lbl_velocidad.text = f"{vel:.2f}x"
        self._lbl_paso_bloque.text = f"{self._paso_bloque} muestras"
        self._btn_vista_txt.text = f"VISTA: {self._MODOS_VISTA[self._idx_vista]} [V]"
        self._btn_ejes_txt.text = f"EJES 3D: {'ON' if self._mostrar_ejes else 'OFF'} [E]"
        self._canvas.update()

    def alternar_pausa(self) -> None:
        self._pausado = not self._pausado
        self._actualizar_etiquetas_controles()

    def alternar_modo_vista(self) -> None:
        self._idx_vista = (self._idx_vista + 1) % len(self._MODOS_VISTA)
        self._aplicar_modo_visual()
        self._actualizar_etiquetas_controles()

    def alternar_ejes_3d(self) -> None:
        self._mostrar_ejes = not self._mostrar_ejes
        self._aplicar_modo_visual()
        self._actualizar_etiquetas_controles()

    def cambiar_velocidad(self, delta: int) -> None:
        nuevo_idx = max(0, min(len(self._VELOCIDADES) - 1, self._idx_velocidad + delta))
        self._idx_velocidad = nuevo_idx
        self._actualizar_etiquetas_controles()

    def establecer_paso_bloque(self, paso: int) -> None:
        self._paso_bloque = max(1, min(150, int(paso)))
        if hasattr(self, "_lbl_paso_bloque"):
            self._actualizar_etiquetas_controles()

    def ajustar_paso_bloque(self, delta: int) -> None:
        self.establecer_paso_bloque(self._paso_bloque + delta)

    def _en_clic_raton(self, event) -> None:
        if event.button != 1:
            return

        px, py = self._panel_view.pos
        pw, ph = self._panel_view.size
        x = float(event.pos[0]) - float(px)
        y = float(event.pos[1]) - float(py)

        if not (0.0 <= x <= float(pw) and 0.0 <= y <= float(ph)):
            return

        if self._punto_en_rect(x, y, self._rect_pausa):
            self.alternar_pausa()
        elif self._punto_en_rect(x, y, self._rect_reset_cam):
            self._configurar_camara_3d()
            self._canvas.update()
        elif self._punto_en_rect(x, y, self._rect_vel_menos):
            self.cambiar_velocidad(-1)
        elif self._punto_en_rect(x, y, self._rect_vel_mas):
            self.cambiar_velocidad(1)
        elif self._punto_en_rect(x, y, self._rect_paso_menos):
            salto = -1 if self._paso_bloque <= 5 else -5
            self.ajustar_paso_bloque(salto)
        elif self._punto_en_rect(x, y, self._rect_paso_mas):
            salto = 1 if self._paso_bloque < 5 else 5
            self.ajustar_paso_bloque(salto)
        elif self._punto_en_rect(x, y, self._rect_vista):
            self.alternar_modo_vista()
        elif self._punto_en_rect(x, y, self._rect_ejes):
            self.alternar_ejes_3d()

    def _en_tecla(self, event) -> None:
        tecla = event.key.name if event.key is not None else ""
        if tecla == "Space":
            self.alternar_pausa()
        elif tecla in ("+", "=", "Plus"):
            self.cambiar_velocidad(1)
        elif tecla in ("-", "_", "Minus"):
            self.cambiar_velocidad(-1)
        elif tecla == "[":
            salto = -1 if self._paso_bloque <= 5 else -5
            self.ajustar_paso_bloque(salto)
        elif tecla == "]":
            salto = 1 if self._paso_bloque < 5 else 5
            self.ajustar_paso_bloque(salto)
        elif tecla in ("V", "v"):
            self.alternar_modo_vista()
        elif tecla in ("E", "e"):
            self.alternar_ejes_3d()
        elif tecla in ("R", "r"):
            self._configurar_camara_3d()
            self._canvas.update()

    @classmethod
    def crear_si_disponible(cls, arbol: ArbolCinematico) -> Optional["VisorProtesis3D"]:
        if os.environ.get("PROTESIS_HEADLESS", "0") == "1":
            return None
        if sys.platform.startswith("linux") and not (
            os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
        ):
            return None
        try:
            return cls(arbol)
        except Exception as exc:
            print(f"[3D-AVISO] Backend grafico no disponible ({exc}). Usando modo headless.")
            return None

    def actualizar_telemetria_dedos(
        self,
        tiempo_canal: str,
        fuerzas: list[str],
        barras: list[str],
        angulos: list[str],
        movimiento: str,
    ) -> None:
        """Recibe las celdas ya formateadas por dedo para renderizado thread-safe."""
        with self._hud_lock:
            self._texto_tiempo_canal = tiempo_canal
            for d in range(min(5, len(fuerzas))):
                self._datos_fuerza_dedos[d] = fuerzas[d]
                self._datos_barra_dedos[d] = barras[d]
                self._datos_angulos_dedos[d] = angulos[d]
            self._texto_movimiento = movimiento

    def actualizar_hud_dedos(self, texto_panel: str) -> None:
        """Reparte las lineas del reporte de ArbolCinematico en cada celda de forma thread-safe."""
        lineas = texto_panel.split("\n")
        tiempo_str = ""
        canal_str = ""
        nuevas_fuerzas = list(self._datos_fuerza_dedos)
        nuevas_barras = list(self._datos_barra_dedos)
        nuevos_angulos = list(self._datos_angulos_dedos)
        nuevo_movimiento = self._texto_movimiento

        for linea in lineas:
            limpia = linea.strip()
            if limpia.startswith("TIEMPO"):
                partes = limpia.split(":", 1)
                if len(partes) > 1:
                    tiempo_str = partes[1].strip()
            elif limpia.startswith("CANAL"):
                partes = limpia.split(":", 1)
                if len(partes) > 1:
                    canal_str = partes[1].strip()
            elif limpia.startswith("EN MOVIMIENTO"):
                partes = limpia.split(":", 1)
                if len(partes) > 1:
                    nuevo_movimiento = partes[1].strip()
            else:
                for d in range(5):
                    if limpia.startswith(self._NOMBRES_DEDOS[d]):
                        cols = limpia.split("|")
                        if len(cols) >= 3:
                            bloque_f = cols[1].strip()
                            idx_cor = bloque_f.find("[")
                            if idx_cor != -1:
                                nuevas_fuerzas[d] = bloque_f[:idx_cor].strip()
                                nuevas_barras[d] = bloque_f[idx_cor:].strip()
                            else:
                                nuevas_fuerzas[d] = bloque_f
                            nuevos_angulos[d] = cols[2].strip()
                        break

        with self._hud_lock:
            if tiempo_str or canal_str:
                self._texto_tiempo_canal = f"Tiempo: {tiempo_str}  |  Canal activo: {canal_str}"
            for d in range(5):
                self._datos_fuerza_dedos[d] = nuevas_fuerzas[d]
                self._datos_barra_dedos[d] = nuevas_barras[d]
                self._datos_angulos_dedos[d] = nuevos_angulos[d]
            self._texto_movimiento = nuevo_movimiento

    def registrar_telemetria(self, ciclo: int, canal: str, rms: float) -> None:
        with self._hud_lock:
            self._texto_telemetria = f"Ciclo: {ciclo} | Canal: {canal} | RMS: {rms:.2f}"

    def actualizar_escena(self) -> None:
        if not self._cerrado:
            self._extractor.producir_frame()

    def _en_tick(self, _event) -> None:
        if not self._cerrado:
            self._refrescar_gpu()

    def _refrescar_gpu(self) -> None:
        paquete = self._extractor.consumir_frame_con_poses()
        if paquete is None:
            return

        snapshot, poses = paquete
        seg_pos, seg_col, art_pos, art_col, eje_pos, eje_col, prop_ns, ext_ns = snapshot
        rotaciones, bases, activaciones = poses

        # 1. Actualizar mallas bionicas solidas si estan visibles
        if self._mesh_chasis.visible:
            self._malla.actualizar_desde_poses(rotaciones, bases, activaciones)
            self._mesh_chasis.set_data(
                vertices=self._malla.chasis_vertices,
                faces=self._malla.chasis_faces,
                vertex_colors=self._malla.chasis_colors,
            )
            self._mesh_juntas.set_data(
                vertices=self._malla.juntas_vertices,
                faces=self._malla.juntas_faces,
                vertex_colors=self._malla.juntas_colors,
            )

        # 2. Actualizar esqueleto y ejes solo cuando su capa este activa
        if self._visual_segmentos.visible and seg_pos.shape[0] > 0:
            self._visual_segmentos.set_data(pos=seg_pos, color=seg_col)
        if self._visual_articulaciones.visible and art_pos.shape[0] > 0:
            self._visual_articulaciones.set_data(pos=art_pos, face_color=art_col, size=9.5)
        if self._visual_ejes.visible and eje_pos.shape[0] > 0:
            self._visual_ejes.set_data(pos=eje_pos, color=eje_col)

        with self._hud_lock:
            txt_stream = self._texto_telemetria
            txt_tc = self._texto_tiempo_canal
            fuerzas = tuple(self._datos_fuerza_dedos)
            barras = tuple(self._datos_barra_dedos)
            angulos = tuple(self._datos_angulos_dedos)
            txt_mov = self._texto_movimiento

        self._hud_rendimiento.text = (
            f"V={self._num_articulaciones} | Preorden: {prop_ns / 1000.0:.1f} us | "
            f"3D: {ext_ns / 1000.0:.1f} us"
        )
        self._hud_stream.text = txt_stream
        self._lbl_tiempo_canal.text = txt_tc

        for d in range(5):
            self._celdas_fuerza[d].text = fuerzas[d]
            self._celdas_barra[d].text = barras[d]
            self._celdas_angulos[d].text = angulos[d]

        self._lbl_movimiento.text = txt_mov
        self._canvas.update()

    def guardar_captura(self, ruta_png: str) -> None:
        from vispy.io import write_png
        imagen = self._canvas.render()
        write_png(ruta_png, imagen)

    def _en_cierre(self, _event) -> None:
        self._cerrado = True
        self._timer.stop()

    @property
    def esta_abierto(self) -> bool:
        return not self._cerrado

    @property
    def esta_pausado(self) -> bool:
        return self._pausado

    @property
    def multiplicador_velocidad(self) -> float:
        return self._VELOCIDADES[self._idx_velocidad]

    @property
    def paso_bloque(self) -> int:
        return self._paso_bloque

    @property
    def extractor(self) -> ExtractorEscenaPreorden:
        return self._extractor

    def ejecutar_con_hilo_simulacion(self, tarea_simulacion: Callable[[], None]) -> None:
        hilo = threading.Thread(target=tarea_simulacion, name="PipelineEMG", daemon=True)
        hilo.start()
        self._app.run()