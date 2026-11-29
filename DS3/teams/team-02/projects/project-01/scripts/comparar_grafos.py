"""Compara el grafo de Neo4j (el de Esteban) con el grafo local de ATT&CK (las estructuras propias de aegis.ds, construido del MISMO STIX) para una lista de tecnicas.
Sirve para estudiar el contrato de docs/CONTRATO_GRAPHRAG.md: ambos deben devolver la MISMA forma y casi el mismo contenido; las diferencias esperadas estan explicadas en docs/PARA_ESTEBAN.md.
Requiere Neo4j arriba y secrets/neo4j_password.txt. Uso (desde la raiz):  .venv/bin/python -I scripts/comparar_grafos.py [T1110 T1059.001 ...]"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import grafo, grafo_local  # noqa: E402

TECNICAS = sys.argv[1:] or ["T1110", "T1110.003", "T1059.001", "T1078", "T1548.003", "T1098.003", "T1053.005", "T1543.003", "T1055.012", "T1486", "T1567.002", "T1070.001"]
CLAVES = {"fuente", "tecnica_principal", "actores", "mitigaciones", "ruta_a_mitigacion", "alcance_2_saltos"}

if __name__ == "__main__":
    ok = 0
    print(f"{'tecnica':10s} {'misma forma':11s} {'actores (neo4j/local, en comun)':34s} {'mitigaciones':16s} {'2 saltos neo4j/local':20s}")
    for t in TECNICAS:
        n, l = grafo.expandir([t]), grafo_local.expandir([t])
        if n is None or l is None: print(f"{t:10s} {'NO HAY DATOS':11s} neo4j={'sí' if n else 'no'} local={'sí' if l else 'no'}"); continue
        forma = set(n) == CLAVES == set(l) and all(set(a) == {"id", "nombre", "tipo", "tecnicas", "n"} for a in n["actores"] + l["actores"]); ok += forma
        an, al = {a["id"] for a in n["actores"]}, {a["id"] for a in l["actores"]}; mn, ml = {m["id"] for m in n["mitigaciones"]}, {m["id"] for m in l["mitigaciones"]}
        print(f"{t:10s} {'sí' if forma else 'NO':11s} {len(an):2d}/{len(al):2d}, {len(an & al):2d} en común          {'iguales' if mn == ml else f'{len(mn)}/{len(ml)} difieren':16s} {n['alcance_2_saltos']:>5d} / {l['alcance_2_saltos']:<5d}")
    print(f"\nMisma forma en {ok} de {len(TECNICAS)}. Las diferencias de 'alcance' son esperadas: el grafo de Neo4j incluye aristas técnica-táctica y grupo-software que el local no tiene.")
