#!/usr/bin/env python3
"""Busqueda hibrida (denso + disperso, fusion RRF) en threat_knowledge.

Uso:  python3 -I vector/buscar.py            (modo interactivo)
      python3 -I vector/buscar.py "PsExec ejecutado en un servidor a las 3 a. m." [k] [tipo]
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cargar import MODELO, clave_gemini  # noqa: E402
from gemini_http import post  # noqa: E402
from init_qdrant import llamar  # noqa: E402
from schema import COLECCION, DIM_DENSO  # noqa: E402
from sparse import vector_disperso  # noqa: E402


def embeber_consulta(texto: str) -> list[float]:
    return post(f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:embedContent", clave_gemini(),
                {"content": {"parts": [{"text": texto}]}, "taskType": "RETRIEVAL_QUERY",
                 "outputDimensionality": DIM_DENSO})["embedding"]["values"]


def buscar(texto: str, k: int = 5, tipo: str | None = None, modo: str = "hibrido",
           tacticas: list[str] | None = None) -> list[dict]:
    must = []
    if tipo:
        must.append({"key": "tipo", "match": {"value": tipo}})
    if tacticas:                                  # filtro jerarquico: la tecnica debe pertenecer a alguna de estas tacticas
        must.append({"key": "tacticas", "match": {"any": tacticas}})
    filtro = {"must": must} if must else None
    denso = {"query": embeber_consulta(texto), "using": "denso", "limit": 40}
    disp = {"query": vector_disperso(texto), "using": "disperso", "limit": 40}
    for p in (denso, disp):
        if filtro:
            p["filter"] = filtro
    if modo == "denso":
        cuerpo = {**denso, "limit": 3 * k}
    elif modo == "disperso":
        cuerpo = {**disp, "limit": 3 * k}
    else:
        cuerpo = {"prefetch": [denso, disp], "query": {"fusion": "rrf"}, "limit": 3 * k}
    cuerpo["with_payload"] = ["entity_id", "tipo", "nombre", "n_fragmento"]
    est, r = llamar("POST", f"/collections/{COLECCION}/points/query", cuerpo)
    if est != 200:
        raise SystemExit(f"Qdrant error {est}: {r}")
    vistos, out = set(), []        # una entidad puede tener varios fragmentos: nos quedamos con el mejor
    for p in r["result"]["points"]:
        eid = p["payload"]["entity_id"]
        if eid in vistos:
            continue
        vistos.add(eid)
        out.append({"entity_id": eid, "nombre": p["payload"]["nombre"],
                    "tipo": p["payload"]["tipo"], "score": round(p["score"], 4)})
    return out[:k]


def interactivo() -> None:
    print("Busqueda en AEGIS. Escribe una alerta o pregunta (Enter vacio o Ctrl+D para salir).")
    print("Opciones:  /k 8  (cuantos resultados)   /tipo Technique|Mitigation|todos   /modo hibrido|denso|disperso")
    k, tipo, modo = 5, None, "hibrido"
    while True:
        try:
            q = input("\n> ").strip()
        except EOFError:
            break
        if not q:
            break
        if q.startswith("/k "):
            k = int(q[3:]); print("k =", k); continue
        if q.startswith("/tipo "):
            tipo = None if q[6:].strip() == "todos" else q[6:].strip(); print("tipo =", tipo or "todos"); continue
        if q.startswith("/modo "):
            modo = q[6:].strip(); print("modo =", modo); continue
        for h in buscar(q, k, tipo, modo):
            print(f"  {h['score']:<8}{h['entity_id']:<11}{h['tipo']:<11}{h['nombre']}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        interactivo(); sys.exit(0)
    q = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    t = sys.argv[3] if len(sys.argv) > 3 else None
    for h in buscar(q, k, t):
        print(f"{h['score']:<8}{h['entity_id']:<11}{h['tipo']:<11}{h['nombre']}")
