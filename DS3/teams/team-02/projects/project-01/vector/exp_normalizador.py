#!/usr/bin/env python3
"""E31: ¿ayuda normalizar la entrada? 120 alertas de telemetria (E24): cruda vs normalizada por DeepSeek (tests/espanol/normalizador/alertas_normalizadas.json).
Modelos: Qwen3 ep1 (base) y Qwen3 op10 ep3 (final E30). Solo denso. C no se toca."""
import json, re, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from lab_local import lista_densa
from sentence_transformers import SentenceTransformer
AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text()); NO = json.loads((R / "tests/espanol/normalizador/alertas_normalizadas.json").read_text())
assert len(AL) == len(NO) == 120 and [x["i"] for x in NO] == list(range(120))
cruda = [a["alerta"] for a in AL]; norm = [x["consulta"] for x in NO]
# fuga: IDs T#### o nombres de tecnica en la salida normalizada
nm = {t["id"]: t["nombre"].lower() for t in json.load(open(R / "tests/espanol/tecnicas_objetivo.json"))}
fugas = [i for i, (a, n) in enumerate(zip(AL, norm)) if re.search(r"\bT\d{4}", n) or (len(nm[a["tecnica"]]) > 6 and nm[a["tecnica"]] in n.lower())]
print(f"fugas de etiqueta en la salida normalizada: {len(fugas)} {fugas[:8]}")
pal = lambda t: len(t.split())  # noqa: E731
print(f"palabras (mediana): cruda corta/larga = {sorted(pal(c) for c, a in zip(cruda, AL) if a['tipo']=='corta')[30]}/{sorted(pal(c) for c, a in zip(cruda, AL) if a['tipo']=='larga')[30]} | normalizada = {sorted(pal(n) for n in norm)[60]}")
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
fam = lambda e: e.split(".")[0]  # noqa: E731
def pos(l, a, f=False):
    ok = (lambda e: fam(e) == fam(a)) if f else (lambda e: e == a)
    p = [i + 1 for i, e in enumerate(l[:10]) if ok(e)]; return min(p) if p else None
def res(ps):
    k = len(ps); return f"{sum(p == 1 for p in ps):>3}/{k:<3}{sum(bool(p) and p <= 3 for p in ps):>3} {sum(bool(p) for p in ps):>3} {sum(1 / p for p in ps if p) / k:.3f}"
mrr = lambda ps: sum(1 / p for p in ps if p) / len(ps)  # noqa: E731
print("\ntop1/n top3 top10 MRR (solo denso; 120 alertas de telemetria)")
print(f"{'modelo | entrada':<42}| {'EXACTO':<22}| {'FAMILIA':<22}| corta/larga (exacto MRR)")
for nom, etq in (("data/ft/q-qwen3/ep1", "Qwen3 ep1 (antes)"), ("data/ft/q-qwen3-op10/ep3", "Qwen3 op10 ep3 (final)")):
    m = SentenceTransformer(nom, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 192
    for T, ent in ((cruda, "CRUDA"), (norm, "NORMALIZADA")):
        Q = m.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
        L = [lista_densa(Q[i], DQ, 40) for i in range(120)]
        e = [pos(l, a["tecnica"]) for l, a in zip(L, AL)]; f = [pos(l, a["tecnica"], True) for l, a in zip(L, AL)]
        co = [p for p, a in zip(e, AL) if a["tipo"] == "corta"]; la = [p for p, a in zip(e, AL) if a["tipo"] == "larga"]
        print(f"{etq + ' | ' + ent:<42}| {res(e):<22}| {res(f):<22}| {mrr(co):.3f} / {mrr(la):.3f}", flush=True)
    del m; torch.cuda.empty_cache()
