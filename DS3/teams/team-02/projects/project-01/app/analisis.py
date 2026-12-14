"""Analisis de un incidente PARA EL ANALISTA, hallazgo por hallazgo (no embebiendo todo el incidente como un solo texto, que deja ganar a las palabras dominantes).
Estructura: resumen en una linea -> cadena (hora, tactica, tecnica) -> acciones inmediatas -> que mas buscar -> contexto (grupos y mitigaciones, al final).
Todo sale de los hallazgos y de reglas FIJAS y revisables (esta plantilla no inventa nada y no necesita LLM). Los grupos de ATT&CK solo se presentan como patron consistente, nunca como atribucion.
Tecnicas sugeridas por busqueda semantica para hallazgos SIN tecnica: solo si son observables en registros (se descartan Reconocimiento y Desarrollo de recursos) y siempre marcadas como sugeridas.
Las acciones son una guia general de respuesta: el analista las ajusta a su procedimiento."""
from __future__ import annotations

PREVIAS = {"TA0042", "TA0043"}            # Desarrollo de recursos y Reconocimiento: pasan fuera de tus registros; no se sugieren para un evento observado
GENERICOS = {"", "-", "root", "system", "nt authority\\system", "unknown", "n/a"}

def _hora(f, con_dia: bool = False) -> str:
    f = str(f or ""); return (f"{f[8:10]}/{f[5:7]} " if con_dia else "") + f[11:16]

RESULTADOS = {"success": "correcto", "failure": "falló", "unknown": ""}

def _detalle(h: dict) -> str:
    """El detalle concreto de un paso (quien, que, desde donde, en que equipo y como termino), tomado SOLO de lo que Wazuh trae; lo que no viene no se inventa."""
    c = h.get("contexto") or {}; u, ef = h.get("usuario") or "", c.get("usuario_efectivo") or ""
    quien = f"{u} → {ef}" if u and ef and ef != u else (u or ef)
    que = c.get("comando") or c.get("proceso") or ""
    partes = [quien, que[:90], f"desde {h['ip']}" if h.get("ip") else "", f"en {c['equipo']}" if c.get("equipo") else "", RESULTADOS.get((c.get("resultado") or "").lower(), c.get("resultado") or "")]
    return " · ".join(x for x in partes if x)

def _prioridad(nivel: str, orden: list[str]) -> tuple[str, str]:
    """El puntaje de riesgo NO se toca (ninguna variante probada le gana a la severidad maxima sola: scripts/afinar_riesgo.py). Aqui solo se SUBE la prioridad cuando la cadena llega a
    exfiltracion o impacto DESPUES de acceso, credenciales o privilegios (con 3+ etapas) y se dice por que. Medido en datos sinteticos: precision 25-50 % sobre muy pocos casos (1-2 ataques
    llegan a esa etapa): regla SIN validar, por eso el motivo siempre se muestra al analista."""
    tacs = set(orden); base = {"critico": "alta", "alto": "alta", "medio": "media", "bajo": "baja"}.get(nivel, "media")
    fin = [k for k, t in enumerate(orden) if t in {"TA0010", "TA0040"}]
    if fin and len(orden) >= 3 and any(t in {"TA0001", "TA0006", "TA0004"} for t in orden[:fin[0]]):
        que = "la exfiltración de datos" if "TA0010" in tacs else "un impacto sobre los sistemas"
        return "alta", f"la cadena llega a {que} después de acceso, credenciales o privilegios" + ("" if base == "alta" else f", aunque el puntaje de riesgo solo la ponga en {base}")
    return base, {"alta": "riesgo calculado alto", "media": "riesgo calculado medio", "baja": "riesgo calculado bajo"}[base]

