"""Evalua los 'casos parecidos' con datos sinteticos de verdad conocida. Desenlace simulado: ataque -> confirmado; autorizado/no-ataque -> falso_positivo.
Protocolo: el umbral se ajusta con la semilla 1 (dejar uno fuera) y se REPORTA en la semilla 2025 usando la 1 como memoria. Se compara con la clase mayoritaria.
Limite: las dos semillas usan las mismas plantillas de escenario, asi que esto es una cota optimista (casos 'ya vistos'); prueba que la mecanica funciona, no el mundo real.
Uso: .venv/bin/python -I scripts/evaluar_similares.py"""
import collections
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "scripts"))
from app import almacen, incidentes, similares, wazuh  # noqa: E402
from generar_demo import generar  # noqa: E402

COMPARTIDAS = {"198.51.100.20", "10.20.0.15", "10.99.0.7"}


def incidentes_con_desenlace(sem):
    ev, verdad = generar(sem); docs = []
    ing = wazuh.Ingestor(lambda h: docs.append(almacen.doc_alerta(h)) or True, buscar_semantico=None, nivel_min=0)
    for a in ev: ing.recibir(a, "demo-sintetico")
    ing.procesar(10000)
    out = []
    for i in incidentes.construir(docs, ips_compartidas=COMPARTIDAS):
        t = collections.Counter(verdad[h["id"]]["tipo"] for h in i["hallazgos"])
        out.append((i, "confirmado" if t["ataque"] / i["n_hallazgos"] >= .5 else "falso_positivo"))
    return out


def caso(i, res): return {"incidente_id": i["id"], "resultado": res, "rasgos": similares.rasgos(i)}


def medir(consultas, memoria, umbral, dejar_uno=False):
    resp = acierto = 0; n = len(consultas)
    for idx, (i, real) in enumerate(consultas):
        base = [c for j, c in enumerate(memoria) if not (dejar_uno and j == idx)]
        r = similares.parecidos(i, base, k=1, umbral=umbral)
        if r["abstiene"]: continue
        resp += 1; acierto += r["casos"][0]["resultado"] == real
    return resp / n, (acierto / resp if resp else float("nan"))


if __name__ == "__main__":
    a, b = incidentes_con_desenlace(1), incidentes_con_desenlace(2025)
    mem_a = [caso(i, r) for i, r in a]
    may = collections.Counter(r for _, r in a).most_common(1)[0][0]
    print(f"memoria (semilla 1): {len(a)} incidentes cerrados {dict(collections.Counter(r for _, r in a))}; prueba (semilla 2025): {len(b)} {dict(collections.Counter(r for _, r in b))}")
    print(f"linea base 'siempre {may}': acierta {sum(r == may for _, r in b) / len(b):.1%} en la prueba")
    print("\numbral | AJUSTE sem.1 (dejar uno fuera): cobertura / acierto | PRUEBA sem.2025: cobertura / acierto")
    for u in (0.0, 0.3, 0.45, 0.55, 0.65, 0.75, 0.85):
        ca, aa = medir(a, mem_a, u, dejar_uno=True); cb, ab = medir(b, mem_a, u)
        print(f"  {u:.2f} |          {ca:6.1%} / {aa:6.1%}                |          {cb:6.1%} / {ab:6.1%}")
    print("\nLo que importa con clases tan desbalanceadas: ¿el vecino más cercano reconoce los ataques? (prueba sem.2025, umbral 0.55)")
    for k in (1, 3, 5):
        tp = fp = fn = 0
        for i, real in b:
            r = similares.parecidos(i, mem_a, k=k, umbral=0.55)
            voto = (not r["abstiene"]) and sum(c["resultado"] == "confirmado" for c in r["casos"]) * 2 > len(r["casos"])
            tp += voto and real == "confirmado"; fp += voto and real != "confirmado"; fn += (not voto) and real == "confirmado"
        print(f"  k={k}: dice 'se parece a un ataque confirmado' {tp + fp} veces; acierta {tp}; ataques que NO reconoce {fn}; precisión {tp / max(1, tp + fp):.0%}, recall {tp / max(1, tp + fn):.0%}")
