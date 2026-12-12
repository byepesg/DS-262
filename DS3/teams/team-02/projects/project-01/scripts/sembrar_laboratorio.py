"""Carga datos de ejemplo en la coleccion `alerts` de AEGIS para ver la bandeja de incidentes.
  - 8 findings REALES de Wazuh 5.0 del laboratorio (tests/findings_wazuh5_reales.json)  -> fuente "laboratorio-wazuh5"
  - 3 incidentes SINTETICOS de demostracion (inventados aqui, con tiempos recientes)      -> fuente "demo-sintetico" (la interfaz los marca como demo)
Uso (desde ~/aegis):  .venv/bin/python -I scripts/sembrar_laboratorio.py [--borrar]
--borrar elimina SOLO documentos con esas dos fuentes; no toca nada mas."""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from app import almacen, wazuh  # noqa: E402

FUENTES = ["laboratorio-wazuh5", "demo-sintetico"]


def f(i, t, nivel, regla, titulo, tec, tac, accion, integ, agente, ip="", user=""):
    d = {"id": f"demo-{i}", "@timestamp": t.isoformat(), "event": {"start": t.isoformat(), "action": accion}, "wazuh": {"rule": {"id": regla, "level": nivel, "title": titulo,
         "mitre": {"technique": {"id": [tec]}, "tactic": {"id": [tac]}}}, "integration": {"name": integ}, "agent": {"name": agente}}}
    if ip: d["source"] = {"ip": ip}
    if user: d["user"] = {"name": user}
    return d


def demo():
    ahora = datetime.now(timezone.utc).replace(microsecond=0); out = []; n = 0
    t = ahora - timedelta(minutes=47)                                   # 1) SSH: fuerza bruta -> login -> sudo -> usuario nuevo
    for k in range(12):
        n += 1; out.append(f(n, t + timedelta(seconds=k * 3), "medium", "ssh-fail", "SSH: intentos fallidos desde una IP externa", "T1110", "TA0006", "authentication-failure", "system-auth", "srv-web01", "45.83.64.9", "admin"))
    for tec, tac, niv, tit, act, dt in (("T1078", "TA0001", "medium", "SSH: inicio de sesión correcto tras fallos repetidos", "logged-in", 80), ("T1548.003", "TA0004", "high", "Uso de sudo por una cuenta nueva", "sudo", 140), ("T1136.001", "TA0003", "high", "Se creó una cuenta local nueva", "user-created", 200)):
        n += 1; out.append(f(n, t + timedelta(seconds=dt), niv, "ssh-" + act, tit, tec, tac, act, "system-auth", "srv-web01", "45.83.64.9", "deploy"))
    t = ahora - timedelta(minutes=19)                                   # 2) Windows: PowerShell codificado -> tarea programada
    for tec, tac, tit, act, dt, user in (("T1059.001", "TA0002", "PowerShell con comando codificado lanzado desde Word", "process-created", 0, "m.torres"), ("T1053.005", "TA0003", "Tarea programada que ejecuta rundll32 desde una carpeta de usuario", "scheduled-task-created", 95, "m.torres")):
        n += 1; out.append(f(n, t + timedelta(seconds=dt), "high", "win-" + act, tit, tec, tac, act, "windows-security", "WS-014", "", user))
    t = ahora - timedelta(hours=2, minutes=5)                           # 3) ruido: descubrimiento repetido de una cuenta de servicio
    for k in range(6):
        n += 1; out.append(f(n, t + timedelta(minutes=k * 11), "informational", "disc-" + str(k % 2), "Enumeración de archivos y del sistema", "T1083" if k % 2 else "T1082", "TA0007", "process-created", "windows-security", "SRV-BKP", "", "svc-backup"))
    return out


def main():
    col = almacen.db().alerts
    if "--borrar" in sys.argv:
        r = col.delete_many({"fuente": {"$in": FUENTES}}); print(f"borrados {r.deleted_count} documentos de ejemplo"); return
    validas = wazuh.tecnicas_validas()
    ing = wazuh.Ingestor(almacen.guardar_alerta, buscar_semantico=None, nivel_min=0, validas=validas)
    reales = json.loads((R / "tests/findings_wazuh5_reales.json").read_text())
    for a in reales: ing.recibir(a, "laboratorio-wazuh5")
    for a in demo(): ing.recibir(a, "demo-sintetico")
    g = ing.procesar(500)
    print(f"guardados {len(g)} | {ing.stats}")


if __name__ == "__main__":
    main()