def _patron(tacs: set[str], tecs: set[str], etapas: int) -> str:
    if "TA0010" in tacs:
        return "exfiltración de datos" + (" con una cuenta posiblemente comprometida" if tacs & {"TA0001", "TA0006"} or any(t.startswith("T1078") for t in tecs) else "")
    if "TA0040" in tacs: return "impacto sobre sistemas o datos (cifrado, borrado o interrupción)"
    if {"TA0006", "TA0001"} <= tacs: return "acceso con credenciales robadas o adivinadas"
    if tacs & {"TA0003", "TA0004"}: return "persistencia o escalada de privilegios"
    if "TA0008" in tacs: return "movimiento lateral entre equipos"
    return f"actividad sospechosa en {etapas} {'etapa' if etapas == 1 else 'etapas'}"

def _acciones(tacs: set[str], tecs: set[str], u: str, ip: str, host: str) -> list[dict]:
    u_ = f"«{u}»" if u else "la cuenta"; ip_ = ip or "el origen"; h_ = f"«{host}»" if host else "el equipo"
    tec = lambda *p: any(t.startswith(x) for t in tecs for x in p)  # noqa: E731
    a: list[tuple[int, str]] = []
    if tec("T1078") or tacs & {"TA0001", "TA0006"} and u: a.append((1, f"Suspende {u_} y revoca sus sesiones y tokens activos."))
    if tec("T1098"): a.append((1, "Revierte el cambio de rol o de permisos y averigua quién lo otorgó y desde dónde."))
    elif "TA0004" in tacs: a.append((2, f"Confirma con {u_ if u else 'el responsable'} que el uso de privilegios elevados (sudo, cambios de permisos) estaba autorizado."))
    if "TA0010" in tacs or tec("T1567", "T1041", "T1048"): a.append((1, "Revisa qué se subió, cuánto y a dónde (destino, volumen y hora), bloquea ese destino y conserva los registros."))
    if "TA0040" in tacs: a.append((1, f"Aísla {h_} de la red y comprueba el estado de los respaldos antes de restaurar nada."))
    if ip: a.append((2, f"Bloquea {ip_} en el cortafuegos o el proxy (antes comprueba que no sea una salida NAT compartida)."))
    if "TA0009" in tacs or tec("T1560"): a.append((2, "Identifica los archivos comprimidos o reunidos, de dónde salieron y si contienen datos sensibles."))
    if tec("T1110"): a.append((2, "Restablece la contraseña de las cuentas atacadas y exige un segundo factor."))
    if "TA0002" in tacs: a.append((2, f"Captura la línea de comandos y el árbol de procesos en {h_}; aísla el equipo si el comando no se reconoce."))
    if "TA0003" in tacs and not tec("T1098"): a.append((2, f"Revisa tareas programadas, servicios y claves de arranque nuevos en {h_}."))
    if "TA0008" in tacs: a.append((2, f"Revisa a qué equipos se conectó {u_} desde {h_}."))
    if not a: a.append((3, "Confirma con el dueño de la cuenta o del equipo si la actividad era esperada."))
    out, vistos = [], set()
    for urg, t in sorted(a, key=lambda x: x[0]):
        if t not in vistos: vistos.add(t); out.append({"urgencia": urg, "texto": t})
    return out[:6]

def _buscar_mas(tacs: set[str], tecs: set[str], usuarios: list[str], ips: list[str]) -> list[str]:
    b: list[str] = []
    if ips: b.append(f"Otros inicios de sesión y conexiones desde {ips[0]} en las últimas 24 horas, y qué otras cuentas tocó.")
    if usuarios: b.append(f"Otros equipos y orígenes desde los que «{usuarios[0]}» inició sesión en los últimos 7 días.")
    if any(t.startswith("T1098") for t in tecs): b.append("Otros cambios de rol o de permisos recientes en la misma cuenta, o hechos por la misma cuenta administradora.")
    elif "TA0004" in tacs: b.append("Otros usos de privilegios elevados (sudo, cambios de permisos) por la misma cuenta o en el mismo equipo.")
    if "TA0010" in tacs: b.append("Otras subidas grandes hacia el mismo destino desde otras cuentas o equipos.")
    if len(usuarios) > 1: b.append(f"{len(usuarios)} cuentas aparecen en el incidente: ¿comparten origen? Podría ser un solo actor.")
    return b[:5]

