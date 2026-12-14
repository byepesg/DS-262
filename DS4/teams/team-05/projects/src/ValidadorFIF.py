import mne


class ResultadoValidacionFIF:
    """Estructura de retorno sin uso de dict."""

    def __init__(
        self,
        es_valido: bool,
        puntaje: int,
        resumen: str,
        canales_emg: list[str],
        canales_cinematicos: list[str],
        frecuencia_muestreo: float,
    ) -> None:
        self.es_valido: bool = es_valido
        self.puntaje: int = puntaje
        self.resumen: str = resumen
        self.canales_emg: list[str] = canales_emg
        self.canales_cinematicos: list[str] = canales_cinematicos
        self.frecuencia_muestreo: float = frecuencia_muestreo


class ValidadorFIF:
    """Inspecciona metadatos de archivos .fif para verificar compatibilidad con prótesis de mano."""

    PALABRAS_MANO = (
        "EMG", "HAND", "MANO", "FOREARM", "ANTEBRAZO", "WRIST", "MUNECA",
        "GLOVE", "ANGLE", "THUMB", "PULGAR", "INDEX", "INDICE",
        "MIDDLE", "MEDIO", "RING", "ANULAR", "PINKY", "MENIQUE",
        "FDS", "EDC", "FCR", "ECU", "APB", "FDI", "MCP", "PIP", "DIP",
    )

    PALABRAS_RECHAZO = (
        "FOOT", "PIE", "ANKLE", "TOBILLO", "KNEE", "RODILLA", "HIP", "CADERA",
        "TIBIALIS", "GASTRO", "SOLEUS", "QUADRICEPS", "FEMORIS",
        "SHOULDER", "HOMBRO", "DELTOID", "TRAPEZIUS", "PECTORAL",
        "EEG", "MEG", "EOG", "ECG", "FP1", "CZ", "OZ",
    )

    @classmethod
    def validar_archivo(cls, ruta_archivo: str) -> ResultadoValidacionFIF:
        try:
            # preload=False lee solo la cabecera (metadatos) en milisegundos
            raw = mne.io.read_raw_fif(ruta_archivo, preload=False, verbose=False)
        except Exception as e:
            return ResultadoValidacionFIF(False, 0, f"Archivo corrupto o ilegible: {e}", [], [], 0.0)

        nombres = list(raw.ch_names)
        tipos = raw.get_channel_types()
        fs = float(raw.info["sfreq"])

        canales_emg: list[str] = []
        canales_cinematicos: list[str] = []
        coincidencias_mano = 0
        coincidencias_otra_zona = 0

        for i in range(len(nombres)):
            nombre_upper = nombres[i].upper()
            tipo = tipos[i].lower()

            if tipo == "emg" or "EMG" in nombre_upper:
                canales_emg.append(nombres[i])
            elif "ANGLE" in nombre_upper or "GLOVE" in nombre_upper:
                canales_cinematicos.append(nombres[i])

            for palabra in cls.PALABRAS_MANO:
                if palabra in nombre_upper:
                    coincidencias_mano += 1
                    break

            for rechazo in cls.PALABRAS_RECHAZO:
                if rechazo in nombre_upper:
                    coincidencias_otra_zona += 1
                    break

        # Cálculo de puntaje de compatibilidad anatómica (0 a 100)
        puntaje = 0
        if len(canales_emg) >= 1:
            puntaje += 40
        if len(canales_emg) >= 4:
            puntaje += 15  # Mínimo ideal para control multicanal de dedos
        if coincidencias_mano > 0:
            puntaje += 25
        if 100.0 <= fs <= 4000.0:
            puntaje += 20
        if coincidencias_otra_zona > 0:
            puntaje -= 50

        puntaje = max(0, min(100, puntaje))

        if len(canales_emg) == 0:
            return ResultadoValidacionFIF(
                False, puntaje,
                f"Rechazado: No contiene canales EMG (tipos detectados: {tipos[0] if tipos else 'ninguno'}).",
                canales_emg, canales_cinematicos, fs,
            )

        if coincidencias_otra_zona > coincidencias_mano:
            return ResultadoValidacionFIF(
                False, puntaje,
                "Rechazado: Los canales corresponden a otra región anatómica (pierna/pie/tronco/cerebro).",
                canales_emg, canales_cinematicos, fs,
            )

        es_valido = puntaje >= 60
        resumen = (
            f"Compatible ({puntaje}%): {len(canales_emg)} canales EMG y "
            f"{len(canales_cinematicos)} cinemáticos a {fs:.0f} Hz."
        )
        return ResultadoValidacionFIF(es_valido, puntaje, resumen, canales_emg, canales_cinematicos, fs)