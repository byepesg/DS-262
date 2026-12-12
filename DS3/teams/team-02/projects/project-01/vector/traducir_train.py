#!/usr/bin/env python3
"""Traduce al espanol (modelo local Helsinki-NLP/opus-mt-en-es, GPU) las 'anchor' de data/ft/train.jsonl -> data/ft/train_es.jsonl (misma tecnica).
NO usa las alertas de tests/espanol (esas son el examen). Los nombres de herramientas pueden salir deformados por la traduccion automatica."""
import json, time
import torch
from transformers import MarianMTModel, MarianTokenizer
N = "Helsinki-NLP/opus-mt-en-es"
tok = MarianTokenizer.from_pretrained(N); mod = MarianMTModel.from_pretrained(N, dtype=torch.float16).cuda().eval()
rows = [json.loads(l) for l in open("data/ft/train.jsonl")]
src = [r["anchor"] for r in rows]; out = []; t0 = time.time()
for i in range(0, len(src), 48):
    enc = tok(src[i:i + 48], return_tensors="pt", padding=True, truncation=True, max_length=128).to("cuda")
    with torch.no_grad():
        g = mod.generate(**enc, num_beams=3, max_new_tokens=128)
    out += tok.batch_decode(g, skip_special_tokens=True)
    if (i // 48) % 20 == 0: print(f"{i}/{len(src)} {time.time() - t0:.0f}s", flush=True)
with open("data/ft/train_es.jsonl", "w") as f:
    for r, es in zip(rows, out):
        f.write(json.dumps({"anchor": es, "anchor_en": r["anchor"], "tecnica": r["tecnica"], "origen": r["origen"]}, ensure_ascii=False) + "\n")
print("LISTO", len(out), f"{time.time() - t0:.0f}s")
for a, b in list(zip(src, out))[:4] + list(zip(src, out))[2000:2004]: print(" EN:", a[:90], "\n ES:", b[:90])