def _etapas(cadena: list[dict], varios: bool) -> list[dict]:
    """La cadena AGRUPADA por etapa del ataque (táctica), en el orden en que cada etapa aparece por primera vez: una línea por etapa en vez de un paso por hallazgo.
    Un incidente de 80 pasos se lee como 8 etapas con sus conteos; el detalle de cada etapa (sus pasos) queda a un clic."""
    grupos: dict = {}
    for p in cadena: grupos.setdefault(p["tactica"], []).append(p)
    out = []
    for tac, pasos in grupos.items():
        tec: dict[str, dict] = {}
        for p in pasos:
            if p["tecnica"]: t = tec.setdefault(p["tecnica"], {"id": p["tecnica"], "nombre": p["tecnica_nombre"], "n": 0}); t["n"] += p["veces"]
        usuarios = set().union(*[p["_u"] for p in pasos]); ini = min(p["ini"] for p in pasos); fin = max(p["fin"] for p in pasos)
        mayor = max(pasos, key=lambda p: p["veces"])
        out.append({"tactica": tac, "tactica_nombre": pasos[0]["tactica_nombre"], "pasos": len(pasos), "eventos": sum(p["veces"] for p in pasos), "usuarios": len(usuarios),
                    "tecnicas": sorted(tec.values(), key=lambda t: -t["n"])[:4], "desde": _hora(ini, True), "hasta": _hora(fin, True), "ejemplo": mayor["titulo"],
                    "lista": [{"hora": p["hora"], "titulo": p["titulo"], "detalle": p.get("detalle", ""), "tecnica": p["tecnica"], "veces": p["veces"]} for p in pasos[:40]], "lista_recortada": len(pasos) > 40, "_ini": ini})
    out.sort(key=lambda e: e["_ini"])
    for e in out: e.pop("_ini")
    return out

def _resumen_cadena(cadena: list[dict], etapas: list[dict], varios: bool) -> str:
    ev = sum(p["veces"] for p in cadena)
    if not cadena: return ""
    ini = min(p["ini"] for p in cadena); fin = max(p["fin"] for p in cadena)
    return f"{len(cadena)} {'paso' if len(cadena) == 1 else 'pasos'} ({ev} {'evento' if ev == 1 else 'eventos'}) en {len(etapas)} {'etapa' if len(etapas) == 1 else 'etapas'}" + (f", del {_hora(ini, True)} al {_hora(fin, True)}" if ini != fin else "") + "."

