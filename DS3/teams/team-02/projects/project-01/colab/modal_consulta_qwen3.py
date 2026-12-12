"""Afina SOLO el lado consulta de Qwen3-Embedding-0.6B en una GPU de Modal (documentos FIJOS: matriz E de 706 tecnicas ya embebida).
Mismo metodo que vector/ft_consulta.py (softmax sobre 706 tecnicas, familia enmascarada). Solo se sube colab/bundle_q: textos de entrenamiento derivados
de ATT&CK/Sigma de entrenamiento + vectores publicos. NO se suben los casos de evaluacion (A/B/C), secretos ni datos de VMs.
No hay evaluacion dentro de Modal: se guarda un checkpoint por epoca y se evalua en local.
    MODAL_GPU=A10G .venv/bin/modal run colab/modal_consulta_qwen3.py --epocas 3
    .venv/bin/modal volume get aegis-qwen3q /q-qwen3 data/ft/
Tope duro: 40 min de GPU por corrida (timeout de Modal) y --max-min dentro del entrenamiento."""
import os
import subprocess

import modal

GPU = os.environ.get("MODAL_GPU", "A10G")
imagen = (modal.Image.debian_slim(python_version="3.12")
          .pip_install("torch", "transformers", "sentence-transformers", "numpy", "huggingface_hub")
          .run_commands("python -c \"from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-Embedding-0.6B')\"")
          .add_local_dir("colab/bundle_q", "/bundle")
          .add_local_file("colab/entrenar_consulta_qwen3.py", "/entrenar.py"))
app = modal.App("aegis-qwen3q", image=imagen)
vol = modal.Volume.from_name("aegis-qwen3q", create_if_missing=True)


@app.function(gpu=GPU, timeout=40 * 60, volumes={"/out": vol})
def entrenar(args: list[str], salida: str = "q-qwen3"):
    r = subprocess.run(["python", "/entrenar.py", "/bundle", f"/out/{salida}", *args], check=False)
    vol.commit()
    return r.returncode


@app.local_entrypoint()
def main(epocas: int = 3, lr: float = 1e-5, escala: float = 30.0, max_min: float = 30.0, max_pasos: int = 0, datos: str = "train.jsonl", salida: str = "q-qwen3", docs: str = ""):
    args = ["--datos", datos, "--epocas", str(epocas), "--lr", str(lr), "--escala", str(escala), "--max-min", str(max_min)]
    if docs:
        args += ["--docs", docs]
    if max_pasos:
        args += ["--max-pasos", str(max_pasos)]
    print("codigo de salida:", entrenar.remote(args, salida))
