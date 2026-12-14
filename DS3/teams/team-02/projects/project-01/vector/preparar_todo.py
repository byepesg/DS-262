"""Pre-calcula (y cachea) las listas de A, B y C. NO muestra metricas de C: ese conjunto se evalua una sola vez al final."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from lab import RAIZ, preparar
qs = []
for f in ("casos_busqueda.json", "casos_sigma_B.json", "casos_sigma_C_congelado.json"):
    qs += [c["consulta"] for c in json.loads((RAIZ / "tests" / f).read_text())]
r = preparar(qs)
print("consultas preparadas:", len(r))
