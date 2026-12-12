"""Exports a dataset and the incidents computed by the reference (Python) implementation, so the Rust port can be checked against it.
Usage: AEGIS_REPO=~/aegis ~/aegis/.venv/bin/python -I tools/export_golden.py <out_dir> [n_synthetic]"""
import json, os, random, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

repo = Path(os.environ["AEGIS_REPO"]).expanduser(); sys.path.insert(0, str(repo))
from app import almacen, incidentes  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
FIELDS = ("wazuh_finding_id", "fecha", "ip", "usuario", "accion", "tacticas", "technique_id", "puntaje", "descripcion", "agente", "fuente")

def dump(alerts, name):
    rows = [{k: (a[k].astimezone(timezone.utc).isoformat() if k == "fecha" else a.get(k)) for k in FIELDS if k in a or k == "fecha"} for a in alerts]
    (out / f"{name}.alerts.json").write_text(json.dumps(rows))
    t = time.perf_counter(); inc = incidentes.construir(alerts); dt = time.perf_counter() - t
    gold = [{"id": i["id"], "riesgo": i["riesgo"], "nivel": i["nivel"], "n": i["n_hallazgos"], "findings": sorted(h["id"] for h in i["hallazgos"]), "tacticas_en_orden": i["tacticas_en_orden"],
             "ips": i["ips"], "usuarios": i["usuarios"], "desglose": i["desglose"]} for i in inc]
    (out / f"{name}.golden.json").write_text(json.dumps(gold)); print(f"{name}: {len(alerts)} alerts -> {len(inc)} incidents, python {dt*1000:.0f} ms")

real = almacen.alertas_crudas(5000)
for a in real: a["fecha"] = a["fecha"] if a["fecha"].tzinfo else a["fecha"].replace(tzinfo=timezone.utc)
dump(real, "real")

n = int(sys.argv[2]) if len(sys.argv) > 2 else 0
if n:                                                     # synthetic: mixed traffic, shared accounts, brute force bursts followed by a login, generic users, repeated actors
    rnd = random.Random(7); t0 = datetime(2026, 11, 1, tzinfo=timezone.utc); tacs = ["TA0001", "TA0002", "TA0003", "TA0004", "TA0006", "TA0007", "TA0008", "TA0010", "TA0040"]
    ips = [f"10.{i // 250}.{i % 250}.{rnd.randint(1, 250)}" for i in range(max(50, n // 40))]; users = [f"user{i}" for i in range(max(50, n // 25))] + ["root", "system", "-", ""]
    rows = []
    for k in range(n):
        ip, u = rnd.choice(ips), rnd.choice(users); fail = rnd.random() < 0.3
        rows.append({"wazuh_finding_id": f"f{k}", "fecha": t0 + timedelta(seconds=rnd.randint(0, 14 * 86400)), "ip": ip if rnd.random() < 0.8 else "", "usuario": u,
                     "accion": "authentication-failure" if fail else rnd.choice(["logged-in", "sudo", "useradd", "file-write"]), "tacticas": rnd.sample(tacs, rnd.randint(0, 2)),
                     "technique_id": rnd.choice([None, "T1110", "T1078", "T1548.003"]), "puntaje": rnd.choice([20.0, 35.0, 50.0, 73.0, 90.0]), "descripcion": "x", "agente": f"h{k % 40}", "fuente": "synthetic"})
    dump(rows, f"synthetic_{n}")
