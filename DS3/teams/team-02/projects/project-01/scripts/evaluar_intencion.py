"""Mide el filtro de intención (app/intencion.py) con protocolo limpio. POSITIVOS (no deben bloquearse): las 250 consultas y alertas reales en español de tests/espanol + casos_busqueda.
NEGATIVOS (sí deben bloquearse): tests/intencion_negativos.json, escritos a mano (saludos, charla, fuera de tema, ruido y frases ENGAÑOSAS con palabras como «cuenta» o «proceso»).
El léxico se ajustó mirando solo los fallos de la mitad A (índices pares); se REPORTA con la mitad B (impares), que no se miró. Además mide el tiempo por clasificación.
Uso: .venv/bin/python -I scripts/evaluar_intencion.py"""
import json
import sys
import time
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from app import intencion as I  # noqa: E402

pos = [x["consulta"] for x in json.load(open(R / "tests/espanol/consultas_operador.json"))] + [x["alerta"] for x in json.load(open(R / "tests/espanol/alertas_deepseek.json"))] + [x["consulta"] for x in json.load(open(R / "tests/casos_busqueda.json"))]
neg = json.load(open(R / "tests/intencion_negativos.json"))
A, B = pos[0::2], pos[1::2]

def pasa(t): return I.clasificar(t)[0] in ("observacion", "tecnica")
def dudosa(t): return I.clasificar(t) == ("observacion", "dudosa")

if __name__ == "__main__":
    for nombre, conj in (("A (ajuste)", A), ("B (reporte)", B)):
        bloq = [t for t in conj if not pasa(t)]
        print(f"POSITIVOS {nombre}: {len(conj) - len(bloq)}/{len(conj)} pasan ({(len(conj) - len(bloq)) / len(conj):.1%}); bloqueados por error: {len(bloq)}; pasan como 'dudosa' (la 2.ª capa decide): {sum(dudosa(t) for t in conj)}")
        if nombre.startswith("A"):
            for t in bloq: print("    ", I.clasificar(t), "|", t[:110])
    print()
    for tipo, lista in neg.items():
        ok = [t for t in lista if not pasa(t)]; mal = [t for t in lista if pasa(t)]
        print(f"NEGATIVOS {tipo:14s}: {len(ok)}/{len(lista)} bloqueados ({len(ok) / len(lista):.0%}); pasan solo como 'dudosa': {sum(dudosa(t) for t in mal)}")
        for t in mal: print("     pasa:", I.clasificar(t), "|", t)
    todo = pos + [t for l in neg.values() for t in l]; t0 = time.perf_counter()
    for _ in range(20):
        for t in todo: I.clasificar(t)
    dt = (time.perf_counter() - t0) / (20 * len(todo))
    print(f"\nTiempo por clasificación: {dt * 1e6:.0f} µs (media de {20 * len(todo)} llamadas)")
