"""
Script auxiliar de inspeccion de metadatos y rango dinamico RMS en archivos .fif.
Ejecutar desde la carpeta del proyecto:
    PYTHONPATH=src python scripts/inspeccionar_fif.py --archivo data/Subject_01.fif
"""

import argparse
import os
import mne
import numpy as np
from ProcesadorEMG import ProcesadorEMG


def inspeccionar_metadatos(ruta_archivo: str) -> None:
    """Carga la cabecera del archivo .fif y lista sus canales disponibles."""
    print(f"--- Inspeccionando: {ruta_archivo} ---")
    try:
        raw = mne.io.read_raw_fif(ruta_archivo, preload=False, verbose=False)
        print("\n[INFO GENERAL DEL ARCHIVO]")
        print(raw.info)

        nombres_canales = raw.info["ch_names"]
        print(f"\n[TOTAL DE CANALES: {len(nombres_canales)}]")
        print("[LISTA DE CANALES]")
        for i, canal in enumerate(nombres_canales):
            print(f"  {i + 1}. {canal}")

    except FileNotFoundError:
        print(f"[Error] El archivo '{ruta_archivo}' no existe.")
    except Exception as e:
        print(f"[Error] No se pudo leer el archivo: {e}")


def analizar_actividad_canales(ruta_archivo: str) -> None:
    """Evalua el rango dinamico RMS de los canales EMG presentes en el archivo."""
    raw = mne.io.read_raw_fif(ruta_archivo, preload=True, verbose=False)
    fs = float(raw.info["sfreq"])
    procesador = ProcesadorEMG(frecuencia_muestreo=fs)

    canales_emg = [c for c in raw.ch_names if "EMG" in c.upper()]
    resultados = []

    print(f"\nAnalizando {len(canales_emg)} canales EMG en {ruta_archivo}...\n")

    for canal in canales_emg:
        datos = raw.get_data(picks=[canal])[0]
        tamano_ventana = 200
        lista_rms = []

        for i in range(0, len(datos) - tamano_ventana, 50):
            ventana = datos[i : i + tamano_ventana].tolist()
            lista_rms.append(procesador.calcular_rms(ventana))

        if not lista_rms:
            continue

        rms_promedio = float(np.mean(lista_rms))
        rms_maximo = float(np.max(lista_rms))
        rango_dinamico = rms_maximo - float(np.min(lista_rms))
        resultados.append((canal, rms_promedio, rms_maximo, rango_dinamico))

    resultados.sort(key=lambda x: x[3], reverse=True)

    print(f"{'CANAL':<10} | {'RMS PROMEDIO':<15} | {'RMS MAXIMO':<15} | {'ACTIVIDAD (RANGO)':<15}")
    print("-" * 65)
    for canal, prom, maximo, rango in resultados:
        print(f"{canal:<10} | {prom:<15.6f} | {maximo:<15.6f} | {rango:<15.6f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspector de metadatos y actividad RMS en .fif")
    parser.add_argument(
        "--archivo",
        type=str,
        default=os.path.join("data", "Subject_01.fif"),
        help="Ruta al archivo .fif (por defecto: data/Subject_01.fif)",
    )
    args = parser.parse_args()

    inspeccionar_metadatos(args.archivo)
    if os.path.isfile(args.archivo):
        analizar_actividad_canales(args.archivo)