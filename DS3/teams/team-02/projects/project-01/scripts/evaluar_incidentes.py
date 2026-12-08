"""Evalua el agrupador de incidentes y el riesgo contra la VERDAD de los datos sinteticos sucios (scripts/generar_demo.py).
Mide: (1) agrupacion: completitud, fragmentacion y contaminacion entre escenarios; (2) ranking: AUC y precision@k del riesgo frente a lineas base simples.
Limite: los datos son sinteticos y llevan mis supuestos; esto prueba que el algoritmo hace lo que debe, no que funcione en produccion.
Uso: .venv/bin/python -I scripts/evaluar_incidentes.py [semilla ...]   (por defecto 1 y 2025)"""
import collections
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "scripts"))
from app import almacen, incidentes, wazuh  # noqa: E402
from generar_demo import generar  # noqa: E402


def auc(pos, neg):
    if not pos or not neg: return float("nan")
    return sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))


COMPARTIDAS = {"198.51.100.20", "10.20.0.15", "10.99.0.7"}      # salida NAT de la oficina, escaner y pentest: lo que un operador configuraria


def evaluar(sem, compartidas=None):
    ev, verdad = generar(sem); docs = []
    ing = wazuh.Ingestor(lambda h: docs.append(almacen.doc_alerta(h)) or True, buscar_semantico=None, nivel_min=0)
    for a in ev: ing.recibir(a, "demo-sintetico")
    ing.procesar(10000)
    inc = incidentes.construir(docs, ips_compartidas=compartidas if compartidas is not None else set())
    por_esc = collections.defaultdict(list)
    for v in verdad.values(): por_esc[v["escenario"]].append(v["tipo"])
    filas = []
    for i in inc:
        esc = collections.Counter(verdad[h["id"]]["escenario"] for h in i["hallazgos"]); tipos = collections.Counter(verdad[h["id"]]["tipo"] for h in i["hallazgos"])
        dom, nd = esc.most_common(1)[0]; n = i["n_hallazgos"]
        etiqueta = "ataque" if tipos["ataque"] / n >= .5 else ("autorizado" if tipos["autorizado"] / n >= .5 else "no-ataque")
        mezcla = tipos["ataque"] > 0 and (n - tipos["ataque"]) > 0
        filas.append({"inc": i, "dom": dom, "pureza": nd / n, "etiqueta": etiqueta, "mezcla": mezcla, "n": n, "esc": esc})
    print(f"\n=== semilla {sem}, {'CON' if compartidas else 'SIN'} IP compartidas configuradas: {len(ev)} eventos -> {len(inc)} incidentes (de 1 evento: {sum(f['n'] == 1 for f in filas)}) ===")
    # --- agrupacion de los escenarios de ataque
    print("Ataques: completitud (parte del escenario que cae en su incidente mayor) y fragmentos")
    ataques = sorted(e for e, t in por_esc.items() if t[0] == "ataque")
    comp = []
    for e in ataques:
        reparto = [f["esc"][e] for f in filas if f["esc"][e]]; c = max(reparto) / len(por_esc[e]); comp.append(c)
        if c < 1 or len(reparto) > 1: print(f"   {e:34s} {len(por_esc[e]):3d} eventos, {len(reparto)} incidentes, completitud {c * 100:3.0f}%")
    print(f"   completitud media {sum(comp) / len(comp) * 100:.0f}% en {len(ataques)} ataques; {sum(c == 1 for c in comp)} perfectos")
    cont = [f for f in filas if f["mezcla"]]
    print(f"Contaminacion: {len(cont)} incidentes mezclan eventos de ataque con otros")
    for f in cont: print(f"   riesgo {f['inc']['riesgo']:5.1f}  {dict(f['esc'].most_common(3))}")
    # --- ranking
    ev_f = [f for f in filas if f["etiqueta"] != "autorizado"]; pos = [f for f in ev_f if f["etiqueta"] == "ataque"]; neg = [f for f in ev_f if f["etiqueta"] == "no-ataque"]
    metodos = {"riesgo AEGIS": lambda f: f["inc"]["riesgo"], "severidad maxima": lambda f: f["inc"]["desglose"]["severidad_maxima"],
               "numero de eventos": lambda f: f["n"], "etapas distintas": lambda f: len(f["inc"]["tacticas"])}
    k = len(pos)
    print(f"Ranking de {len(ev_f)} incidentes ({k} de ataque, {len(neg)} no ataque; {len(filas) - len(ev_f)} autorizados excluidos): AUC y precision@{k}")
    for nom, fn in metodos.items():
        orden = sorted(ev_f, key=fn, reverse=True); p = sum(f["etiqueta"] == "ataque" for f in orden[:k]) / k
        print(f"   {nom:20s} AUC {auc([fn(f) for f in pos], [fn(f) for f in neg]):.3f}   precision@{k} {p * 100:3.0f}%")
    orden = sorted(ev_f, key=metodos["riesgo AEGIS"], reverse=True)
    print("Los 3 no-ataque con mayor riesgo:", [(round(f["inc"]["riesgo"]), f["dom"], f["n"]) for f in orden if f["etiqueta"] == "no-ataque"][:3])
    print("Los 3 ataques con menor riesgo:  ", [(round(f["inc"]["riesgo"]), f["dom"], f["n"]) for f in orden if f["etiqueta"] == "ataque"][-3:])
    aut = [f for f in filas if f["etiqueta"] == "autorizado"]
    print("Autorizados (indistinguibles de un ataque por construccion):", [(round(f["inc"]["riesgo"]), f["dom"]) for f in aut])


if __name__ == "__main__":
    for s in ([int(x) for x in sys.argv[1:]] or [1, 2025]):
        evaluar(s); evaluar(s, COMPARTIDAS)
