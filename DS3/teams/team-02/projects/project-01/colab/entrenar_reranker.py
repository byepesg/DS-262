#!/usr/bin/env python3
"""Afina (LoRA) el cross-encoder BAAI/bge-reranker-v2-m3 con grupos (alerta, 1 correcta, 7 negativas semi-dificiles).
Perdida: entropia cruzada sobre el grupo (la correcta debe puntuar mas que las 7 negativas). Sirve en Colab (T4) y en local (4 GB, mas lento).
Uso: python entrenar_reranker.py <carpeta_bundle> <salida> [--max-grupos N] [--epocas E] [--max-pasos P] [--long L]"""
import argparse, json, random, time
from pathlib import Path
import torch
import torch.nn.functional as F
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("bundle"); ap.add_argument("salida")
ap.add_argument("--max-grupos", type=int, default=0); ap.add_argument("--epocas", type=float, default=2)
ap.add_argument("--max-pasos", type=int, default=0); ap.add_argument("--long", type=int, default=320)
ap.add_argument("--micro", type=int, default=1, help="grupos por micro-lote"); ap.add_argument("--acum", type=int, default=16)
ap.add_argument("--lr", type=float, default=1e-4)
ap.add_argument("--max-min", type=float, default=0, help="tope de minutos de entrenamiento: al llegar, se detiene y GUARDA el adaptador")
a = ap.parse_args()
random.seed(7); torch.manual_seed(7)
DEV = "cuda" if torch.cuda.is_available() else "cpu"
B = Path(a.bundle)
docs = json.loads((B / "docs.json").read_text())
grupos = [json.loads(l) for l in (B / "train_rerank.jsonl").read_text().splitlines()]
random.shuffle(grupos)
if a.max_grupos:
    grupos = grupos[:a.max_grupos]
NOMBRE = "BAAI/bge-reranker-v2-m3"
tok = AutoTokenizer.from_pretrained(NOMBRE)
modelo = AutoModelForSequenceClassification.from_pretrained(NOMBRE, torch_dtype=torch.float16).to(DEV)
cfg = LoraConfig(task_type="SEQ_CLS", r=16, lora_alpha=32, lora_dropout=0.05, target_modules=["query", "key", "value", "dense"])
modelo = get_peft_model(modelo, cfg)
for p in modelo.parameters():
    if p.requires_grad:
        p.data = p.data.float()                       # parametros entrenables en fp32 (el resto de la red queda en fp16)
modelo.gradient_checkpointing_enable() if hasattr(modelo, "gradient_checkpointing_enable") else None
modelo.enable_input_require_grads()
entrenables = [p for p in modelo.parameters() if p.requires_grad]
print(f"dispositivo {DEV} | grupos {len(grupos)} | parametros entrenables {sum(p.numel() for p in entrenables) / 1e6:.1f}M", flush=True)
opt = torch.optim.AdamW(entrenables, lr=a.lr, weight_decay=0.01)
pasos_ep = max(1, len(grupos) // (a.micro * a.acum))
total = a.max_pasos or int(pasos_ep * a.epocas)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / max(1, 0.1 * total)) * max(0.05, 1 - s / total))
scaler = torch.amp.GradScaler("cuda", enabled=(DEV == "cuda"))
modelo.train()
t0, paso, it = time.time(), 0, 0
perd_acum = 0.0
while paso < total:
    if a.max_min and (time.time() - t0) / 60 > a.max_min:
        print(f"tope de {a.max_min} min alcanzado en el paso {paso}: se guarda lo aprendido", flush=True)
        break
    opt.zero_grad()
    for _ in range(a.acum):
        lote = [grupos[(it + k) % len(grupos)] for k in range(a.micro)]
        it += a.micro
        pares = [(g["q"], docs[d]) for g in lote for d in [g["pos"]] + g["negs"]]
        enc = tok([p[0] for p in pares], [p[1] for p in pares], padding=True, truncation="only_second", max_length=a.long, return_tensors="pt").to(DEV)
        with torch.autocast(device_type="cuda" if DEV == "cuda" else "cpu", dtype=torch.float16, enabled=(DEV == "cuda")):
            logits = modelo(**enc).logits.float().view(len(lote), 8)
        loss = F.cross_entropy(logits, torch.zeros(len(lote), dtype=torch.long, device=DEV)) / a.acum     # la correcta es la posicion 0
        scaler.scale(loss).backward()
        perd_acum += loss.item()
    scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(entrenables, 1.0)
    scaler.step(opt); scaler.update(); sched.step(); paso += 1
    if paso % 5 == 0 or paso == total:
        mem = torch.cuda.max_memory_allocated() / 1e9 if DEV == "cuda" else 0
        print(f"paso {paso}/{total} | perdida {perd_acum / 5:.3f} | {(time.time() - t0) / 60:.1f} min | {it / (time.time() - t0):.2f} grupos/s | GPU max {mem:.2f} GB", flush=True)
        perd_acum = 0.0
modelo.save_pretrained(a.salida)
print(f"LISTO: adaptador guardado en {a.salida} ({(time.time() - t0) / 60:.1f} min)")
