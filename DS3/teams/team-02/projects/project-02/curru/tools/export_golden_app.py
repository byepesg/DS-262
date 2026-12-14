"""Exports what the reference (Python) implementation computes for the application logic, so the Rust port can be checked against it.
Usage: AEGIS_REPO=~/aegis ~/aegis/.venv/bin/python -I export_golden_app.py <out_dir>"""
import json, os, random, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
repo = Path(os.environ["AEGIS_REPO"]).expanduser(); sys.path.insert(0, str(repo))
from app import analisis, asistida, grafo_local, incidentes, indice, intencion, relevancia, tacticas, tecnicas_info  # noqa: E402
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rnd = random.Random(11); T0 = datetime(2026, 3, 10, 8, 0, tzinfo=timezone.utc)
tt = tacticas.tecnica_tactica()

# ---- scenarios of findings ----
alerts = []; n = 0
def add(t, title, ip="", user="", action="", tac=None, tech=None, score=26.7, host="host-1", ctx=None, fuente="synthetic"):
    global n; n += 1
    alerts.append({"wazuh_finding_id": f"f{n:05d}", "fecha": t, "ip": ip, "usuario": user, "accion": action, "tacticas": [tac] if tac else [], "puntaje": score, "descripcion": title, "agente": host, "fuente": fuente,
                   "contexto": ctx or {}, **({"technique_id": tech} if tech else {})})
t = T0                                                                             # A: brute force then login, sudo, new user (the lab chain)
for i in range(12): add(t + timedelta(seconds=3 * i), f"Failed authentication attempt - {rnd.choice(['admin', 'root', 'test', 'oracle'])}", "198.51.100.77", rnd.choice(["admin", "root", "test", "oracle"]), "authentication-failure", "TA0006", "T1110", 26.7, ctx={"proceso": "sshd", "resultado": "failure", "equipo": "host-1"})
add(t + timedelta(minutes=2), "Successful user authentication - ubuntu", "198.51.100.77", "ubuntu", "logged-in", "TA0001", "T1078", 13.3, ctx={"proceso": "sshd", "resultado": "success", "equipo": "host-1"})
add(t + timedelta(minutes=3), "Sudo command executed - ubuntu", "", "ubuntu", "sudo", "TA0004", "T1548", 26.7, ctx={"proceso": "sudo", "comando": "/usr/sbin/useradd labtest", "usuario_efectivo": "root", "resultado": "success", "equipo": "host-1"})
add(t + timedelta(minutes=3, seconds=5), "New user account created - labtest", "", "ubuntu", "useradd", "TA0003", "T1136", 26.7, ctx={"resultado": "success", "equipo": "host-1"})
# B: a long chain of one real group (so attribution can fire), two days, one account
perfiles = relevancia._datos()["perfiles"]; meta = relevancia._datos()["meta"]
g = max(((k, v) for k, v in perfiles.items() if len(v) >= 18), key=lambda kv: len(kv[1]))[0]
tecs = [x for x in sorted(perfiles[g]) if tt.get(x)][:16]
for i, x in enumerate(tecs): add(T0 + timedelta(hours=1 + 2.5 * i), f"Behavior matching {meta.get(x, {}).get('nombre', x)}", "203.0.113.50", "jdoe", "process-start", tt[x][0], x, 50.0 + i, host="srv-2", ctx={"proceso": "proc%d.exe" % i, "comando": f"proc{i}.exe --run", "equipo": "srv-2", "resultado": "success"})
for i in range(3): add(T0 + timedelta(hours=44 + i), "Large upload to cloud storage", "203.0.113.50", "jdoe", "upload", "TA0010", "T1567", 73.3, host="srv-2")
# C: encoded PowerShell from Office, scheduled task, role change, ransomware-ish impact
add(T0 + timedelta(days=1), "Encoded PowerShell launched by Word", "", "ana.ruiz", "process-start", "TA0002", "T1059", 60.0, host="pc-7", ctx={"proceso": "powershell.exe", "comando": "powershell -enc JABzAD0A", "equipo": "pc-7"})
add(T0 + timedelta(days=1, minutes=4), "Scheduled task created by user", "", "ana.ruiz", "schtasks", "TA0003", "T1053", 40.0, host="pc-7")
add(T0 + timedelta(days=1, minutes=9), "User role changed to administrator", "", "ana.ruiz", "role-change", "TA0004", "T1098", 55.0, host="pc-7")
add(T0 + timedelta(days=1, minutes=30), "Mass file encryption detected", "", "ana.ruiz", "file-write", "TA0040", "T1486", 90.0, host="pc-7", ctx={"proceso": "enc.exe", "equipo": "pc-7"})
for i in range(4): add(T0 + timedelta(days=1, minutes=40 + i), "Backup service stopped", "", "ana.ruiz", "service-stop", None, None, 20.0, host="pc-7")   # findings without technique or tactic
# D: noise: lone low findings, repeated titles, generic accounts, shared IPs, empty fields
for i in range(70):
    add(T0 + timedelta(minutes=rnd.randint(0, 3 * 1440)), rnd.choice(["Failed authentication attempt", "New service installed", "File modified in system folder", "Unusual network connection", "Role change"]),
        rnd.choice(["", "10.9.8.7", "172.16.5.4", "192.0.2.%d" % rnd.randint(1, 30)]), rnd.choice(["", "root", "system", "svc-backup", "SVC-Backup", "user%d" % rnd.randint(1, 15)]), rnd.choice(["authentication-failure", "logged-in", "sudo", "file-write", "service-install", ""]),
        rnd.choice([None, "TA0001", "TA0003", "TA0004", "TA0006", "TA0008"]), rnd.choice([None, "T1110", "T1078", "T1543", "T1021"]), rnd.choice([13.3, 26.7, 40.0, 73.3]), host=f"h{rnd.randint(1, 6)}")
