#!/usr/bin/env python3
"""Entrena el lado consulta de Qwen3-Embedding-0.6B contra la matriz fija E. Uso: entrenar_consulta_qwen3.py <bundle> <salida> [--epocas N --lr X --escala X --max-min M --max-pasos P]"""
import argparse, json, random, sys, time
from pathlib import Path
import numpy as np, torch, torch.nn.functional as F
from sentence_transformers import SentenceTransformer

ap = argparse.ArgumentParser()
ap.add_argument("bundle"); ap.add_argument("salida")
ap.add_argument("--epocas", type=int, default=3); ap.add_argument("--lr", type=float, default=1e-5)
ap.add_argument("--escala", type=float, default=30.0); ap.add_argument("--max-min", type=float, default=30.0)
ap.add_argument("--max-pasos", type=int, default=0); ap.add_argument("--datos", default="train.jsonl"); ap.add_argument("--docs", default="")
a = ap.parse_args()
LOTE, MICRO = 32, 16
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
torch.manual_seed(7); random.seed(7)
B = Path(a.bundle)
ents = json.loads((B / "ents.json").read_text()); idx = {e: i for i, e in enumerate(ents)}
E = torch.tensor(np.load(B / "E.npy")).cuda()
fam = [e.split(".")[0] for e in ents]
mismo = torch.tensor([[fam[i] == fam[j] for j in range(len(ents))] for i in range(len(ents))]).cuda()
X = [(INS + r["anchor"], idx[r["tecnica"]]) for r in map(json.loads, (B / a.datos).read_text().splitlines())]
m = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B", device="cuda"); m.max_seq_length = 96
if a.docs:   # lado documento ENRIQUECIDO: se embebe con el modelo base ANTES de entrenar y queda fijo
    dd = json.loads((B / a.docs).read_text()); m.max_seq_length = 512
    E = m.encode([dd[e] for e in ents], batch_size=8, convert_to_tensor=True, normalize_embeddings=True, show_progress_bar=False).float().cuda()
    m.max_seq_length = 96; Path(a.salida).mkdir(parents=True, exist_ok=True); np.save(f"{a.salida}/E_enr.npy", E.cpu().numpy())
    print(f"documentos enriquecidos embebidos: {tuple(E.shape)}", flush=True)
m[0].auto_model.get_input_embeddings().weight.requires_grad_(False)       # matriz de palabras congelada
ent = [p for p in m.parameters() if p.requires_grad]
print(f"dispositivo cuda | ejemplos {len(X)} | parametros entrenables {sum(p.numel() for p in ent)/1e6:.0f}M", flush=True)
opt = torch.optim.AdamW(ent, lr=a.lr, weight_decay=0.01)
total = a.epocas * ((len(X) + LOTE - 1) // LOTE)
sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / (0.1 * total)) * max(0.0, 1 - s / total))


def cod(txt):
    m.train(True)
    f = {k: (v.cuda() if torch.is_tensor(v) else v) for k, v in m.tokenize(txt).items()}
    with torch.autocast("cuda", dtype=torch.bfloat16):
        out = m(f)["sentence_embedding"]
    return F.normalize(out.float(), dim=-1)


t0, paso = time.time(), 0
for ep in range(1, a.epocas + 1):
    random.shuffle(X); suma = 0.0
    for i in range(0, len(X), LOTE):
        lote = X[i:i + LOTE]; opt.zero_grad(); ll = 0.0
        for k in range(0, len(lote), MICRO):
            mi = lote[k:k + MICRO]
            q = cod([t for t, _ in mi]); y = torch.tensor([j for _, j in mi], device="cuda")
            lg = (q @ E.T) * a.escala
            mk = mismo[y].clone(); mk[torch.arange(len(y), device="cuda"), y] = False
            loss = F.cross_entropy(lg.masked_fill(mk, -1e4), y) * (len(mi) / len(lote))
            loss.backward(); ll += loss.item()
        torch.nn.utils.clip_grad_norm_(ent, 1.0)
        opt.step(); sch.step(); paso += 1; suma += ll * len(lote)
        if paso % 16 == 0:
            print(f"  epoca {ep} paso {paso}/{total} | perdida {ll:.3f} | {(time.time()-t0)/60:.1f} min | GPU max {torch.cuda.max_memory_allocated()/1e9:.1f} GB", flush=True)
        if (a.max_pasos and paso >= a.max_pasos) or (time.time() - t0) / 60 > a.max_min:
            break
    print(f"epoca {ep} | perdida {suma/len(X):.3f} | {(time.time()-t0)/60:.1f} min", flush=True)
    m.save(f"{a.salida}/ep{ep}")
    if (a.max_pasos and paso >= a.max_pasos) or (time.time() - t0) / 60 > a.max_min:
        print("tope alcanzado, se guarda y se corta", flush=True); break
print("LISTO")
