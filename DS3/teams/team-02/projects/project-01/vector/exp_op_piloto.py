#!/usr/bin/env python3
"""E29: piloto de entrenamiento con consultas de operador (3 lotes = 354 consultas, 177 tecnicas) + datos en ingles. Examen: 120 consultas del operador (60 tecnicas distintas),
120 alertas ES (E24) y B en ingles (titulo+descripcion). Declarado de antemano: epoca final = ep3. C NO se toca. Solo denso (Qwen3)."""
import json, sys
from pathlib import Path
import numpy as np, torch, yaml
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from lab_local import lista_densa
from local_eval import CONJ
from sentence_transformers import SentenceTransformer
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text()); B = CONJ["B"]
def tb(c):
    r = yaml.safe_load((R / "data/raw/sigma-src" / c["archivo"]).read_text()); return f"{c['consulta']}. {' '.join(str(r.get('description', '')).split())}"
Top, Tal, Tb = [a["consulta"] for a in OP], [a["alerta"] for a in AL], [tb(c) for c in B]
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
fam = lambda e: e.split(".")[0]  # noqa: E731
def pos(l, buenas, f=False):
    ok = (lambda e: fam(e) in {fam(b) for b in buenas}) if f else (lambda e: e in buenas)
    p = [i + 1 for i, e in enumerate(l[:10]) if ok(e)]; return min(p) if p else None
def res(ps):
    k = len(ps); return f"{sum(p == 1 for p in ps):>3}/{k:<3}{sum(bool(p) and p <= 3 for p in ps):>3} {sum(bool(p) for p in ps):>3} {sum(1 / p for p in ps if p) / k:.3f}"
print("top1/n top3 top10 MRR (solo denso Qwen3)")
print(f"{'checkpoint':<28}| {'OPERADOR exacto':<22}| {'OPERADOR familia':<22}| {'breve/detallada':<14}| {'ALERTAS ES exacto':<22}| {'B ingles exacto':<20}")
for nom in ["data/ft/q-qwen3/ep1", "data/ft/q-qwen3-op3/ep3", "data/ft/q-qwen3-op10/ep1", "data/ft/q-qwen3-op10/ep2", "data/ft/q-qwen3-op10/ep3"]:
    m = SentenceTransformer(nom, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 160
    E = lambda T: m.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)  # noqa: E731
    qo, qa, qb = E(Top), E(Tal), E(Tb)
    lo = [lista_densa(qo[i], DQ, 40) for i in range(len(OP))]; la = [lista_densa(qa[i], DQ, 40) for i in range(len(AL))]; lb = [lista_densa(qb[i], DQ, 40) for i in range(len(B))]
    e = [pos(l, {a["tecnica"]}) for l, a in zip(lo, OP)]; f = [pos(l, {a["tecnica"]}, True) for l, a in zip(lo, OP)]
    br = [p for p, a in zip(e, OP) if a["tipo"] == "breve"]; de = [p for p, a in zip(e, OP) if a["tipo"] == "detallada"]
    mrr = lambda ps: sum(1 / p for p in ps if p) / len(ps)  # noqa: E731
    print(f"{nom.replace('data/ft/', ''):<28}| {res(e):<22}| {res(f):<22}| {mrr(br):.3f}/{mrr(de):.3f}  | {res([pos(l, {a['tecnica']}) for l, a in zip(la, AL)]):<22}| {res([pos(l, set(c['esperado'])) for l, c in zip(lb, B)])}", flush=True)
    del m; torch.cuda.empty_cache()
