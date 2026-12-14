"""¿La consulta ASISTIDA acierta más que el texto libre? 33 comportamientos (tests/asistida_casos.json): cada uno con el relato VAGO que escribiría una persona y con las respuestas del formulario.
Se mide si la técnica esperada (o su padre/hija) queda en el top-1 / top-3 / top-5. Límites (importantes): los casos y las frases del formulario los escribí yo, y el formulario codifica conocimiento de ATT&CK en sus opciones
(esa es su gracia: quien consulta no necesita saberlo); es una muestra pequeña e indicativa, no una medida con analistas reales. Usa Modal (embeddings reales).
Uso: .venv/bin/python -I scripts/evaluar_asistida.py"""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from app import asistida as A, buscador, tacticas  # noqa: E402

casos = json.load(open(R / "tests/asistida_casos.json")); nombres = {t["id"]: t["nombre"] for t in tacticas.orden()}
padre = lambda t: t.split(".")[0]  # noqa: E731

def acierta(ids, esperado, k):
    esp = set(esperado) | {padre(e) for e in esperado}
    return any(i in esp or padre(i) in {padre(e) for e in esperado} for i in ids[:k])

def asistida(c):
    comp = A.componer(c["tipo"], A.validar(c["tipo"], c["campos"]))
    listas = [(buscador.buscar(q, 15)["candidatas"], w) for q, w in comp["consultas"]]
    return [x["id"] for x in A.fundir(listas, comp["tacticas"], nombres, comp["sistema"], 10)]

def sin_pistas(c):
    """Las MISMAS consultas fundidas pero sin bonos de tactica ni de sistema: aisla cuanto aportan las pistas."""
    comp = A.componer(c["tipo"], A.validar(c["tipo"], c["campos"])); listas = [(buscador.buscar(q, 15)["candidatas"], w) for q, w in comp["consultas"]]
    return [x["id"] for x in A.fundir(listas, {}, nombres, None, 10)]

def libre(c): return [x["id"] for x in buscador.buscar(c["libre"], 10)["candidatas"]]

if __name__ == "__main__":
    metodos = {"texto libre vago": libre, "asistida sin pistas": sin_pistas, "asistida completa": asistida}; res = {m: {1: 0, 3: 0, 5: 0} for m in metodos}; por_caso = []
    for c in casos:
        fila = {}
        for m, f in metodos.items():
            ids = f(c); fila[m] = next((i + 1 for i, x in enumerate(ids) if acierta([x], c["esperado"], 1)), None)
            for k in (1, 3, 5): res[m][k] += acierta(ids, c["esperado"], k)
        por_caso.append((c, fila))
    n = len(casos); print(f"{n} casos. Técnica esperada en el top-k:")
    print(f"{'método':22s} top-1   top-3   top-5")
    for m in metodos: print(f"{m:22s} {res[m][1] / n:5.0%}   {res[m][3] / n:5.0%}   {res[m][5] / n:5.0%}")
    print("\nPor caso (posición de la técnica esperada; '-' = fuera del top 10): libre / sin pistas / completa")
    for c, f in por_caso:
        fm = lambda v: "-" if v is None else str(v)  # noqa: E731
        print(f"  {fm(f['texto libre vago']):>2} / {fm(f['asistida sin pistas']):>2} / {fm(f['asistida completa']):>2}  {c['tipo']:12s} {c['libre'][:62]}")
