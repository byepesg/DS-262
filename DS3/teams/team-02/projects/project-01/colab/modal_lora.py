"""Entrenamiento LoRA del lado consulta de Qwen3-Embedding grande (Modal) y servicio de consultas (embeber) con el modelo ya entrenado.
Se sube SOLO colab/bundle_q (datos de entrenamiento + documentos). Las consultas de examen se mandan aparte, en la llamada a `embeber`, solo para obtener sus vectores.
    MODAL_GPU=A10G MODELO=Qwen/Qwen3-Embedding-4B .venv/bin/modal run colab/modal_lora.py --salida q-4b-enr
Topes: 50 min de GPU por corrida (timeout) y --max-min dentro del entrenamiento."""
import os, subprocess
import modal

GPU = os.environ.get("MODAL_GPU", "A10G"); MODELO = os.environ.get("MODELO", "Qwen/Qwen3-Embedding-4B")
imagen = (modal.Image.debian_slim(python_version="3.12")
          .pip_install("torch", "transformers", "sentence-transformers", "numpy", "huggingface_hub", "peft", "accelerate")
          .run_commands(f"python -c \"from huggingface_hub import snapshot_download; snapshot_download('{MODELO}')\"")
          .add_local_dir("colab/bundle_q", "/bundle").add_local_file("colab/entrenar_consulta_lora.py", "/entrenar.py"))
app = modal.App("aegis-lora", image=imagen); vol = modal.Volume.from_name("aegis-qwen3q", create_if_missing=True)

@app.function(gpu=GPU, timeout=50 * 60, volumes={"/out": vol})
def entrenar(salida: str, args: list[str], modelo: str):
    r = subprocess.run(["python", "/entrenar.py", "/bundle", f"/out/{salida}", "--modelo", modelo, *args], check=False); vol.commit(); return r.returncode

@app.function(gpu="A10G", timeout=15 * 60, volumes={"/out": vol})
def embeber(salida: str, textos: list[str], instruccion: str = ""):
    """Servicio de consultas: devuelve los vectores de `textos` con el modelo entrenado en /out/<salida>/final."""
    import torch
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(f"/out/{salida}/final", device="cuda", model_kwargs={"torch_dtype": torch.bfloat16}); m.max_seq_length = 160
    return m.encode([instruccion + t for t in textos], batch_size=16, normalize_embeddings=True, show_progress_bar=False).astype("float32").tolist()

@app.function(gpu="A10G", timeout=25 * 60, volumes={"/out": vol})
def embeber_adaptador(salida: str, ep: int, textos: list[str], instruccion: str, modelo: str):
    """Como `embeber`, pero con el modelo base + el adaptador LoRA de una epoca concreta (para comparar puntos de control)."""
    import torch
    from peft import PeftModel
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(modelo, device="cuda", model_kwargs={"torch_dtype": torch.bfloat16}); m.max_seq_length = 160
    m[0].auto_model = PeftModel.from_pretrained(m[0].auto_model, f"/out/{salida}/adaptador_ep{ep}").eval()
    return m.encode([instruccion + t for t in textos], batch_size=16, normalize_embeddings=True, show_progress_bar=False).astype("float32").tolist()

@app.local_entrypoint()
def main(salida: str = "q-4b-enr", epocas: int = 3, lr: float = 1e-4, r: int = 64, datos: str = "train_op10.jsonl", docs: str = "docs_enr.json", excluir: str = "", semilla: int = 7, max_min: float = 35.0, modelo: str = MODELO):
    args = ["--epocas", str(epocas), "--lr", str(lr), "--r", str(r), "--datos", datos, "--docs", docs, "--semilla", str(semilla), "--max-min", str(max_min)]
    if excluir: args += ["--excluir", excluir]
    print("modelo:", modelo); print("codigo de salida:", entrenar.remote(salida, args, modelo))
