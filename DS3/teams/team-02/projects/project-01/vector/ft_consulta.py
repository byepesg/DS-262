#!/usr/bin/env python3
"""Fine-tuning SOLO del lado de la consulta (query tower) de multilingual-e5-base. Documentos FIJOS.

Por que asi: afinar el modelo completo con tripletas (anchor, positivo, negativo) tardaba ~81 s/paso en CPU (~3 h por epoca).
Aqui los embeddings de las 706 tecnicas (ya calculados con el modelo base) son una matriz fija E; cada consulta se compara
contra TODAS las tecnicas (softmax sobre 706 clases = todos los negativos dificiles a la vez) y solo se actualizan los pesos
del codificador de consultas (textos cortos -> rapido). Ventajas: no hay que re-embeber documentos ni tocar Qdrant.
Familias: las tecnicas de la misma familia que la correcta (T1055 / T1055.012) se sacan del denominador: pueden ser validas.
Evaluacion por epoca en B (conjunto de ajuste) y A (control). C NO se toca. Uso: .venv/bin/python -I vector/ft_consulta.py
"""
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from sentence_transformers import SentenceTransformer

sys.path.insert(0, str(Path(__file__).parent))
RAIZ = Path(__file__).parent.parent
BASE = "intfloat/multilingual-e5-base"
import os
EPOCAS, LOTE, LR, ESCALA, MICRO = 4, 32, 2e-5, 50.0, int(os.environ.get("MICRO", 16))          # ESCALA = 1/temperatura (e5 concentra similitudes en [0.7, 1])
DEV = "cuda" if torch.cuda.is_available() else "cpu"
ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else "train.jsonl"
SALIDA = RAIZ / "data" / "ft" / (sys.argv[2] if len(sys.argv) > 2 else "q-e5-base-aegis-v2")
torch.manual_seed(7); random.seed(7); np.random.seed(7)

chunks = [json.loads(l) for l in (RAIZ / "data" / "chunks_attack.jsonl").read_text().splitlines()]
tec = [c for c in chunks if c["tipo"] == "Technique"]
D = np.load(RAIZ / "data" / "emb_local" / (BASE.replace("/", "__") + "_docs.npy"))
primero = {}
for i, c in enumerate(tec):
    primero.setdefault(c["entity_id"], i)
ents = list(primero)
idx = {e: i for i, e in enumerate(ents)}
E = torch.tensor(D[[primero[e] for e in ents]]).to(DEV)                 # (706, 768), fija, en la GPU
fam = [e.split(".")[0] for e in ents]
mismo_fam = torch.tensor([[fam[i] == fam[j] for j in range(len(ents))] for i in range(len(ents))]).to(DEV)

filas = [json.loads(l) for l in (RAIZ / "data" / "ft" / ARCHIVO).read_text().splitlines()]
X = [("query: " + r["anchor"], idx[r["tecnica"]]) for r in filas]
B_ = json.loads((RAIZ / "tests" / "casos_sigma_B.json").read_text())
A_ = json.loads((RAIZ / "tests" / "casos_busqueda.json").read_text())

modelo = SentenceTransformer(BASE, device=DEV)
modelo.max_seq_length = 64
# La matriz de palabras (250k x 768 = 192M de los 278M de parametros) se congela: el modelo cabe en 4 GB y el
# paso es mas rapido. Se siguen entrenando las 12 capas del transformer (~86M parametros).
modelo[0].auto_model.embeddings.word_embeddings.weight.requires_grad_(False)
entrenables = [p for p in modelo.parameters() if p.requires_grad]
print(f"dispositivo: {DEV} | parametros entrenables: {sum(p.numel() for p in entrenables) / 1e6:.0f}M", flush=True)
opt = torch.optim.AdamW(entrenables, lr=LR, weight_decay=0.01)
pasos_total = EPOCAS * ((len(X) + LOTE - 1) // LOTE)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / (0.1 * pasos_total)) * max(0.0, 1 - s / pasos_total))


def codificar(textos, entrenar):
    modelo.train(entrenar)
    f = {k: (v.to(DEV) if torch.is_tensor(v) else v) for k, v in modelo.tokenize(textos).items()}
    with torch.set_grad_enabled(entrenar):
        return F.normalize(modelo(f)["sentence_embedding"], dim=-1)


def evaluar(casos):
    """Denso, a nivel de entidad (aprox. al ranking real, que agrega fragmentos por entidad)."""
    with torch.no_grad():
        Q = codificar(["query: " + c["consulta"] for c in casos], False)
    S = Q @ E.T
    pos = []
    for s, c in zip(S, casos):
        orden = [ents[j] for j in torch.argsort(-s)[:10].tolist()]
        p = [orden.index(e) + 1 for e in c["esperado"] if e in orden]
        pos.append(min(p) if p else None)
    n = len(pos)
    return f"top1 {sum(p == 1 for p in pos)}/{n} top3 {sum(bool(p) and p <= 3 for p in pos)} top10 {sum(bool(p) for p in pos)} MRR {sum(1 / p for p in pos if p) / n:.3f}", sum(1 / p for p in pos if p) / n


print("antes   | B:", evaluar(B_)[0], "| A:", evaluar(A_)[0], flush=True)
mejor, t0 = -1.0, time.time()
for ep in range(1, EPOCAS + 1):
    random.shuffle(X)
    perdida = 0.0
    for i in range(0, len(X), LOTE):
        lote = X[i:i + LOTE]
        # Acumulacion de gradiente: el lote de 32 se procesa en micro-lotes de 16 para caber en 4 GB de GPU.
        # Es EXACTO (no una aproximacion): cada consulta se compara contra las 706 tecnicas, no contra las del lote.
        opt.zero_grad()
        loss_lote = 0.0
        for k in range(0, len(lote), MICRO):
            micro = lote[k:k + MICRO]
            q = codificar([t for t, _ in micro], True)
            y = torch.tensor([j for _, j in micro], device=DEV)
            logits = (q @ E.T) * ESCALA
            mask = mismo_fam[y].clone()
            mask[torch.arange(len(y), device=DEV), y] = False                  # la correcta nunca se enmascara
            loss = F.cross_entropy(logits.masked_fill(mask, -1e4), y) * (len(micro) / len(lote))
            loss.backward()
            loss_lote += loss.item()
        opt.step(); sched.step()
        loss = torch.tensor(loss_lote)
        perdida += loss_lote * len(lote)
        paso = i // LOTE + 1
        if paso % 16 == 0:
            print(f"  epoca {ep} paso {paso}/{(len(X) + LOTE - 1) // LOTE} | perdida {loss.item():.3f} | {(time.time() - t0) / 60:.1f} min", flush=True)
    sb, mb = evaluar(B_)
    print(f"epoca {ep} | perdida {perdida / len(X):.3f} | B: {sb} | A: {evaluar(A_)[0]} | {(time.time() - t0) / 60:.1f} min", flush=True)
    if mb > mejor:                                                      # se guarda la epoca con mejor MRR en B (conjunto de ajuste)
        mejor = mb
        modelo.save(str(SALIDA))
print(f"LISTO: mejor MRR en B = {mejor:.3f} -> {SALIDA}")
