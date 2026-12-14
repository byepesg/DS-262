"""Calibra el umbral del aviso 'parecido a un caso anterior' con la memoria actual, SIN etiquetas (consultas nulas). Correrlo cuando la memoria haya crecido (p. ej. a diario o al duplicarse).
Uso: .venv/bin/python -I scripts/calibrar_umbral.py"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import memoria  # noqa: E402

print(memoria.calibrar_umbral())
