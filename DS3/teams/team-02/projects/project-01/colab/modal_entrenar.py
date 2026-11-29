"""Entrena el reranker (LoRA) en una GPU de Modal. Solo se sube el paquete PUBLICO colab/bundle (ATT&CK/Sigma derivados) y el script.
Nada de secretos, ni de tus VMs, ni de datos de Wazuh, ni de los casos de evaluacion.

Prueba barata (centavos), para medir velocidad:
    .venv/bin/modal run colab/modal_entrenar.py --max-pasos 3 --acum 2
Corrida completa:
    .venv/bin/modal run colab/modal_entrenar.py --epocas 1
Descargar el adaptador:
    .venv/bin/modal volume get aegis-reranker /rr-modal data/ft/
GPU: variable MODAL_GPU (por defecto T4). Topes: 50 min duros por corrida (timeout de Modal) y --max-min dentro del entrenamiento (guarda antes de cortar).
"""
import os
import subprocess

import modal

GPU = os.environ.get("MODAL_GPU", "T4")
imagen = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("torch", "transformers", "peft", "accelerate", "sentencepiece", "protobuf", "huggingface_hub")
    # el modelo base (~2 GB) se descarga al CONSTRUIR la imagen (CPU, barato), no durante la corrida (GPU, se cobra)
    .run_commands("python -c \"from huggingface_hub import snapshot_download; snapshot_download('BAAI/bge-reranker-v2-m3')\"")
    .add_local_dir("colab/bundle", "/bundle")
    .add_local_file("colab/entrenar_reranker.py", "/entrenar_reranker.py")
)
app = modal.App("aegis-reranker", image=imagen)
vol = modal.Volume.from_name("aegis-reranker", create_if_missing=True)


@app.function(gpu=GPU, timeout=50 * 60, volumes={"/out": vol})      # tope DURO: 50 min de GPU por corrida
def entrenar(args: list[str]):
    r = subprocess.run(["python", "/entrenar_reranker.py", "/bundle", "/out/rr-modal", *args], check=False)
    vol.commit()
    return r.returncode


@app.local_entrypoint()
def main(epocas: float = 1.0, max_pasos: int = 0, acum: int = 16, long: int = 320, max_grupos: int = 0, max_min: float = 35.0):
    args = ["--epocas", str(epocas), "--acum", str(acum), "--long", str(long), "--max-min", str(max_min)]
    if max_pasos:
        args += ["--max-pasos", str(max_pasos)]
    if max_grupos:
        args += ["--max-grupos", str(max_grupos)]
    print("codigo de salida:", entrenar.remote(args))
