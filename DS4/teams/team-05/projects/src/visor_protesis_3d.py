"""
Modulo 5 (RF-05): Simulador Grafico 3D de la Protesis Transradial.
Autor de modulo: Gestion grafica 3D e integracion (DS-262 / team-05).

Caracteristicas:
- Pantalla dividida: Panel lateral 2D con recuadros aislados + Visor 3D OpenGL.
- Controles interactivos por clic y teclado: Pausa/Reanudar, Velocidad y Paso de bloque.
- Concurrencia segura Productor-Consumidor (doble bufer + lock de HUD).
- 100% libre de dict y set en toda la logica de datos y UI.
"""

from __future__ import annotations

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
        "num_segmentos",
        "num_nodos",
        "num_ejes",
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

        self.num_segmentos: int = 0
        self.num_nodos: int = 0
        self.num_ejes: int = 0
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
        with self._lock:
            if not self._frame_pendiente:
                return None
            buf = self._buf_frontal
            n_seg = buf.num_segmentos * 2
            n_nod = buf.num_nodos
            n_eje = buf.num_ejes * 2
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
            self._frame_pendiente = False
            self.frames_consumidos += 1
            return snapshot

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

        if padre is not None:
            px, py, pz = padre.extremo_x, padre.extremo_y, padre.extremo_z
            if (bx - px) ** 2 + (by - py) ** 2 + (bz - pz) ** 2 > 1e-4:
                self._agregar_segmento(buf, px, py, pz, bx, by, bz, self._COLOR_METACARPO)

        color_seg = self._color_segmento(nodo)
        self._agregar_segmento(buf, bx, by, bz, ex, ey, ez, color_seg)

        if buf.num_nodos < buf.pos_articulaciones.shape[0]:
            buf.pos_articulaciones[buf.num_nodos] = (ex, ey, ez)
            buf.col_articulaciones[buf.num_nodos] = self._color_activacion(nodo)
            buf.num_nodos += 1

        if padre is None or nodo.es_hoja:
            self._agregar_triada(buf, nodo, longitud=10.0)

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
    def _color_activacion(nodo: NodoArticulacion) -> tuple[float, float, float, float]:
        rango = nodo.angulo_maximo - nodo.angulo_minimo
        t = 0.0 if rango <= 1e-6 else (nodo.angulo_actual - nodo.angulo_minimo) / rango
        t = max(0.0, min(1.0, t))
        return (0.15 + 0.85 * t, 0.85 - 0.45 * t, 0.65 - 0.55 * t, 1.0)


