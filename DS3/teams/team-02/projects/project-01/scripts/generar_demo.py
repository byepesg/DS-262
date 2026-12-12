"""Genera datos de demostracion SUCIOS con verdad conocida, en formato Wazuh 5.0 (findings), para probar el agrupador de incidentes y el riesgo.
Mezcla: ataques de varias etapas (algunos parciales), falsos positivos que parecen ataques, tareas legitimas, y ruido de fondo; con contaminacion cruzada a proposito
(cuenta de servicio y IP compartidas entre un ataque y trabajo legitimo). TODO ES SINTETICO e incluye mis supuestos; sirve para probar el algoritmo, no para afirmar nada del mundo real.
La verdad de cada evento (escenario y tipo) NO va en el documento de Mongo: se guarda aparte en data/demo_verdad_<semilla>.json para que el motor no pueda usarla.
Uso (desde ~/aegis):  .venv/bin/python -I scripts/generar_demo.py [--semilla 1] [--cargar] [--borrar]
  --cargar: inserta en `alerts` (fuente "demo-sintetico"). --borrar: elimina SOLO documentos con fuente demo-sintetico o laboratorio-wazuh5."""
import json
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))

CAT = {  # clave: (titulo, nivel, tecnica, tactica, integracion, accion)
    "login_fail_user": ("Fallo de autenticación de {user}", "low", "T1110", "TA0006", "system-auth", "authentication-failure"),
    "ssh_fail": ("SSH: intentos fallidos desde {ip}", "medium", "T1110", "TA0006", "system-auth", "authentication-failure"),
    "login_ok_after_fail": ("Inicio de sesión correcto de {user} tras fallos repetidos", "medium", "T1078", "TA0001", "system-auth", "logged-in"),
    "sudo_admin": ("Uso de sudo por {user}", "informational", "T1548.003", "TA0004", "system-auth", "sudo"),
    "sudo_new": ("Uso de sudo por una cuenta recién creada ({user})", "high", "T1548.003", "TA0004", "system-auth", "sudo"),
    "user_created": ("Se creó la cuenta local {user}", "high", "T1136.001", "TA0003", "system-auth", "user-created"),
    "disc_enum": ("Enumeración de archivos y del sistema por {user}", "informational", "T1083", "TA0007", "windows-security", "process-created"),
    "fim_change": ("Archivo del sistema modificado en {host}", "low", "T1565.001", "TA0040", "fim", "file-modified"),
    "service_start": ("Servicio nuevo instalado en {host}", "low", "T1543.003", "TA0003", "windows-security", "service-installed"),
    "sched_legit": ("Tarea programada creada por {user}", "low", "T1053.005", "TA0003", "windows-security", "scheduled-task-created"),
    "ps_script": ("PowerShell ejecutó un script ({user})", "low", "T1059.001", "TA0002", "windows-security", "process-created"),
    "office_ps_enc": ("PowerShell con comando codificado lanzado desde Word ({user})", "high", "T1059.001", "TA0002", "windows-security", "process-created"),
    "schtasks_rundll": ("Tarea programada que ejecuta rundll32 desde una carpeta de usuario ({user})", "high", "T1053.005", "TA0003", "windows-security", "scheduled-task-created"),
    "lsass_access": ("Acceso a la memoria de lsass.exe por {user}", "critical", "T1003.001", "TA0006", "windows-security", "process-access"),
    "smb_admin": ("Conexión a un recurso administrativo de {host2} por {user}", "high", "T1021.002", "TA0008", "windows-security", "network-connection"),
    "role_change": ("Cambio de rol a administrador por una cuenta no administradora ({user})", "high", "T1098", "TA0004", "ledger-web", "role_change"),
    "bulk_export": ("Exportación masiva de datos por {user} desde fuera de la red", "high", "T1213", "TA0009", "ledger-web", "bulk_export"),
    "web_login_fail": ("ledger-web: inicio de sesión fallido desde fuera de la red ({ip})", "medium", "T1110", "TA0006", "ledger-web", "login_failure"),
    "cloud_login": ("Inicio de sesión en la nube desde un país nuevo ({user})", "medium", "T1078.004", "TA0001", "cloud-audit", "login-success"),
    "archive_data": ("Se comprimió una gran cantidad de archivos ({user})", "medium", "T1560.001", "TA0009", "windows-security", "process-created"),
    "exfil_upload": ("Subida grande de datos a un servicio externo ({user})", "high", "T1567", "TA0010", "network", "upload"),
}
RUIDO = ["login_fail_user", "sudo_admin", "disc_enum", "fim_change", "service_start", "sched_legit", "ps_script"]
USUARIOS = [f"{n}.{a}" for n in ("ana", "luis", "marta", "pedro", "sofia", "diego", "carla", "juan", "elena", "raul") for a in ("ruiz", "mora", "vega", "diaz")][:36] + ["root", "SYSTEM", "svc-backup", "svc-monitor"]
HOSTS = [f"srv-{x}{i:02d}" for x in ("web", "db", "app") for i in range(1, 5)] + [f"WS-{i:03d}" for i in range(10, 40)]
NAT = "198.51.100.20"            # IP de salida de la oficina: la comparten muchas personas


