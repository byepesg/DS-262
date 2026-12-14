"""Incidentes: agrupa hallazgos de Wazuh en historias. Dos hallazgos quedan en el mismo incidente si comparten IP o usuario con menos de VENTANA_S de diferencia
(Union-Find de aegis.ds). NO se une por equipo: un mismo servidor aparece en muchisimos hallazgos sin relacion y fusionaria todo.
El riesgo es explicable y simple (constantes abajo); es el eje de ACTIVIDAD. El eje de PATRON (parecido con MITRE) es aparte y todavia no esta aqui."""
from __future__ import annotations

import hashlib
import math
import os
from datetime import datetime, timezone

from aegis.ds import UnionFind

from . import tacticas

VENTANA_S = 24 * 3600
USUARIOS_GENERICOS = {"", "-", "root", "system", "nt authority\\system", "unknown", "n/a"}      # unirlos fusionaria equipos enteros
PESO_TACTICA_EXTRA = 8.0      # cada etapa (tactica) distinta despues de la primera suma 8 puntos
TOPE_REPETICION = 12.0        # las repeticiones suman poco y con tope: 100 fallos no valen 100 veces un fallo
# En un fallo de autenticacion, user.name es la cuenta que se INTENTO adivinar (la victima), no quien actua: unir por usuario ahi fusionaria a todos los que tocaron esa cuenta.
# Los fallos se unen por IP; el usuario solo une las acciones donde es el actor (login correcto, sudo, cambio de rol...). Mismo criterio que usa risk_score.py del laboratorio.
ACCIONES_FALLO = {"authentication-failure", "login_failure", "login-failure", "logon-failure", "failed-login", "authentication_failure"}
ACCIONES_ACCESO = {"logged-in", "login-success", "login_success"}
FALLOS_MIN_SECUENCIA = 10     # fallos desde una IP en los 5 minutos previos a un acceso correcto desde esa misma IP (mismo criterio que risk_score.py del laboratorio)
VENTANA_SECUENCIA_S = 300
BONO_SECUENCIA = 25.0
NIVELES = [(85, "critico"), (60, "alto"), (30, "medio"), (0, "bajo")]   # un hallazgo suelto de severidad alta (73) es "alto", nunca "critico": critico exige una cadena


def _ts(d) -> float:
    if isinstance(d, (int, float)):
        return float(d)
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def nivel(riesgo: float) -> str:
    return next(n for piso, n in NIVELES if riesgo >= piso)


def hay_secuencia(alertas: list[dict]) -> bool:
    """Fuerza bruta seguida de acceso: >= 10 fallos desde una IP en los 5 minutos previos a un acceso correcto desde esa MISMA IP."""
    fallos: dict[str, list[float]] = {}
    for a in sorted(alertas, key=lambda x: _ts(x["fecha"])):
        ip, ac = a.get("ip") or "", (a.get("accion") or "").lower()
        if not ip:
            continue
        if ac in ACCIONES_FALLO:
            fallos.setdefault(ip, []).append(_ts(a["fecha"]))
        elif ac in ACCIONES_ACCESO:
            t = _ts(a["fecha"])
            if sum(1 for f in fallos.get(ip, []) if 0 <= t - f <= VENTANA_SECUENCIA_S) >= FALLOS_MIN_SECUENCIA:
                return True
    return False


def riesgo(alertas: list[dict], n_tacticas: int) -> tuple[float, dict]:
    """riesgo = puntaje maximo + 8 por cada etapa extra + min(12, 2*log2(repeticiones)) + 25 si hay fuerza bruta seguida de acceso. Devuelve (valor 0-100, desglose para mostrar el porque)."""
    base = max(a["puntaje"] for a in alertas)
    etapas = PESO_TACTICA_EXTRA * max(0, n_tacticas - 1)
    rep = min(TOPE_REPETICION, 2 * math.log2(len(alertas))) if len(alertas) > 1 else 0.0
    seq = BONO_SECUENCIA if hay_secuencia(alertas) else 0.0
    total = max(0.0, min(100.0, base + etapas + rep + seq))
    return round(total, 1), {"severidad_maxima": round(base, 1), "etapas_extra": round(etapas, 1), "repeticion": round(rep, 1), "secuencia": seq}


def ips_compartidas_config() -> set[str]:
    """IP que usan muchas personas o servicios (salida NAT de la oficina, escaneres, pruebas autorizadas). Unir por ellas fundiria incidentes que no tienen relacion: no se usan para unir. Config: AEGIS_IPS_COMPARTIDAS=ip1,ip2"""
    return {x.strip() for x in os.environ.get("AEGIS_IPS_COMPARTIDAS", "").split(",") if x.strip()}


