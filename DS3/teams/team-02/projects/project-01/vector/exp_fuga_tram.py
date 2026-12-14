#!/usr/bin/env python3
"""E45: ¿el salto en TRAM-TEST viene de parafrasis de esos informes en el entrenamiento? Para cada frase de TRAM-TEST: similitud maxima (coseno, Qwen3-0.6B base, sin instruccion) con CUALQUIER ejemplo de
entrenamiento de train_reportes.jsonl, si el vecino mas cercano tiene la MISMA etiqueta, y acierto del 4B anterior (enr) y del 4B de informes por estratos de novedad. C no se toca."""
import json, re, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
t = open(R / "vector/exp_tram.py").read(); i = t.index('INS = "Instruct:')
src = t[:i].replace('vistos, filas, sin_id, fuga = set(), [], 0, 0', 'vistos, filas, sin_id, fuga = set(), [], 0, 0\nDOCS = []').replace('filas.append((x["text"], x["label"]))', 'filas.append((x["text"], x["label"])); DOCS.append(x["doc_title"])')
exec(compile(src.split("import json, re, sys")[1] if False else src, "x", "exec"))        # reutiliza T, L, DOCS, ix, ents (mismo filtro que E37/E42)
dev_inf = set(json.load(open(R / "data/externo/tram_dev_informes.json"))); test = np.array([d not in dev_inf for d in DOCS])
TR = [json.loads(l) for l in open(R / "colab/bundle_q/train_reportes.jsonl")]
from sentence_transformers import SentenceTransformer
m = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B", device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 96
enc = lambda X: m.encode(X, batch_size=64, normalize_embeddings=True, show_progress_bar=False).astype(np.float32)  # noqa: E731
Etr = enc([r["anchor"] for r in TR]); lab_tr = np.array([ix[r["tecnica"]] for r in TR]); Tt = np.array(T, dtype=object)[test]; Ete = enc(list(Tt)); lab_te = np.array([ix[l] for l in np.array(L)[test]])
S = Ete @ Etr.T; nn = S.argmax(1); smax = S.max(1); mismo = lab_tr[nn] == lab_te
print(f"TRAM-TEST: {test.sum()} frases | similitud maxima con el entrenamiento: mediana {np.median(smax):.2f} | p90 {np.percentile(smax, 90):.2f} | el vecino mas cercano tiene la MISMA etiqueta en {mismo.mean()*100:.1f}% (azar ~ {1/48*100:.0f}%)")
def hits(Q, lab):
    o = np.argsort(-(Q @ D.T), axis=1)[:, :10]; return (o[:, 0] == lab).astype(float), (o == lab[:, None]).any(1).astype(float)
D = np.load(R / "data/ft/q-4b-enr/E_enr.npy")
res = {n: hits(np.load(R / f"data/ft/{n}/Q_tram.npy")[test], lab_te) for n in ("q-4b-enr", "q-4b-reportes")}
cortes = [0, 0.55, 0.65, 0.75, 0.85, 1.01]
print(f"\\n{'similitud max con el entrenamiento':<36}| {'n':>5} | {'enr top-10/top-1':<18}| {'informes top-10/top-1':<22}| vecino misma etiqueta")
for a, b in zip(cortes[:-1], cortes[1:]):
    s = (smax >= a) & (smax < b)
    if s.sum() == 0: continue
    f = lambda n: f"{res[n][1][s].mean()*100:5.1f}% / {res[n][0][s].mean()*100:5.1f}%"  # noqa: E731
    print(f"{f'[{a:.2f}, {min(b,1.0):.2f})':<36}| {s.sum():>5} | {f('q-4b-enr'):<18}| {f('q-4b-reportes'):<22}| {mismo[s].mean()*100:5.1f}%")