class Gen:
    def __init__(self, semilla, base):
        self.r = random.Random(semilla); self.base = base; self.n = 0; self.ev = []; self.verdad = {}; self.sem = semilla

    def ext_ip(self): return f"{self.r.choice([45, 91, 185, 203, 77])}.{self.r.randrange(1, 250)}.{self.r.randrange(1, 250)}.{self.r.randrange(2, 250)}"

    def en(self, dias, hora=None):
        t = self.base + timedelta(days=dias, seconds=self.r.randrange(0, 86000) if hora is None else hora * 3600 + self.r.randrange(0, 3000))
        return t

    def add(self, t, clave, escenario, tipo, host="", ip="", user="", host2="", dup=False):
        tit, niv, tec, tac, integ, acc = CAT[clave]
        self.n += 1; d = {"id": f"demo{self.sem}-{self.n}", "@timestamp": t.isoformat(), "event": {"start": t.isoformat(), "action": acc},
                          "wazuh": {"rule": {"id": str(uuid.uuid5(uuid.NAMESPACE_DNS, clave)), "level": niv, "title": tit.format(user=user, ip=ip, host=host, host2=host2),
                                             "mitre": {"technique": {"id": [tec]}, "tactic": {"id": [tac]}}}, "integration": {"name": integ}, "agent": {"name": host}}}
        if ip: d["source"] = {"ip": ip}
        if user: d["user"] = {"name": user}
        self.ev.append(d); self.verdad[d["id"]] = {"escenario": escenario, "tipo": tipo}
        if dup:                                               # el mismo evento llega dos veces con otro id (como en el laboratorio)
            e = json.loads(json.dumps(d)); self.n += 1; e["id"] = f"demo{self.sem}-{self.n}"; self.ev.append(e); self.verdad[e["id"]] = {"escenario": escenario, "tipo": tipo}

    # ---------------- ataques (verdad = "ataque") ----------------
    def ssh(self, k, t0, ip=None, host=None, usr="deploy", parcial=False):
        ip = ip or self.ext_ip(); host = host or self.r.choice(HOSTS[:12]); t = t0; e = f"ataque-ssh-{k}"
        for _ in range(self.r.randrange(8, 36)): self.add(t, "ssh_fail", e, "ataque", host, ip, "admin"); t += timedelta(seconds=self.r.randrange(1, 6))
        if parcial and self.r.random() < .5: return
        t += timedelta(seconds=40); self.add(t, "login_ok_after_fail", e, "ataque", host, ip, usr)
        if parcial and self.r.random() < .6: return
        t += timedelta(seconds=self.r.randrange(30, 200)); self.add(t, "sudo_new", e, "ataque", host, ip, usr)
        t += timedelta(seconds=self.r.randrange(30, 120)); self.add(t, "user_created", e, "ataque", host, ip, usr)

    def phish(self, k, t0, user=None, host=None, parcial=False):
        user = user or self.r.choice(USUARIOS[:30]); host = host or self.r.choice(HOSTS[12:]); t = t0; e = f"ataque-phish-{k}"
        self.add(t, "office_ps_enc", e, "ataque", host, "", user, dup=self.r.random() < .3)
        if parcial and self.r.random() < .5: return
        t += timedelta(seconds=self.r.randrange(60, 300)); self.add(t, "schtasks_rundll", e, "ataque", host, "", user)
        if parcial: return
        if self.r.random() < .7: t += timedelta(minutes=self.r.randrange(10, 60)); self.add(t, "lsass_access", e, "ataque", host, "", user)
        if self.r.random() < .6: t += timedelta(minutes=self.r.randrange(5, 40)); self.add(t, "smb_admin", e, "ataque", host, "", user, host2=self.r.choice(HOSTS[:12]))

    def web(self, k, t0, ip=None, victima=None, parcial=False):
        ip = ip or self.ext_ip(); victima = victima or self.r.choice(USUARIOS[:30]); t = t0; e = f"ataque-web-{k}"
        for u in self.r.sample(USUARIOS[:30], self.r.randrange(4, 14)) + [victima]: self.add(t, "web_login_fail", e, "ataque", "ledger-web", ip, u); t += timedelta(seconds=2)
        t += timedelta(seconds=50); self.add(t, "role_change", e, "ataque", "ledger-web", ip, victima)
        if parcial and self.r.random() < .5: return
        t += timedelta(seconds=40); self.add(t, "bulk_export", e, "ataque", "ledger-web", ip, victima)

    def cloud(self, k, t0, parcial=False):
        ip = self.ext_ip(); user = self.r.choice(USUARIOS[:30]); t = t0; e = f"ataque-nube-{k}"
        self.add(t, "cloud_login", e, "ataque", "cloud", ip, user)
        t += timedelta(minutes=self.r.randrange(2, 20)); self.add(t, "role_change", e, "ataque", "cloud", ip, user)
        if parcial: return
        t += timedelta(minutes=self.r.randrange(5, 40)); self.add(t, "archive_data", e, "ataque", "cloud", ip, user)
        t += timedelta(minutes=self.r.randrange(3, 30)); self.add(t, "exfil_upload", e, "ataque", "cloud", ip, user)

    # ---------------- falsos positivos y trabajo legitimo ----------------
    def escaner(self, k, t0):                                 # escaner de vulnerabilidades interno: MUCHOS fallos de login, nadie entra
        ip = "10.20.0.15"; t = t0; e = f"fp-escaner-{k}"
        for _ in range(self.r.randrange(40, 90)): self.add(t, "login_fail_user", e, "falso_positivo", self.r.choice(HOSTS), ip, self.r.choice(USUARIOS[:30])); t += timedelta(seconds=self.r.randrange(1, 8))
        for _ in range(self.r.randrange(3, 8)): self.add(t, "disc_enum", e, "falso_positivo", self.r.choice(HOSTS), ip, "SYSTEM"); t += timedelta(seconds=20)

    def respaldo(self, k, t0, extra_user=None):               # copia de seguridad nocturna: enumera, comprime, modifica archivos (parece coleccion/exfiltracion)
        e = f"fp-respaldo-{k}"; t = t0; host = "SRV-BKP"
        for _ in range(self.r.randrange(5, 12)): self.add(t, "disc_enum", e, "falso_positivo", host, "", "svc-backup"); t += timedelta(minutes=self.r.randrange(1, 6))
        for _ in range(self.r.randrange(2, 5)): self.add(t, "archive_data", e, "falso_positivo", host, "", "svc-backup"); t += timedelta(minutes=3)
        self.add(t, "fim_change", e, "falso_positivo", host, "", "svc-backup")

    def admin_ti(self, k, t0):                                # mantenimiento: sudo, servicio nuevo, tarea programada, script
        e = f"fp-ti-{k}"; t = t0; u = "it.ops"; host = self.r.choice(HOSTS); ip = "10.20.1.50"
        for c in ("sudo_admin", "sudo_admin", "service_start", "sched_legit", "ps_script"):
            self.add(t, c, e, "falso_positivo", host, ip, u); t += timedelta(minutes=self.r.randrange(1, 12))

    def pentest(self, k, t0):                                 # prueba de penetracion AUTORIZADA: identica a un ataque SSH; indistinguible por construccion
        self.ssh(k, t0, ip="10.99.0.7", usr="pentest", parcial=False)
        for e in self.verdad.values():
            if e["escenario"] == f"ataque-ssh-{k}": e.update(escenario=f"autorizado-pentest-{k}", tipo="autorizado")

    def fondo(self, n):
        for i in range(n):
            c = self.r.choice(RUIDO); u = self.r.choice(USUARIOS); h = self.r.choice(HOSTS)
            self.add(self.en(self.r.uniform(0, 7)), c, f"ruido-{i}", "ruido", h, self.r.choice(["", "", NAT, f"10.20.{self.r.randrange(0, 5)}.{self.r.randrange(2, 200)}"]), u if self.r.random() > .12 else "")