for a in alerts: a["fecha"] = a["fecha"].isoformat()
for a in alerts: a["fecha"] = datetime.fromisoformat(a["fecha"])
inc = incidentes.construir(alerts)
for a in alerts: a["fecha"] = a["fecha"].isoformat()
(out / "app_alerts.json").write_text(json.dumps(alerts))

nt = {x["id"]: x["nombre"] for x in tacticas.orden()}; names = grafo_local.nombres_tecnicas()
analyses = {i["id"]: analisis.analizar(i, names, nt, None, lambda ids: grafo_local.expandir(ids), atribuir=relevancia.atribucion, utiles=lambda ms: relevancia.mitigaciones_utiles(ms, False)) for i in inc[:40]}
attributed = sum(1 for a in analyses.values() if a["contexto"]["grupos"])
print(f"alerts {len(alerts)} -> incidents {len(inc)}; analyses {len(analyses)}; with attribution {attributed}")

# ---- language ----
neg = json.loads((repo / "tests/intencion_negativos.json").read_text()); phrases = [x for v in neg.values() for x in v]
pos = ["muchos logins fallidos desde una IP contra varias cuentas", "powershell con comando codificado desde un documento de Word", "vi un proceso raro leyendo lsass.exe", "qué es T1110", "descríbemela", "y sus mitigaciones", "qué grupos la usan",
       "T1059.001", "una cuenta usó sudo y creó un usuario nuevo", "se borraron los logs de eventos", "el cliente de correo lanzó un adjunto .docm", "conexión saliente al puerto 4444", "dime algo", "mi cuenta bancaria", "el proceso de matrícula", "hola", "gracias!",
       "cuéntame de T1566", "cómo mitigo esto", "qué hago", "eso", "powershell", "ok", "explícamelo", "la cuenta del usuario se bloqueó", "evento 4625 repetido", "-enc JABz", "cve-2021-44228 en el servidor",
       "consultó quién estaba conectado y luego creó un usuario", "Una cuenta consultó grupos y permisos de dominio desde un equipo de usuario", "la cuenta usa sudo para leer archivos", "el atacante borró los logs de eventos",
       "qué grupos usan esto", "¿qué grupos la usan?", "quién usa T1110", "¿Quiénes lo usan?", "¿Quién está detrás de esto?", "APT29 lo usa", "¿Algún grupo usa esto?", "atribución de este incidente", "cuáles actores usan T1059"]
