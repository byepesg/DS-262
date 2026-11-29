"""Evaluador (reranker) Qwen3-Reranker en Modal: `puntuar` devuelve P(si) para pares (consulta, documento). Zero-shot o con adaptador LoRA entrenado.
Formato del modelo (tomado de memoria de su ficha, validado midiendo): instruccion + consulta + documento, respuesta yes/no, puntaje = softmax(no, yes)[yes]."""
import os
import modal
MODELO = os.environ.get("RERANKER", "Qwen/Qwen3-Reranker-4B")
imagen = (modal.Image.debian_slim(python_version="3.12").pip_install("torch", "transformers", "peft", "accelerate", "numpy", "huggingface_hub")
          .run_commands(f"python -c \"from huggingface_hub import snapshot_download; snapshot_download('{MODELO}')\""))
app = modal.App("aegis-reranker4b", image=imagen)
INSTR = "Given a description of observed security behavior, judge whether the MITRE ATT&CK technique document describes the technique it corresponds to"
PRE = "<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n"
SUF = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"

@app.function(gpu="A10G", timeout=30 * 60)
def puntuar(pares: list[list[str]]):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tk = AutoTokenizer.from_pretrained(MODELO, padding_side="left"); m = AutoModelForCausalLM.from_pretrained(MODELO, torch_dtype=torch.bfloat16).cuda().eval()
    si, no = tk.convert_tokens_to_ids("yes"), tk.convert_tokens_to_ids("no"); out = []
    for i in range(0, len(pares), 8):
        txt = [PRE + f"<Instruct>: {INSTR}\n<Query>: {q}\n<Document>: {d}" + SUF for q, d in pares[i:i + 8]]
        e = tk(txt, return_tensors="pt", padding=True, truncation=True, max_length=900).to("cuda")
        with torch.no_grad(): lg = m(**e).logits[:, -1, :]
        out += torch.softmax(torch.stack([lg[:, no], lg[:, si]], dim=1).float(), dim=1)[:, 1].tolist()
    return out
