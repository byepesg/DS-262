"""Proceso de ingesta de Wazuh (el servicio `ingest` del diseno). Sondea la fuente configurada, procesa por urgencia y guarda en MongoDB.
Uso (desde ~/aegis):  .venv/bin/python -I -c "import sys; sys.path.insert(0,'.'); from app import ingesta; ingesta.main()"  [--una-vez]
Configuracion por variables AEGIS_WAZUH_* (ver docs/WAZUH.md)."""
import os
import sys
import time

from . import almacen, buscador, config as C, wazuh


def main() -> None:
    una_vez = "--una-vez" in sys.argv
    estado = wazuh.Estado(os.environ.get("AEGIS_WAZUH_ESTADO", str(C.RAIZ / "data/wazuh_estado.json")))
    fuente = wazuh.construir_fuente(estado)
    if fuente is None:
        sys.exit("AEGIS_WAZUH_FUENTE debe ser 'indexer' o 'archivo' (para 'webhook' no hace falta este proceso).")
    semantico = (lambda texto: [c["id"] for c in buscador.buscar(texto, 5)["candidatas"]]) if os.environ.get("AEGIS_WAZUH_SEMANTICO", "0") == "1" else None
    ing = wazuh.Ingestor(almacen.guardar_alerta, buscar_semantico=semantico, nivel_min=int(os.environ.get("AEGIS_WAZUH_NIVEL_MIN", "3")))
    cada = int(os.environ.get("AEGIS_WAZUH_CADA", "30")); espera = 0
    while True:
        try:
            for a in fuente.leer():
                ing.recibir(a, type(fuente).__name__)
            guardados = ing.procesar(int(os.environ.get("AEGIS_WAZUH_LOTE", "200")))
            print(f"[ingesta] guardadas {len(guardados)} | {ing.stats}", flush=True)
            espera = 0
        except wazuh.FuenteError as e:
            espera = min(300, max(5, espera * 2 or 5))                  # reintento con espera creciente
            print(f"[ingesta] fuente no disponible: {e}; reintento en {espera}s", flush=True)
        if una_vez:
            return
        time.sleep(max(cada, espera))