def analizar(inc: dict, nombres_tec: dict[str, str], nombres_tac: dict[str, str], sugerir=None, grafo_fn=None, atribuir=None, utiles=None) -> dict:
    """sugerir(titulo) -> [{id, nombre, tacticas:[nombre]}]  (opcional);  grafo_fn(ids) -> dict del grafo (opcional);
    atribuir(tecnicas, n_etapas) -> {id, nombre, cobertura, ...} o None: SOLO se nombra a un grupo si hay cadena larga y evidencia clara;
    utiles(mitigaciones) -> (lista, omitidas): quita las genericas que no ayudan a un caso concreto."""
    id_de_tac = {v: k for k, v in nombres_tac.items()}
    cadena, vistos, sugeridas, n_sug, por_clave = [], set(), [], 0, {}
    dias = {str(h["fecha"])[:10] for h in inc["hallazgos"]}; varios = len(dias) > 1
    for h in sorted(inc["hallazgos"], key=lambda x: str(x["fecha"])):
        tec, tac, origen = h.get("tecnica"), h.get("tactica"), "wazuh"
        if not tec and sugerir and n_sug < 4 and h["titulo"] not in vistos:
            n_sug += 1
            try:
                for c in sugerir(h["titulo"]):
                    ts = [id_de_tac.get(t) for t in (c.get("tacticas") or []) if id_de_tac.get(t)]
                    if ts and set(ts) - PREVIAS:                           # observable en registros
                        tec, tac, origen = c["id"], [t for t in ts if t not in PREVIAS][0], "sugerida"; sugeridas.append({"hallazgo": h["titulo"], "tecnica": c["id"]}); break
            except Exception:
                pass
        clave = (tac, tec, h["titulo"])
        if clave in vistos:
            p = por_clave[clave]; p["veces"] += 1; p["fin"] = str(h["fecha"])
            if h.get("usuario"): p["_u"].add(h["usuario"])
            continue
        vistos.add(clave)
        paso = {"hora": _hora(h["fecha"], varios), "tactica": tac, "tactica_nombre": nombres_tac.get(tac, tac or "sin etapa"), "tecnica": tec, "tecnica_nombre": nombres_tec.get(tec, "") if tec else "",
                "titulo": h["titulo"], "detalle": _detalle(h), "origen": origen, "veces": 1, "ini": str(h["fecha"]), "fin": str(h["fecha"]), "_u": {h["usuario"]} if h.get("usuario") else set()}
        por_clave[clave] = paso; cadena.append(paso)
    etapas_g = _etapas(cadena, varios)
    for p in cadena: p["usuarios_n"] = len(p.pop("_u"))
    tacs = {p["tactica"] for p in cadena if p["tactica"]}; tecs = {p["tecnica"] for p in cadena if p["tecnica"]}; etapas = len(tacs)
    usuarios = [u for u in inc.get("usuarios", []) if u.lower() not in GENERICOS]; ips = inc.get("ips", []); agentes = inc.get("agentes", [])
    prio, razon = _prioridad(inc.get("nivel", ""), list(dict.fromkeys(p["tactica"] for p in cadena if p["tactica"])))
    contexto = {"grupos": [], "mitigaciones": [], "aviso_grupos": "", "aviso_mitigaciones": ""}
    g = None
    if grafo_fn and tecs:
        try: g = grafo_fn(sorted(tecs)[:5])
        except Exception: g = None
    if g:
        ms = [{"id": m["id"], "nombre": m["nombre"]} for m in g.get("mitigaciones", [])]
        if utiles: ms, omitidas = utiles(ms); contexto["mitigaciones_genericas_omitidas"] = omitidas
        contexto["mitigaciones"] = ms[:3]
        if contexto["mitigaciones"]: contexto["aviso_mitigaciones"] = "Medidas para PREVENIR después; no sustituyen las acciones inmediatas."
    grupo = atribuir(tecs, len(tacs)) if atribuir and tecs else None
    if grupo:
        contexto["grupos"] = [{"id": grupo["id"], "nombre": grupo["nombre"]}]
        contexto["aviso_grupos"] = f"Las técnicas de esta cadena coinciden en un {round(grupo['cobertura'] * 100)} % con las de {grupo['nombre']} y con ningún otro grupo de forma parecida. Es consistencia con un patrón conocido, no una atribución."
    return {"resumen": f"Posible {_patron(tacs, tecs, len(tacs))}. Prioridad {prio}.", "prioridad": prio, "razon_prioridad": razon, "cadena": cadena, "etapas": etapas_g, "resumen_cadena": _resumen_cadena(cadena, etapas_g, varios),
            "acciones": _acciones(tacs, tecs, usuarios[0] if usuarios else "", ips[0] if ips else "", agentes[0] if agentes else ""), "buscar": _buscar_mas(tacs, tecs, usuarios, ips), "contexto": contexto, "sugeridas": sugeridas,
            "aviso": "Análisis automático a partir de los hallazgos; no confirma un ataque. Las acciones son una guía general que debes ajustar a tu procedimiento."}
