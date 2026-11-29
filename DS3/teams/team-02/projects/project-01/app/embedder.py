"""Embedding de la CONSULTA (los documentos ya estan en Qdrant). Dos formas, elegidas con AEGIS_EMBEDDING:
 - "modal": clase desplegada en Modal (colab/modal_servicio.py) con el modelo caliente; la consulta sale hacia Modal; se paga por uso.
 - "local": SentenceTransformer en CPU con el modelo fusionado descargado en data/ft/<modelo>/final (privacidad total; mas lento)."""
import sys
import threading
import time

from . import config as C

# --- Calentamiento del servicio de Modal -----------------------------------------------------------------------------------------------------------------------------------------
# El contenedor con la GPU se apaga tras 5 min sin uso y volver a encenderlo tarda ~15 s (carga el modelo): medido, el chat pasaba de 1 s a 16 s en la primera consulta.
# Se calienta SOLO cuando hay senal de uso (el analista enfoca el cuadro de consulta o hubo una consulta en los ultimos 15 min), para no pagar GPU de noche: A10G ~ 1,1 USD/h.
CADA_S, ACTIVO_S = 240, 900
_ultimo_calor = 0.0          # ultima vez que Modal estuvo (o se pidio que estuviera) caliente
_ultimo_uso = 0.0            # ultima consulta real
_bloqueo = threading.Lock()


def calentar() -> bool:
    """Despierta Modal en segundo plano si hace mas de CADA_S que no se toca. True si lanzo el aviso."""
    global _ultimo_calor
    if C.BACKEND_EMBEDDING != "modal": return False
    with _bloqueo:
        if time.time() - _ultimo_calor < CADA_S: return False
        _ultimo_calor = time.time()
    def _pedir() -> None:
        try: embeber(["calentamiento"], _real=False)
        except Exception: pass                                  # si falla no pasa nada: la consulta real lo intentara de nuevo
    threading.Thread(target=_pedir, daemon=True).start()
    return True


def mantener_caliente() -> None:
    """Hilo de fondo: mientras haya uso reciente, repite el aviso cada CADA_S para que no se apague en plena conversacion."""
    while True:
        time.sleep(60)
        if _ultimo_uso and time.time() - _ultimo_uso < ACTIVO_S: calentar()

def embeber(textos: list[str], _real: bool = True) -> list[list[float]]:
    global _ultimo_calor, _ultimo_uso
    if _real: _ultimo_uso = time.time()
    if C.BACKEND_EMBEDDING == "modal":
        import modal                                    # noqa: PLC0415
        v = modal.Cls.from_name("aegis-consulta", "Consultor")().embeber.remote(C.MODELO, textos, C.INSTRUCCION)   # clase desplegada (modelo caliente)
        _ultimo_calor = time.time()
        return v
    if C.BACKEND_EMBEDDING == "local":
        import torch
        from sentence_transformers import SentenceTransformer
        global _m
        if "_m" not in globals():
            ruta = C.RAIZ / f"data/ft/{C.MODELO}/final"
            if not ruta.exists(): raise RuntimeError(f"No esta el modelo local {ruta} (bajarlo del volumen de Modal)")
            _m = SentenceTransformer(str(ruta), device="cpu", model_kwargs={"torch_dtype": torch.bfloat16}); _m.max_seq_length = 160
        return _m.encode([C.INSTRUCCION + t for t in textos], batch_size=4, normalize_embeddings=True).tolist()
    raise ValueError(f"AEGIS_EMBEDDING desconocido: {C.BACKEND_EMBEDDING}")
