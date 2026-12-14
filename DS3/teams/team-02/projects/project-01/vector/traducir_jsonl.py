#!/usr/bin/env python3
"""Traduce el campo 'anchor' de un jsonl EN->ES con Helsinki-NLP/opus-mt-en-es (local, GPU). Uso: traducir_jsonl.py entrada.jsonl salida.jsonl"""
import json, sys, time
import torch
from transformers import MarianMTModel, MarianTokenizer
N = "Helsinki-NLP/opus-mt-en-es"; tk = MarianTokenizer.from_pretrained(N); mt = MarianMTModel.from_pretrained(N, dtype=torch.float16).cuda().eval()
rows = [json.loads(l) for l in open(sys.argv[1])]; out = []; t0 = time.time()
for i in range(0, len(rows), 48):
    e = tk([r["anchor"] for r in rows[i:i + 48]], return_tensors="pt", padding=True, truncation=True, max_length=128).to("cuda")
    with torch.no_grad(): g = mt.generate(**e, num_beams=3, max_new_tokens=128)
    out += tk.batch_decode(g, skip_special_tokens=True)
    if (i // 48) % 10 == 0: print(f"{i}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
with open(sys.argv[2], "w") as f:
    for r, es in zip(rows, out): f.write(json.dumps({**r, "anchor_en": r["anchor"], "anchor": es}, ensure_ascii=False) + "\n")
print("LISTO", len(out), f"{time.time() - t0:.0f}s")
