import argparse
import os
import subprocess
import sys
import time
import numpy as np

from LectorFIF import LectorFIF
from ColaCircular import ColaCircular
from ProcesadorEMG import ProcesadorEMG
from ValidadorFIF import ValidadorFIF
from mapeador_hash import MapeadorHash
from arbol_cinematico import ArbolCinematico


class ControladorPrincipal:
    def __init__(
        self,
        ruta_archivo: str = "",
        tamano_ventana: int = 150,
        paso_bloque: int = 15,
        activar_3d: bool = True,
    ):
        self.tamano_ventana = tamano_ventana
        self.paso_bloque = paso_bloque
        self.activar_3d = activar_3d
        self.listo_para_ejecutar = False

        if not ruta_archivo:
            ruta_archivo = self.seleccionar_archivo_fif()
            if not ruta_archivo:
                print("[INFO] Operacion cancelada: no se selecciono ningun archivo .fif.")
                return
        else:
            if not os.path.isfile(ruta_archivo):
                print(f"[ERROR] No se encontro el archivo: {ruta_archivo}")
                return
            resultado = ValidadorFIF.validar_archivo(ruta_archivo)
            print(f"[VALIDADOR FIF] {resultado.resumen}")
            if not resultado.es_valido:
                print("[ERROR] El archivo proporcionado no es compatible con una protesis de mano.")
                return

        self.ruta_archivo = ruta_archivo
        self.inicializar_componentes()
        self.configurar_mapeo_canales()
        self.listo_para_ejecutar = True

    @staticmethod
    def _dialogo_tk_aislado(modo: str, mensaje: str = "") -> str:
        """Abre el explorador/alerta de tkinter en un subproceso independiente."""
        if modo == "abrir":
            codigo = (
                "import tkinter as tk; from tkinter import filedialog; "
                "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
                "ruta = filedialog.askopenfilename("
                "title='Seleccionar archivo EMG-Kinematics (.fif) de mano/antebrazo', "
                "filetypes=[('Archivos FIF', '*.fif *.fif.gz'), ('Todos los archivos', '*.*')]); "
                "r.destroy(); print(ruta, end='')"
            )
            res = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True)
            return res.stdout.strip()

        codigo = (
            "import sys, tkinter as tk; from tkinter import messagebox; "
            "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
            "ok = messagebox.askretrycancel('Archivo .fif incompatible', sys.argv[1]); "
            "r.destroy(); print('1' if ok else '0', end='')"
        )
        res = subprocess.run(
            [sys.executable, "-c", codigo, f"{mensaje}\n\n¿Deseas seleccionar otro archivo?"],
            capture_output=True,
            text=True,
        )
        return res.stdout.strip()

    def seleccionar_archivo_fif(self) -> str:
        while True:
            ruta = self._dialogo_tk_aislado("abrir")
            if not ruta:
                return ""

            resultado = ValidadorFIF.validar_archivo(ruta)
            print(f"[VALIDADOR FIF] {resultado.resumen}")

            if resultado.es_valido:
                return ruta

            if self._dialogo_tk_aislado("reintentar", resultado.resumen) != "1":
                return ""

    def inicializar_componentes(self):
        self.lector = LectorFIF(self.ruta_archivo)
        self.nombres_canales: list[str] = self.lector.obtener_nombres_canales()
        self.num_canales: int = len(self.nombres_canales)

        self.colas_por_canal: list[ColaCircular] = [
            ColaCircular(capacidad=self.tamano_ventana) for _ in range(self.num_canales)
        ]

        self.procesador = ProcesadorEMG(frecuencia_muestreo=self.lector.frecuencia_muestreo)
        self.mapeador = MapeadorHash(capacidad_inicial=max(17, self.num_canales * 2))
        self.arbol = ArbolCinematico.crear_protesis_transradial_estandar()

        if self.activar_3d:
            self.arbol.habilitar_visualizacion_3d(True)
            if self.arbol.visor_3d is not None:
                self.arbol.visor_3d.establecer_paso_bloque(self.paso_bloque)
                print("[INFO] Visor 3D OpenGL/VisPy inicializado correctamente (60 FPS).")
            else:
                print("[INFO] Ejecutando en modo headless (sin ventana grafica).")

    def configurar_mapeo_canales(self):
        """Calibra automaticamente los umbrales RMS por percentiles para cada canal EMG."""
        asignaciones = (
            ("EMG 1", "PULGAR"),
            ("EMG 2", "INDICE"),
            ("EMG 3", "MEDIO"),
            ("EMG 4", "ANULAR"),
            ("EMG 5", "MENIQUE"),
        )
        falanges = ("PROXIMAL", "MEDIA", "DISTAL")

        matriz_datos = None
        for val in vars(self.lector).values():
            arr = np.asarray(val) if not hasattr(val, "get_data") else val.get_data()
            if getattr(arr, "ndim", 0) == 2 and arr.shape[0] == self.num_canales:
                matriz_datos = arr
                break

        for nombre_canal, nombre_dedo in asignaciones:
            if nombre_canal not in self.nombres_canales:
                continue

            idx_canal = self.nombres_canales.index(nombre_canal)
            min_rms, umbral_ruido, max_rms = 35.0, 45.0, 130.0

            if matriz_datos is not None:
                senal = np.asarray(matriz_datos[idx_canal], dtype=np.float64)
                num_ventanas = len(senal) // self.tamano_ventana
                if num_ventanas > 10:
                    recorte = senal[: num_ventanas * self.tamano_ventana]
                    bloques = recorte.reshape(num_ventanas, self.tamano_ventana)
                    rms_hist = np.sqrt(np.mean(bloques ** 2, axis=1))
                    p15 = float(np.percentile(rms_hist, 15))
                    p30 = float(np.percentile(rms_hist, 30))
                    p95 = float(np.percentile(rms_hist, 95))
                    if p95 > p30 * 1.15:
                        min_rms = p15
                        umbral_ruido = p30
                        max_rms = p95

            print(
                f"[CALIBRACION] {nombre_canal} -> {nombre_dedo} | "
                f"Reposo={umbral_ruido:.2f} | Max={max_rms:.2f}"
            )

            for sufijo in falanges:
                id_nodo = f"{nombre_dedo}_{sufijo}"
                nodo = self.arbol.buscar_nodo(id_nodo)
                if nodo is not None:
                    self.mapeador.registrar_canal(
                        id_canal=nombre_canal,
                        min_rms=min_rms,
                        max_rms=max_rms,
                        nodo_destino=nodo,
                        umbral_ruido=umbral_ruido,
                    )

    def iniciar(self):
        """Ejecuta el pipeline EMG en un hilo trabajador y mantiene VisPy en el hilo principal."""
        if not self.listo_para_ejecutar:
            return

        visor = self.arbol.visor_3d
        if self.activar_3d and visor is not None:
            visor.ejecutar_con_hilo_simulacion(self.ejecutar_ciclo_principal)
        else:
            self.ejecutar_ciclo_principal()

    def ejecutar_ciclo_principal(self):
        print(f"[INFO] Iniciando simulacion multicanal ({self.num_canales} canales)...")
        ciclo = 0

        while True:
            visor = self.arbol.visor_3d
            if visor is not None and not visor.esta_abierto:
                print("[INFO] Ventana 3D cerrada por el usuario. Finalizando pipeline...")
                break

            # 1. Control interactivo de Pausa desde el panel 3D
            if visor is not None and visor.esta_pausado:
                time.sleep(0.03)
                continue

            try:
                # 2. Lectura con paso de bloque dinamico ajustado desde la interfaz
                paso_actual = visor.paso_bloque if visor is not None else self.paso_bloque
                matriz_bloque = self.lector.obtener_siguiente_bloque(paso_actual)
                if not matriz_bloque:
                    print("[INFO] Fin del archivo .fif alcanzado.")
                    break

                ciclo += 1
                ventanas_listas: list[list[float]] = []
                indices_listos: list[int] = []
                min_muestras = getattr(self.procesador, "longitud_minima_filtro", 30)

                for idx in range(self.num_canales):
                    cola = self.colas_por_canal[idx]
                    for muestra in matriz_bloque[idx]:
                        if cola.esta_llena():
                            cola.desencolar()
                        cola.encolar(muestra)

                    if cola.tamano_actual() > min_muestras:
                        ventanas_listas.append(cola.obtener_ventana())
                        indices_listos.append(idx)

                if not ventanas_listas:
                    continue

                valores_rms = self.procesador.calcular_rms_multicanal(ventanas_listas)

                articulaciones_actualizadas = 0
                canal_dominante = "-"
                rms_dominante = 0.0

                for pos, idx_canal in enumerate(indices_listos):
                    id_canal = self.nombres_canales[idx_canal]
                    rms_canal = valores_rms[pos]
                    movidas = self.mapeador.procesar_y_actualizar_articulaciones(
                        id_canal, rms_canal
                    )
                    if movidas > 0:
                        articulaciones_actualizadas += movidas
                        if rms_canal > rms_dominante:
                            rms_dominante = rms_canal
                            canal_dominante = id_canal

                if articulaciones_actualizadas > 0:
                    self.arbol.actualizar_topologia()
                    tiempo_transcurrido = self.lector.indice_actual / max(
                        1.0, self.lector.frecuencia_muestreo
                    )
                    self.arbol.actualizar_hud_3d(tiempo_transcurrido, canal_dominante)
                    self.arbol.renderizar_3d(
                        ciclo=ciclo,
                        canal=canal_dominante,
                        rms=rms_dominante,
                    )

                # 3. Control interactivo de Velocidad de reproduccion (0.25x a 4.00x)
                velocidad = visor.multiplicador_velocidad if visor is not None else 1.0
                retardo = (paso_actual / max(1.0, self.lector.frecuencia_muestreo)) / velocidad
                time.sleep(retardo)

            except KeyboardInterrupt:
                print("\n[INFO] Simulacion detenida por el usuario.")
                break
            except Exception as e:
                print(f"[Error] Fallo en el ciclo principal: {e}")
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulador 3D Protesis Transradial (DS-262 / team-05)")
    parser.add_argument(
        "--archivo",
        type=str,
        default="",
        help="Ruta opcional a un archivo .fif (si se omite, abre el selector grafico).",
    )
    parser.add_argument("--headless", action="store_true", help="Ejecutar sin ventana 3D.")
    args = parser.parse_args()

    simulador = ControladorPrincipal(ruta_archivo=args.archivo, activar_3d=not args.headless)
    simulador.iniciar()