def construir(alertas: list[dict], ventana_s: int = VENTANA_S, ips_compartidas: set[str] | None = None) -> list[dict]:
    """alertas: documentos de la coleccion `alerts` (con fecha, ip, usuario, tacticas, tecnica...). Devuelve incidentes de mayor a menor riesgo."""
    if not alertas:
        return []
    compartidas = ips_compartidas_config() if ips_compartidas is None else ips_compartidas
    nombres = {t["id"]: t["nombre"] for t in tacticas.orden()}
    lugar = {t["id"]: i for i, t in enumerate(tacticas.orden())}
    alertas = sorted(alertas, key=lambda a: _ts(a["fecha"]))
    uf: UnionFind[int] = UnionFind(range(len(alertas)))
    for clave in ("ip", "usuario"):
        ultimo: dict[str, int] = {}
        for i, a in enumerate(alertas):
            v = (a.get(clave) or "").strip().lower()
            if v in USUARIOS_GENERICOS or (clave == "ip" and v in compartidas) or (clave == "usuario" and (a.get("accion") or "").lower() in ACCIONES_FALLO):
                continue
            if v in ultimo and _ts(a["fecha"]) - _ts(alertas[ultimo[v]]["fecha"]) <= ventana_s:
                uf.union(ultimo[v], i)
            ultimo[v] = i
    salida = []
    for comp in uf.conjuntos():
        g = [alertas[i] for i in comp]                                       # ya en orden cronologico
        orden_t: list[str] = []
        for a in g:
            for t in a.get("tacticas") or []:
                if t not in orden_t:
                    orden_t.append(t)
        tecs: dict[str, int] = {}
        for a in g:
            if a.get("technique_id"):
                tecs[a["technique_id"]] = tecs.get(a["technique_id"], 0) + 1
        r, desglose = riesgo(g, len(orden_t))
        ips = sorted({a["ip"] for a in g if a.get("ip")}); usuarios = sorted({a["usuario"] for a in g if a.get("usuario") and a["usuario"].lower() not in USUARIOS_GENERICOS})
        peor = max(g, key=lambda a: a["puntaje"])
        etapas = " → ".join(nombres.get(t, t) for t in orden_t)
        porque = (f"{len(orden_t)} etapas de ataque en orden: {etapas}. " if len(orden_t) > 1 else (f"Una sola etapa: {etapas}. " if orden_t else "Sin técnica asignada. ")) \
            + (f"Origen {', '.join(ips)}. " if ips else "") + (f"Cuentas: {', '.join(usuarios[:4])}{'…' if len(usuarios) > 4 else ''}." if usuarios else "")
        salida.append({
            "id": hashlib.sha1(g[0]["wazuh_finding_id"].encode()).hexdigest()[:10], "riesgo": r, "nivel": nivel(r), "desglose": desglose,
            "titulo": peor["descripcion"], "porque": porque.strip(), "n_hallazgos": len(g), "desde": g[0]["fecha"].isoformat() if hasattr(g[0]["fecha"], "isoformat") else g[0]["fecha"],
            "hasta": g[-1]["fecha"].isoformat() if hasattr(g[-1]["fecha"], "isoformat") else g[-1]["fecha"],
            "ips": ips, "usuarios": usuarios, "agentes": sorted({a["agente"] for a in g if a.get("agente")}), "equipos": sorted({(a.get("contexto") or {}).get("equipo", "") for a in g} - {""}),
            "tacticas": sorted(orden_t, key=lambda t: lugar.get(t, 99)), "tacticas_en_orden": orden_t,
            "tecnicas": [{"id": k, "n": v} for k, v in tecs.items()], "demo": all(str(a.get("fuente", "")).startswith("demo") for a in g),
            "hallazgos": [{"id": a["wazuh_finding_id"], "tactica": (a.get("tacticas") or [None])[0], "fecha": a["fecha"].isoformat() if hasattr(a["fecha"], "isoformat") else a["fecha"], "titulo": a["descripcion"], "puntaje": a["puntaje"], "tecnica": a.get("technique_id"),
                           "accion": a.get("accion", ""), "usuario": a.get("usuario", ""), "ip": a.get("ip", ""), "contexto": a.get("contexto", {})} for a in g],
        })
    return sorted(salida, key=lambda x: -x["riesgo"])
