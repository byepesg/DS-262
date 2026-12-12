#!/usr/bin/env python3
"""Laboratorio con el modelo local afinado: fusion (k, pesos) y jerarquia por VOTACION de tacticas. Solo A y B (C no se toca).
Todo local, sin cuota. Uso: .venv/bin/python -I vector/lab_local.py"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from exp_sparse import construir  # noqa: E402
from fusion import rrf  # noqa: E402
from local_eval import CONJ, DOCS_DE, MODELOS, cargar_modelo, emb_docs, lista_densa, tec  # noqa: E402
from lab import metricas, puesto  # noqa: E402

TUNED = "data/ft/q-e5-base-aegis-v2"
BASE = DOCS_DE[TUNED]
tact = {}
for c in tec:
    tact.setdefault(c["entity_id"], set(c.get("tacticas", [])))


def jerarquia_votos(fusion: list[str], n_votos=8, n_tac=2, extra=40) -> list[str]:
    """Suave: las tacticas mas votadas por los mejores candidatos suben a los candidatos que las comparten (nunca se excluye a nadie)."""
    voto = defaultdict(float)
    for pos, e in enumerate(fusion[:n_votos], 1):
        for t in tact.get(e, ()):
            voto[t] += 1 / pos
    top = {t for t, _ in sorted(voto.items(), key=lambda x: -x[1])[:n_tac]}
    afines = [e for e in fusion[:extra] if tact.get(e, set()) & top]
    return rrf([fusion[:extra], afines], top=10)


def main():
    modelo = cargar_modelo(TUNED)
    D = emb_docs(None, BASE, "passage: ")
    sp = construir(expandir_proc=400, expandir_det=150)
    datos = {}
    for s, casos in CONJ.items():
        Q = modelo.encode(["query: " + c["consulta"] for c in casos], normalize_embeddings=True, show_progress_bar=False)
        datos[s] = [(lista_densa(q, D, 40), sp(c["consulta"], 40), c["esperado"]) for q, c in zip(Q, casos)]
    est = {
        "denso afinado solo":          lambda d, p: d[:10],
        "hibrido k=60 (actual)":       lambda d, p: rrf([d, p]),
        "hibrido k=20":                lambda d, p: rrf([d, p], k=20),
        "hibrido k=10":                lambda d, p: rrf([d, p], k=10),
        "hibrido denso x2":            lambda d, p: rrf([d, p], pesos=[2, 1]),
        "hibrido denso x1.5":          lambda d, p: rrf([d, p], pesos=[1.5, 1]),
        "hibrido + jerarquia votos":   lambda d, p: jerarquia_votos(rrf([d, p], top=40)),
        "denso x2 + jerarquia votos":  lambda d, p: jerarquia_votos(rrf([d, p], pesos=[2, 1], top=40)),
    }
    print(f"{'estrategia':<28}| A top1 top3 top10 MRR | B top1 top3 top10 MRR")
    for n, f in est.items():
        fila = f"{n:<28}"
        for s in ("A", "B"):
            m = metricas([puesto(f(d, p), e) for d, p, e in datos[s]])
            fila += f"| {m['top1']:>3}/{m['n']:<2}{m['top3']:>3}{m['top10']:>4} {m['mrr']:.3f} "
        print(fila)


if __name__ == "__main__":
    main()
