import tkinter as tk
from tkinter import filedialog, messagebox
from ValidadorFIF import ValidadorFIF


def seleccionar_archivo_fif_valido() -> str:
    """
    Abre el explorador de archivos del sistema operativo, valida que el .fif
    pertenezca a mano/antebrazo y retorna la ruta válida (o cadena vacía si se cancela).
    """
    while True:
        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)

        ruta = filedialog.askopenfilename(
            title="Seleccionar registro EMG-Kinematics (.fif) de mano/antebrazo",
            filetypes=[
                ("Archivos Neurofisiológicos FIF", "*.fif *.fif.gz"),
                ("Todos los archivos", "*.*"),
            ],
        )
        raiz.destroy()  # Vital: liberar Tk antes de iniciar VisPy/OpenGL

        if not ruta:
            return ""

        resultado = ValidadorFIF.validar_archivo(ruta)
        print(f"[VALIDADOR FIF] {resultado.resumen}")

        if resultado.es_valido:
            return ruta

        # Si el archivo es de pie, EEG o inválido, avisar y permitir reintentar
        raiz_alerta = tk.Tk()
        raiz_alerta.withdraw()
        reintentar = messagebox.askretrycancel(
            title="Archivo .fif no compatible con prótesis de mano",
            message=(
                f"El archivo seleccionado no es adecuado para la mano:\n\n"
                f"{resultado.resumen}\n\n"
                f"¿Deseas seleccionar otro archivo .fif?"
            ),
        )
        raiz_alerta.destroy()

        if not reintentar:
            return ""