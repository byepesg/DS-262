"""¿Sirve vectorizar por técnicas para reconocer patrones de ataque? Prueba con DATOS REALES de MITRE (perfiles de grupos de ATT&CK 20.1), no sintéticos.
Pregunta: viendo solo unas pocas técnicas de un actor, ¿el perfil de ese actor sale entre los más parecidos?
Dos protocolos, que son la cota optimista y la pesimista:
  OPTIMISTA: la consulta son k técnicas tomadas del propio perfil que está en la memoria (el actor repite lo que ya se le conocía).
  INCOMPLETO: la memoria solo conoce el 60 % de las técnicas de cada actor y la consulta sale del perfil COMPLETO (parte de lo que se ve ya estaba en memoria, parte es nuevo). (Un protocolo con mitades DISJUNTAS se probó y se descartó: hace que el perfil correcto no pueda coincidir por construcción y sale peor que el azar; era un defecto de la prueba, no un resultado.)
Métodos: M0 coseno binario por técnica; M1 + peso por rareza (IDF); M2 + técnica padre (T1110.003 -> T1110); M3 espacio latente (SVD de la memoria; 'entrenamiento' sin red neuronal).
Uso: .venv/bin/python -I scripts/evaluar_patrones_mitre.py"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parent.parent
MIN_TECNICAS = 10


def perfiles():
    stix = json.loads((R / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
    por = {o["id"]: o for o in stix}
    ext = lambda o: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)  # noqa: E731
    vivo = lambda o: o and not o.get("revoked") and not o.get("x_mitre_deprecated")  # noqa: E731
    g: dict[str, set[str]] = {}
    for r in stix:
        if r.get("type") != "relationship" or r["relationship_type"] != "uses" or r.get("revoked"): continue
        s, d = por.get(r["source_ref"]), por.get(r["target_ref"])
        if s and d and s["type"] == "intrusion-set" and d["type"] == "attack-pattern" and vivo(s) and vivo(d) and ext(s) and ext(d): g.setdefault(ext(s), set()).add(ext(d))
    return {k: v for k, v in g.items() if len(v) >= MIN_TECNICAS}


def feats(tecs, padre):
    f = {f"t:{t}" for t in tecs}
    if padre: f |= {f"p:{t.split('.')[0]}" for t in tecs if "." in t}
    return f


def matriz(listas, vocab, idf, usar_idf):
    m = np.zeros((len(listas), len(vocab)))
    for i, fs in enumerate(listas):
        for f in fs:
            if f in vocab: m[i, vocab[f]] = (0.5 if f.startswith("p:") else 1.0) * (idf.get(f, 1.0) if usar_idf else 1.0)
    return m


def normaliza(m): n = np.linalg.norm(m, axis=1, keepdims=True); n[n == 0] = 1; return m / n


def evaluar(modo, k, semilla, perfil):
    rnd = random.Random(semilla); ids = sorted(perfil)
    memoria, consulta = {}, {}
    for g in ids:
        t = sorted(perfil[g]); rnd.shuffle(t)
        if modo == "optimista": memoria[g] = set(t); consulta[g] = rnd.sample(t, min(k, len(t)))
        else: conocido = max(2, int(len(t) * 0.6)); memoria[g] = set(t[:conocido]); consulta[g] = rnd.sample(t, min(k, len(t)))
    res = {}
    for nombre, (padre, usar_idf, latente) in {"M0 binario": (False, False, 0), "M1 + IDF": (False, True, 0), "M2 + padre": (True, True, 0), "M3 latente(64)": (True, True, 64)}.items():
        fm = [feats(memoria[g], padre) for g in ids]; vocab: dict[str, int] = {}
        for fs in fm:
            for f in fs: vocab.setdefault(f, len(vocab))
        df: dict[str, int] = {}
        for fs in fm:
            for f in fs: df[f] = df.get(f, 0) + 1
        idf = {f: math.log((len(ids) + 1) / (d + 0.5)) + 1 for f, d in df.items()}
        M = matriz(fm, vocab, idf, usar_idf); Q = matriz([feats(consulta[g], padre) for g in ids], vocab, idf, usar_idf)
        if latente:
            U, S, Vt = np.linalg.svd(M, full_matrices=False); Vk = Vt[:latente].T
            M, Q = M @ Vk, Q @ Vk                                              # la consulta se proyecta con lo aprendido SOLO de la memoria
        sim = normaliza(Q) @ normaliza(M).T
        rango = [int((sim[i] > sim[i, i]).sum()) + 1 for i in range(len(ids))]
        res[nombre] = (np.mean([r == 1 for r in rango]), np.mean([r <= 5 for r in rango]), np.mean([r <= 10 for r in rango]))
    return res


if __name__ == "__main__":
    perfil = perfiles(); n = len(perfil)
    print(f"{n} grupos con >= {MIN_TECNICAS} técnicas (de MITRE ATT&CK 20.1). Azar: top-1 {1 / n:.1%}, top-5 {5 / n:.1%}, top-10 {10 / n:.1%}. Promedio de 20 semillas.\n")
    for modo in ("optimista", "incompleto"):
        print(f"=== protocolo {modo.upper()} ===")
        for k in (3, 5, 8):
            acum: dict[str, list] = {}
            for s in range(20):
                for nom, v in evaluar(modo, k, s, perfil).items(): acum.setdefault(nom, []).append(v)
            print(f" k={k} técnicas observadas:")
            for nom, vs in acum.items():
                a = np.mean(vs, axis=0); print(f"   {nom:16s} top-1 {a[0]:5.1%}  top-5 {a[1]:5.1%}  top-10 {a[2]:5.1%}")