cases = [{"text": p, "ctx": c} for p in phrases + pos for c in (None, "T1110")]
language = [{"text": c["text"], "ctx": c["ctx"], "kind": list(intencion.clasificar(c["text"], c["ctx"])), "asks": sorted(relevancia.pregunta(c["text"]))} for c in cases]

# ---- catalog ----
ids = ["T1110", "T1055.012", "T1059.001", "T1548.003", "T1098.003", "T1486", "T1070.001", "T1566.001"]
cat = {"autocomplete": {q: indice.autocompletar(q, 6) for q in ["pow", "T1110", "brute", "cred", "T15", "zzz", "Laz", "mimi", "Ñ", " dns "]},
       "extract": {i: [tecnicas_info.extracto(i), (tecnicas_info.ficha(i) or {}).get("tacticas"), (tecnicas_info.ficha(i) or {}).get("subtecnicas")] for i in ids},
       "expand": {",".join(s): grafo_local.expandir(s) for s in [["T1110"], ["T1110", "T1110.003", "T1078"], ["T1059.001", "T1055.012"], ["T1548.003"], ["T1098.003"], ["T1486", "T1567.002"], ["T9999"], ["T1070.001", "T1055.012", "T1218"]]},
       "useful": {i: relevancia.mitigaciones_utiles((grafo_local.expandir([i]) or {"mitigaciones": []})["mitigaciones"], False) for i in ["T1110", "T1059.001", "T1486", "T1548.003"]}}

# ---- assisted query ----
ases = []
for c in json.loads((repo / "tests/asistida_casos.json").read_text()):
    resp = {**c["campos"]}
    if c.get("libre"): resp["descripcion"] = c["libre"]
    try: v = asistida.validar(c["tipo"], resp); comp = asistida.componer(c["tipo"], v); ases.append({"tipo": c["tipo"], "resp": resp, "valid": v, "compose": {**comp, "consultas": [list(x) for x in comp["consultas"]]}})
    except asistida.RespuestaInvalida as e: ases.append({"tipo": c["tipo"], "resp": resp, "error": str(e)})
ases.append({"tipo": "ejecucion", "resp": {"padre": "no_existe"}, "error": asistida.validar.__doc__ and "x"})
try: asistida.validar("ejecucion", {"padre": "no_existe"})
except asistida.RespuestaInvalida as e: ases[-1]["error"] = str(e)
try: asistida.validar("persistencia", {"sistema": "windows"})
except asistida.RespuestaInvalida as e: ases.append({"tipo": "persistencia", "resp": {"sistema": "windows"}, "error": str(e)})
(out / "formulario.json").write_text(json.dumps(asistida.FORMULARIO, ensure_ascii=False))

mix = [{"id": f"T{1000 + i}", "nombre": f"n{i}", "tacticas": ["Credential Access"] if i % 2 else ["Execution"], "plataformas": ["Windows"] if i % 3 else ["Linux"]} for i in range(15)]
fund = {"result": asistida.fundir([(mix[:10], 1.0), (mix[3:13], 1.3), (mix[5:], 0.7)], {"TA0006": 2, "TA0002": 1}, nt, "windows", k=10), "next": asistida.siguientes("ejecucion", {}, [{"puntaje": 1.0}, {"puntaje": 0.95}])}
(out / "app_golden.json").write_text(json.dumps({"incidents": inc, "analyses": analyses, "language": language, "catalog": cat, "assisted": ases, "fuse": fund,
    "attribution": [(relevancia.atribucion(set(tecs), 4)), relevancia.atribucion(set(tecs[:6]), 4)]}, ensure_ascii=False, default=str))
print("ok; assisted cases:", len(ases), "| language cases:", len(language))