class VisorProtesis3D:
    """
    Interfaz grafica 3D con panel lateral 2D organizado en recuadros estancos
    y controles interactivos (Pausa/Reanudar, Velocidad y Paso de bloque) a 60 FPS.
    """

    _VELOCIDADES = (0.25, 0.50, 1.00, 2.00, 4.00)
    _NOMBRES_DEDOS = ("PULGAR", "INDICE", "MEDIO", "ANULAR", "MENIQUE")

    def __init__(self, arbol: ArbolCinematico, fps: float = 60.0) -> None:
        from vispy import app, scene

        self._app = app
        self._scene = scene
        self._arbol = arbol
        self._extractor = ExtractorEscenaPreorden(arbol)
        self._hud_lock = threading.Lock()
        self._num_articulaciones = arbol.contar_nodos()
        self._cerrado: bool = False

        # Estado compartido entre el hilo UI (60 FPS) y el hilo de simulacion EMG
        self._pausado: bool = False
        self._idx_velocidad: int = 2  # 1.00x por defecto
        self._paso_bloque: int = 15

        # Buffers de texto por celda (zero-dict / zero-set)
        self._texto_telemetria: str = "Ciclo: 0 | Canal: - | RMS: 0.00"
        self._texto_tiempo_canal: str = "Tiempo: 00:00.00 s  |  Canal activo: -"
        self._datos_fuerza_dedos: list[str] = ["0.0N (  0%)"] * 5
        self._datos_barra_dedos: list[str] = ["[........]"] * 5
        self._datos_angulos_dedos: list[str] = ["P:  0°  M:  0°  D:  0° "] * 5
        self._texto_movimiento: str = "Reposo / Sosteniendo postura"

        self._canvas = scene.SceneCanvas(
            title="Simulacion Cinematica 3D - Protesis Transradial (DS-262 team-05)",
            size=(1380, 760),
            bgcolor="#0d1117",
            show=True,
            keys="interactive",
        )

        # Division de ventana: Columna 0 = Panel lateral (480 px) | Columna 1 = Escena 3D
        grid = self._canvas.central_widget.add_grid(margin=0, spacing=0)
        self._panel_view = grid.add_view(
            row=0,
            col=0,
            bgcolor="#161b22",
            border_color="#30363d",
        )
        self._panel_view.width_min = 478
        self._panel_view.width_max = 482

        self._view = grid.add_view(row=0, col=1, bgcolor="#0d1117")
        self._configurar_camara_3d()

        # Construir interfaz 2D con cada linea posicionada individualmente
        self._construir_panel_lateral()

        # Primitivas 3D de la protesis en el viewport derecho
        scene.visuals.GridLines(color=(0.35, 0.42, 0.50, 0.35), parent=self._view.scene)
        scene.visuals.XYZAxis(parent=self._view.scene)

        self._visual_segmentos = scene.visuals.Line(
            pos=np.zeros((2, 3), dtype=np.float32),
            color=np.ones((2, 4), dtype=np.float32),
            width=5.0,
            connect="segments",
            antialias=True,
            parent=self._view.scene,
        )
        self._visual_articulaciones = scene.visuals.Markers(
            pos=np.zeros((1, 3), dtype=np.float32),
            face_color=np.ones((1, 4), dtype=np.float32),
            edge_color=(0.05, 0.07, 0.10, 1.0),
            size=11.0,
            parent=self._view.scene,
        )
        self._visual_ejes = scene.visuals.Line(
            pos=np.zeros((2, 3), dtype=np.float32),
            color=np.ones((2, 4), dtype=np.float32),
            width=2.0,
            connect="segments",
            parent=self._view.scene,
        )

        self.actualizar_escena()
        self._refrescar_gpu()

        self._timer = app.Timer(interval=1.0 / fps, connect=self._en_tick, start=True)
        self._canvas.events.close.connect(self._en_cierre)
        self._canvas.events.mouse_press.connect(self._en_clic_raton)
        self._canvas.events.key_press.connect(self._en_tecla)

    def _configurar_camara_3d(self) -> None:
        self._view.camera = self._scene.TurntableCamera(
            fov=45.0,
            distance=270.0,
            elevation=20.0,
            azimuth=35.0,
            center=(0.0, 85.0, 0.0),
            up="+y",
        )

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
        font_size: float = 8.5,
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
        # RECUADRO 1: RENDIMIENTO DEL ARBOL Y STREAM EMG (y = 14 -> 112)
        # ====================================================================
        self._crear_recuadro_2d(14.0, 14.0, 466.0, 112.0)

        self._crear_etiqueta(
            "TELEMETRIA BIOMECANICA & RENDIMIENTO",
            x=26.0, y=32.0, color="#58a6ff", font_size=9.0,
        )
        self._hud_rendimiento = self._crear_etiqueta(
            "V=17 | Preorden: 0.0 us | 3D: 0.0 us",
            x=26.0, y=60.0, color="#c9d1d9", font_size=8.0,
        )
        self._hud_stream = self._crear_etiqueta(
            self._texto_telemetria,
            x=26.0, y=88.0, color="#8b949e", font_size=8.0,
        )

        # ====================================================================
        # RECUADRO 2: FUERZA POR DEDO Y FALANGES ACTIVAS (y = 124 -> 422)
        # ====================================================================
        self._crear_recuadro_2d(14.0, 124.0, 466.0, 422.0)

        self._crear_etiqueta(
            "ESTADO ARTICULAR Y FUERZA ESTIMADA",
            x=26.0, y=142.0, color="#58a6ff", font_size=9.0,
        )
        self._lbl_tiempo_canal = self._crear_etiqueta(
            self._texto_tiempo_canal,
            x=26.0, y=168.0, color="#c9d1d9", font_size=8.0,
        )

        scene.visuals.Line(
            pos=np.array([[24.0, 186.0], [456.0, 186.0]], dtype=np.float32),
            color=(0.20, 0.25, 0.31, 1.0),
            width=1.0,
            parent=parent,
        )

        self._crear_etiqueta("DEDO", x=26.0, y=202.0, color="#8b949e", font_size=7.8)
        self._crear_etiqueta("FUERZA", x=106.0, y=202.0, color="#8b949e", font_size=7.8)
        self._crear_etiqueta("CARGA", x=198.0, y=202.0, color="#8b949e", font_size=7.8)
        self._crear_etiqueta("FALANGES (P / M / D)", x=278.0, y=202.0, color="#8b949e", font_size=7.8)

        scene.visuals.Line(
            pos=np.array([[24.0, 216.0], [456.0, 216.0]], dtype=np.float32),
            color=(0.20, 0.25, 0.31, 1.0),
            width=1.0,
            parent=parent,
        )

        self._celdas_fuerza: list = []
        self._celdas_barra: list = []
        self._celdas_angulos: list = []

        for d in range(5):
            y_fila = 234.0 + d * 25.0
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
            pos=np.array([[24.0, 358.0], [456.0, 358.0]], dtype=np.float32),
            color=(0.20, 0.25, 0.31, 1.0),
            width=1.0,
            parent=parent,
        )

        self._crear_etiqueta(
            "FALANGES EN MOVIMIENTO:",
            x=26.0, y=376.0, color="#8b949e", font_size=7.8,
        )
        self._lbl_movimiento = self._crear_etiqueta(
            self._texto_movimiento,
            x=26.0, y=398.0, color="#ffa657", font_size=7.6,
        )

        # ====================================================================
        # RECUADRO 3: CONTROLES DE REPRODUCCION (y = 434 -> 678)
        # ====================================================================
        self._crear_recuadro_2d(14.0, 434.0, 466.0, 678.0)

        self._crear_etiqueta(
            "CONTROLES DE REPRODUCCION",
            x=26.0, y=452.0, color="#58a6ff", font_size=9.0,
        )

        self._rect_pausa = (26.0, 474.0, 274.0, 512.0)
        self._rect_reset_cam = (284.0, 474.0, 454.0, 512.0)

        self._rect_vel_menos = (195.0, 526.0, 245.0, 564.0)
        self._rect_vel_mas = (404.0, 526.0, 454.0, 564.0)

        self._rect_paso_menos = (195.0, 578.0, 245.0, 616.0)
        self._rect_paso_mas = (404.0, 578.0, 454.0, 616.0)

        self._btn_pausa_bg, self._btn_pausa_txt = self._crear_boton_2d(
            26.0, 474.0, 274.0, 512.0,
            "PAUSAR  [Espacio]",
            color_fondo=(0.12, 0.32, 0.20, 1.0),
            color_borde=(0.22, 0.58, 0.36, 1.0),
        )
        self._crear_boton_2d(
            284.0, 474.0, 454.0, 512.0,
            "CENTRAR 3D [R]",
        )

        self._crear_etiqueta("VELOCIDAD:", x=26.0, y=545.0, color="#c9d1d9", font_size=8.5)
        self._crear_boton_2d(195.0, 526.0, 245.0, 564.0, "-", font_size=10.5)
        _, self._lbl_velocidad = self._crear_boton_2d(
            253.0, 526.0, 396.0, 564.0,
            "1.00x",
            color_fondo=(0.09, 0.12, 0.17, 1.0),
        )
        self._crear_boton_2d(404.0, 526.0, 454.0, 564.0, "+", font_size=10.5)

        self._crear_etiqueta("PASO BLOQUE:", x=26.0, y=597.0, color="#c9d1d9", font_size=8.5)
        self._crear_boton_2d(195.0, 578.0, 245.0, 616.0, "-", font_size=10.5)
        _, self._lbl_paso_bloque = self._crear_boton_2d(
            253.0, 578.0, 396.0, 616.0,
            f"{self._paso_bloque} muestras",
            color_fondo=(0.09, 0.12, 0.17, 1.0),
        )
        self._crear_boton_2d(404.0, 578.0, 454.0, 616.0, "+", font_size=10.5)

        self._crear_etiqueta(
            "[Espacio] Pausa | [+/-] Velocidad | [[ / ]] Paso | [R] Camara",
            x=26.0, y=646.0, color="#8b949e", font_size=7.4,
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
        self._canvas.update()

    def alternar_pausa(self) -> None:
        self._pausado = not self._pausado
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
        snapshot = self._extractor.consumir_frame()
        if snapshot is None:
            return

        seg_pos, seg_col, art_pos, art_col, eje_pos, eje_col, prop_ns, ext_ns = snapshot
        if seg_pos.shape[0] > 0:
            self._visual_segmentos.set_data(pos=seg_pos, color=seg_col)
        if art_pos.shape[0] > 0:
            self._visual_articulaciones.set_data(pos=art_pos, face_color=art_col, size=11.0)
        if eje_pos.shape[0] > 0:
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