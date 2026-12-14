#!/usr/bin/env python3
"""Fine-tuning contrastivo de multilingual-e5-base con tripletas (anchor, positivo, negativo dificil).

Perdida: MultipleNegativesRankingLoss. Cada ejemplo se compara con su negativo dificil Y con los positivos/negativos de los
demas ejemplos del lote (in-batch negatives). NO_DUPLICATES evita que dos ejemplos del lote compartan el mismo texto
positivo (serian "falsos negativos"). Uso: .venv/bin/python -I vector/ft_entrenar.py [epocas] [nombre_salida]
"""
import json
import sys
import time
from pathlib import Path

from datasets import Dataset
from sentence_transformers import SentenceTransformer, SentenceTransformerTrainer, SentenceTransformerTrainingArguments
from sentence_transformers.losses import MultipleNegativesRankingLoss
from sentence_transformers.training_args import BatchSamplers

RAIZ = Path(__file__).parent.parent
EPOCAS = float(sys.argv[1]) if len(sys.argv) > 1 else 1
SALIDA = RAIZ / "data" / "ft" / (sys.argv[2] if len(sys.argv) > 2 else "e5-base-aegis-v1")

filas = [json.loads(l) for l in (RAIZ / "data" / "ft" / "train.jsonl").read_text().splitlines()]
ds = Dataset.from_dict({"anchor": ["query: " + r["anchor"] for r in filas],
                        "positive": ["passage: " + r["positive"] for r in filas],
                        "negative": ["passage: " + r["negative"] for r in filas]})
modelo = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
modelo.max_seq_length = 192                       # los fragmentos largos se truncan: acelera mucho en CPU
args = SentenceTransformerTrainingArguments(
    output_dir=str(SALIDA / "_tmp"), num_train_epochs=EPOCAS, per_device_train_batch_size=32, learning_rate=2e-5,
    warmup_ratio=0.1, batch_sampler=BatchSamplers.NO_DUPLICATES, logging_steps=5, save_strategy="no",
    report_to="none", use_cpu=True, seed=7, dataloader_num_workers=0)
t0 = time.time()
SentenceTransformerTrainer(model=modelo, args=args, train_dataset=ds, loss=MultipleNegativesRankingLoss(modelo)).train()
modelo.save(str(SALIDA))
print(f"ENTRENAMIENTO LISTO en {(time.time() - t0) / 60:.1f} min -> {SALIDA}")
