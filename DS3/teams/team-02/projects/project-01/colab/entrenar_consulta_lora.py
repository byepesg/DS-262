#!/usr/bin/env python3
"""Afina el lado consulta de un Qwen3-Embedding grande con LoRA, contra documentos FIJOS (enriquecidos, embebidos con el modelo base antes de entrenar).
Uso: entrenar_consulta_lora.py <bundle> <salida> --modelo Qwen/Qwen3-Embedding-4B [--docs docs_enr.json --datos train_op10.jsonl --epocas 3 --lr 1e-4 --r 64 --escala 30]
Guarda E_enr.npy, el adaptador por epoca y el modelo FUSIONADO de la ultima epoca en <salida>/final (para servirlo sin peft)."""
import argparse, json, random, time
from pathlib import Path
import numpy as np, torch, torch.nn.functional as F
from sentence_transformers import SentenceTransformer
from peft import LoraConfig, get_peft_model

ap = argparse.ArgumentParser()
ap.add_argument("bundle"); ap.add_argument("salida"); ap.add_argument("--modelo", default="Qwen/Qwen3-Embedding-4B")
ap.add_argument("--docs", default="docs_enr.json"); ap.add_argument("--datos", default="train_op10.jsonl")
ap.add_argument("--epocas", type=int, default=3); ap.add_argument("--lr", type=float, default=1e-4); ap.add_argument("--r", type=int, default=64)
ap.add_argument("--escala", type=float, default=30.0); ap.add_argument("--max-min", type=float, default=35.0); ap.add_argument("--semilla", type=int, default=7)
ap.add_argument("--excluir", default="")      # archivo json con ids de tecnica a EXCLUIR del entrenamiento (validacion cruzada)
a = ap.parse_args(); LOTE, MICRO = 32, 8
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
torch.manual_seed(a.semilla); random.seed(a.semilla); B = Path(a.bundle); S = Path(a.salida); S.mkdir(parents=True, exist_ok=True)
ents = json.loads((B / "ents.json").read_text()); idx = {e: i for i, e in enumerate(ents)}
m = SentenceTransformer(a.modelo, device="cuda", model_kwargs={"torch_dtype": torch.bfloat16}); m.max_seq_length = 512
dd = json.loads((B / a.docs).read_text())
E = m.encode([dd[e] for e in ents], batch_size=8, convert_to_tensor=True, normalize_embeddings=True, show_progress_bar=False).float().cuda()
np.save(S / "E_enr.npy", E.cpu().numpy()); m.max_seq_length = 96; print(f"documentos embebidos: {tuple(E.shape)} con {a.modelo}", flush=True)
fam = [e.split(".")[0] for e in ents]
mismo = torch.tensor([[fam[i] == fam[j] for j in range(len(ents))] for i in range(len(ents))]).cuda()
excl = set(json.loads((B / a.excluir).read_text())) if a.excluir else set()
X = [(INS + r["anchor"], idx[r["tecnica"]]) for r in map(json.loads, (B / a.datos).read_text().splitlines()) if r["tecnica"] not in excl]
print(f"ejemplos de entrenamiento: {len(X)} (excluidas {len(excl)} tecnicas)", flush=True)
hf = m[0].auto_model; hf.gradient_checkpointing_enable(); hf.enable_input_require_grads()
cfg = LoraConfig(r=a.r, lora_alpha=2 * a.r, lora_dropout=0.05, target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"], task_type="FEATURE_EXTRACTION")
pm = get_peft_model(hf, cfg); m[0].auto_model = pm
ent = [p for p in pm.parameters() if p.requires_grad]; print(f"parametros LoRA entrenables: {sum(p.numel() for p in ent)/1e6:.0f}M", flush=True)
opt = torch.optim.AdamW(ent, lr=a.lr, weight_decay=0.01); total = a.epocas * ((len(X) + LOTE - 1) // LOTE)
sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / (0.1 * total)) * max(0.0, 1 - s / total))
def cod(txt):
    m.train(True); f = {k: (v.cuda() if torch.is_tensor(v) else v) for k, v in m.tokenize(txt).items()}
    with torch.autocast("cuda", dtype=torch.bfloat16): out = m(f)["sentence_embedding"]
    return F.normalize(out.float(), dim=-1)
t0, paso = time.time(), 0
for ep in range(1, a.epocas + 1):
    random.shuffle(X); suma = 0.0
    for i in range(0, len(X), LOTE):
        lote = X[i:i + LOTE]; opt.zero_grad(); ll = 0.0
        for k in range(0, len(lote), MICRO):
            mi = lote[k:k + MICRO]; q = cod([t for t, _ in mi]); y = torch.tensor([j for _, j in mi], device="cuda")
            lg = (q @ E.T) * a.escala; mk = mismo[y].clone(); mk[torch.arange(len(y), device="cuda"), y] = False
            loss = F.cross_entropy(lg.masked_fill(mk, -1e4), y) * (len(mi) / len(lote)); loss.backward(); ll += loss.item()
        torch.nn.utils.clip_grad_norm_(ent, 1.0); opt.step(); sch.step(); paso += 1; suma += ll * len(lote)
        if paso % 20 == 0: print(f"  epoca {ep} paso {paso}/{total} | perdida {ll:.3f} | {(time.time()-t0)/60:.1f} min | GPU max {torch.cuda.max_memory_allocated()/1e9:.1f} GB", flush=True)
        if (time.time() - t0) / 60 > a.max_min: break
    print(f"epoca {ep} | perdida {suma/len(X):.3f} | {(time.time()-t0)/60:.1f} min", flush=True); pm.save_pretrained(str(S / f"adaptador_ep{ep}"))
    if (time.time() - t0) / 60 > a.max_min: print("tope de tiempo: se guarda y se corta", flush=True); break
m[0].auto_model = pm.merge_and_unload(); m.save(str(S / "final")); print("LISTO (modelo fusionado en final/)", flush=True)