def generar(semilla: int, base=None):
    base = base or datetime(2026, 11, 20, tzinfo=timezone.utc)
    g = Gen(semilla, base); r = g.r
    for k in range(4): g.ssh(k, g.en(r.uniform(0, 6.8)), parcial=k >= 2)
    for k in range(4): g.phish(k, g.en(r.uniform(0, 6.8)), parcial=k >= 2)
    for k in range(3): g.web(k, g.en(r.uniform(0, 6.8)), parcial=k == 2)
    for k in range(2): g.cloud(k, g.en(r.uniform(0, 6.8)), parcial=k == 1)
    # contaminacion cruzada a proposito
    t = g.en(3.1, 2); g.respaldo("noche-contaminada", t); g.phish("usa-cuenta-de-servicio", t + timedelta(minutes=12), user="svc-backup", host="SRV-BKP")          # el atacante usa la cuenta del respaldo
    g.web("desde-la-oficina", g.en(4.5, 10), ip=NAT)                                                                                                       # ataque desde la IP que comparte toda la oficina
    for i in range(3): g.add(g.en(4.5, 10) + timedelta(minutes=i), "login_fail_user", f"ruido-nat-{i}", "ruido", r.choice(HOSTS), NAT, r.choice(USUARIOS[:30]))  # personas legitimas con esa misma IP
    for k in range(3): g.escaner(k, g.en(k * 2.3 + .2, 3))
    for k in range(7): g.respaldo(k, g.en(k, 1))
    for k in range(4): g.admin_ti(k, g.en(r.uniform(0, 6.5), 9))
    for k in range(2): g.pentest(k, g.en(r.uniform(1, 5), 14))
    g.fondo(300)
    return g.ev, g.verdad


def main():
    sem = int(sys.argv[sys.argv.index("--semilla") + 1]) if "--semilla" in sys.argv else 1
    if "--borrar" in sys.argv or "--cargar" in sys.argv:
        from app import almacen
        col = almacen.db().alerts
        if "--borrar" in sys.argv:
            print("borrados", col.delete_many({"fuente": {"$in": ["demo-sintetico", "laboratorio-wazuh5"]}}).deleted_count, "documentos de ejemplo")
    ev, verdad = generar(sem)
    (R / f"data/demo_verdad_{sem}.json").write_text(json.dumps(verdad, indent=0))
    print(f"generados {len(ev)} eventos (semilla {sem}); verdad en data/demo_verdad_{sem}.json")
    if "--cargar" in sys.argv:
        from app import almacen, wazuh
        ing = wazuh.Ingestor(almacen.guardar_alerta, buscar_semantico=None, nivel_min=0)
        for a in json.loads((R / "tests/findings_wazuh5_reales.json").read_text()): ing.recibir(a, "laboratorio-wazuh5")
        for a in ev: ing.recibir(a, "demo-sintetico")
        print(f"cargados {len(ing.procesar(5000))} | {ing.stats}")


if __name__ == "__main__":
    main()
