#!/usr/bin/env python3
"""E23 (exploratorio, SOLO B; C ya se uso): rerank con distintos modelos Gemini y N candidatos sobre la fusion de E20 (consulta titulo+descripcion)."""
import re, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
from exp_rico import AUD, B, D, m, pos, res, sp, texto, rrf, lista_densa
from local_eval import tec
from cargar import clave_gemini
from gemini_http import post
from rerank import INSTR, _ID
from sentence_transformers import SentenceTransformer
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
DQ = np.load("data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
desc = {}
for c in tec:
    if c["n_fragmento"] == 0:
        t = c["texto"].split(". ", 1); desc[c["entity_id"]] = f"{c['nombre']}: {t[1].split('. ')[0] if len(t) > 1 else ''}"
T = [texto(c, "t+desc") for c in B]
Qv2 = m.encode(["query: " + t for t in T], normalize_embeddings=True, show_progress_bar=False)
q = SentenceTransformer("data/ft/q-qwen3/ep1", device="cuda", model_kwargs={"torch_dtype": torch.float16}); q.max_seq_length = 160
Qq = q.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
F = [rrf([lista_densa(Qv2[i], D, 40), lista_densa(Qq[i], DQ, 40), sp(T[i], 40)], k=20, top=40) for i in range(len(B))]
def rr(modelo, alerta, cand):
    lista = "\n".join(f"{i + 1}. {e}: {d[:230]}" for i, (e, d) in enumerate(cand))
    cuerpo = {"systemInstruction": {"parts": [{"text": INSTR}]},
              "contents": [{"role": "user", "parts": [{"text": f"<alerta>\n{alerta[:1500]}\n</alerta>\n\nCandidates:\n{lista}"}]}],
              "generationConfig": {"temperature": 0, "maxOutputTokens": 400}}
    try:
        resp = post(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent", clave_gemini(), cuerpo)
        txt = resp["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError): txt = ""
    v = {e for e, _ in cand}; el = list(dict.fromkeys(i for i in _ID.findall(txt) if i in v))
    return el + [e for e, _ in cand if e not in el]
def ev(nom, L):
    cru = [pos(l, set(c["esperado"])) for l, c in zip(L, B)]; aud = [pos(l, set(AUD[c["sigma_id"]]["aceptadas"])) for l, c in zip(L, B)]
    print(f"{nom:<40}| {res(cru):<22}| {res(aud)}", flush=True)
print(f"{'rerank (B, exploratorio)':<40}| {'CRUDA':<22}| AUDITADA")
ev("sin rerank (fusion)", F)
for modelo in ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.1-pro-preview"):
    for N in (12, 20):
        try:
            L = [rr(modelo, T[i], [(e, desc[e]) for e in F[i][:N]]) + F[i][N:] for i in range(len(B))]
            ev(f"{modelo} top-{N}", L)
        except SystemExit as e:
            print(f"{modelo} top-{N}: ERROR {e}", flush=True); break
