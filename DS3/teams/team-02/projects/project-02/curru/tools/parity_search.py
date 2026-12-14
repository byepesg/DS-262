"""Search parity: the Rust binary (local quantized model + Qdrant) against the reference implementation (Modal GPU + Qdrant), on exam queries.
Usage: CURRU_CONFIG=... AEGIS_REPO=~/aegis ~/aegis/.venv/bin/python -I parity_search.py <curru-binary> [n]"""
import json, os, subprocess, sys
from pathlib import Path
repo = Path(os.environ.get("AEGIS_REPO", "~/aegis")).expanduser(); sys.path.insert(0, str(repo))
from app import buscador  # noqa: E402
exe, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40
data = json.loads((repo / "tests/espanol/consultas_operador.json").read_text()); step = max(1, len(data) // n); sample = data[::step][:n]
same1 = ov = ok_r = ok_p = 0
for q in sample:
    py = [c["id"] for c in buscador.buscar(q["consulta"], 10)["candidatas"]]
    rs = [h["id"] for h in json.loads(subprocess.run([exe, "search", q["consulta"], "-k", "10", "--json"], capture_output=True, text=True, check=True).stdout)]
    same1 += py[0] == rs[0]; ov += len(set(py) & set(rs)) / 10; ok_p += q["tecnica"] in py; ok_r += q["tecnica"] in rs
m = len(sample)
print(json.dumps({"queries": m, "same_top1": round(same1 / m, 3), "top10_overlap": round(ov / m, 3), "top10_hit_reference_impl": round(ok_p / m, 3), "top10_hit_rust": round(ok_r / m, 3)}))
