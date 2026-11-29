"""API de AEGIS. Arranque (desde ~/aegis):  .venv/bin/python -I -c "import sys; sys.path.insert(0,'.'); import uvicorn; uvicorn.run('app.api:app', host='127.0.0.1', port=8000)" """
import json
import os
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
import re
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from . import tecnicas_info, analisis as analisis_mod, asistida, intencion, relevancia, almacen, buscador, cache, config as C, grafo, grafo_local, incidentes, indice, llm, memoria, similares, tacticas, wazuh

app = FastAPI(title="AEGIS", version="0.1")


@app.on_event("startup")
def _arranque() -> None:
    import threading
    from . import embedder
    threading.Thread(target=embedder.mantener_caliente, daemon=True).start()


@app.post("/calentar")
def calentar():
    """El front lo llama cuando el analista enfoca el cuadro de consulta: despierta el buscador (GPU de Modal) ANTES de que pulse Enter. No hace nada si ya esta caliente."""
    from . import embedder
    return {"calentando": embedder.calentar()}

@app.middleware("http")
async def cabeceras_seguras(request: Request, call_next):
    resp: Response = await call_next(request)
    resp.headers["Content-Security-Policy"] = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    resp.headers["X-Content-Type-Options"] = "nosniff"; resp.headers["Referrer-Policy"] = "no-referrer"; resp.headers["X-Frame-Options"] = "DENY"
    resp.headers.setdefault("Cache-Control", "no-cache")  # el navegador revalida (ETag) y nunca sirve un front viejo
    return resp

class Peticion(BaseModel):
    consulta: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=10, ge=1, le=20)
    sesion_id: str | None = None
    con_grafo: bool = True
    forzar: bool = False          # "buscar de todos modos": salta el puntaje minimo de las consultas dudosas
    tecnica_contexto: str | None = Field(default=None, pattern=r"^T\d{4}(\.\d{3})?$")   # la tecnica de la que se hablaba: «descríbemela», «y sus mitigaciones»

@app.get("/salud")
def salud():
    est = {"modelo": C.MODELO, "coleccion": C.COLECCION}
    for nom, f in (("qdrant", lambda: buscador._qdrant().get_collection(C.COLECCION).points_count), ("redis", lambda: cache._cliente().ping()), ("mongo", lambda: almacen.db().command("ping")["ok"]), ("neo4j", lambda: grafo._driver().verify_connectivity() or True)):
        try: est[nom] = f()
        except Exception as e: est[nom] = f"NO DISPONIBLE ({type(e).__name__})"
    from . import preparacion
    est["faltan"] = preparacion.faltantes()          # que le falta a esta instalacion y como conseguirlo (lista vacia = todo configurado)
    return est

@app.get("/autocompletar")
def autocompletar(q: str, limite: int = 8):
    if len(q.strip()) < 2 or len(q) > 100: raise HTTPException(422, "q debe tener entre 2 y 100 caracteres")
    return {"q": q, "sugerencias": indice.autocompletar(q, min(max(limite, 1), 20))}

def _consultar(p: "Peticion", con_grafo: bool = True) -> dict:
    usuario = p.sesion_id or "anonimo"
    if not cache.limite(usuario): almacen.auditar("buscar", True, "limite de peticiones"); raise HTTPException(429, "demasiadas peticiones")
    try: r = buscador.buscar(p.consulta, p.k)
    except ValueError as e: raise HTTPException(422, str(e))
    if con_grafo:
        ids5 = [c["id"] for c in r["candidatas"][:5]]
        r["grafo"] = grafo.expandir(ids5) or grafo_local.expandir(ids5)
    return r

def _contexto_util(consulta: str, g: dict | None, tecnica_pedida: bool = False) -> tuple[dict | None, dict]:
    """Del contexto del grafo, SOLO lo que sirve para lo que se pregunto (relevancia.py): grupos solo si se pidieron; mitigaciones solo si se pidieron o (en una pregunta por una tecnica) las especificas.
    Devuelve (contexto filtrado, lo omitido y por que). El grafo completo sigue disponible a demanda en la ficha."""
    if not g: return None, {}
    pide = relevancia.pregunta(consulta); omit: dict = {}
    grupos = [a for a in g.get("actores", []) if a.get("tipo") == "grupo"][:4] if "grupos" in pide else []
    if g.get("actores") and not grupos: omit["grupos"] = "no se mencionan: describiste algo que viste (no hay una cadena de ataque) y no preguntaste por grupos"
    ms, n_gen = relevancia.mitigaciones_utiles(g.get("mitigaciones", []), "mitigaciones" in pide)
    if not ("mitigaciones" in pide or tecnica_pedida): omit["mitigaciones"] = "no se mencionan: no preguntaste cómo mitigar"; ms = []
    elif n_gen: omit["mitigaciones_genericas"] = n_gen
    return {**g, "actores": grupos, "mitigaciones": ms[:3]}, omit

def _responder_tecnica(p: "Peticion", tid: str) -> dict:
    """Pregunta por UNA tecnica (por ID o por «la» tecnica de la que se hablaba): lo que se pide, nada mas. «¿Qué es?» = su descripcion oficial (resumida en espanol si hay LLM; si no, el texto de MITRE);
    mitigaciones o grupos solo si se piden (relevancia.py)."""
    f = tecnicas_info.ficha(tid)
    if not f: return _respuesta_regla(p, "tecnica_desconocida", f"No conozco la técnica {tid} en ATT&CK 20.1. Revisa el ID o descríbeme lo que viste.")
    pide = relevancia.pregunta(p.consulta); quiere_desc = "descripcion" in pide or not (pide & {"grupos", "mitigaciones"}); partes: list[str] = []; g = None; omit: dict = {}
    if quiere_desc:
        tac = ", ".join(tacticas.ES.get(x, x) for x in f["tacticas"]); cab = f"{tid} {f['nombre']}" + (f" ({tac})" if tac else "") + "."
        ext = tecnicas_info.extracto(tid); res = llm.describir_tecnica(tid, f["nombre"], ext)
        partes.append(f"{cab} {res}" if res else f"{cab} {ext} (Texto de MITRE, en inglés.)")
        if f["subtecnicas"]: partes.append("Subtécnicas: " + ", ".join(f"{s} {tecnicas_info.ficha(s)['nombre']}" for s in sorted(f["subtecnicas"])[:6]) + ".")
        if f["plataformas"]: partes.append("Aplica a: " + ", ".join(f["plataformas"][:6]) + ".")
    if pide & {"grupos", "mitigaciones"}:
        try: d = contexto(tid)
        except HTTPException: d = {"grafo": None}
        g = d["grafo"]; gu, omit = _contexto_util(p.consulta, g, tecnica_pedida=True)
        if not quiere_desc: partes.append(f"{tid} {f['nombre']}.")
        if "mitigaciones" in pide:
            if gu and gu["mitigaciones"]: partes.append("Mitigaciones: " + ", ".join(f"{m['nombre']} ({m['id']})" for m in gu["mitigaciones"][:5]) + ".")
            else: partes.append("No hay una mitigación específica para esta técnica (solo genéricas).")
        if "grupos" in pide and gu and gu["actores"]: partes.append("La han usado, entre otros: " + ", ".join(a["nombre"] for a in gu["actores"]) + ". Es contexto, no una atribución.")
        if not g: partes.append("No tengo el grafo disponible ahora.")
    sug = [s for s, k in (("¿Qué la mitiga?", "mitigaciones"), ("¿Qué grupos la usan?", "grupos")) if k not in pide]
    return _respuesta_regla(p, "tecnica", " ".join(partes), tecnica=tid, grafo=g, omitido=omit, sugerencias=sug)

def _respuesta_regla(p: "Peticion", tipo: str, texto: str, **extra) -> dict:
    """Respuesta SIN buscar ni LLM (saludo, fuera de tema, contexto de una tecnica...): sin candidatas, instantanea y sin costo."""
    almacen.auditar("chat_intencion", False, tipo)
    return {"consulta": p.consulta[:200], "modelo": C.MODELO, "candidatas": [], "familias": [], "cache": False, "respuesta": texto, "modo": "regla", "aviso": None, "intencion": tipo, "sesion_id": p.sesion_id, **extra}

@app.post("/chat")
def chat(p: Peticion):
    """Consulta del operador. Primero la INTENCION (regla, microsegundos, sin LLM): saludo, fuera de tema o texto sin contenido se responden sin buscar; un ID de tecnica da su contexto;
    una descripcion se busca (candidatas + grafo) y se redacta con LLM o, si no hay, con un resumen automatico. Si la mejor tecnica no alcanza el puntaje minimo, se dice."""
    if not cache.limite(p.sesion_id or "anonimo"): almacen.auditar("chat", True, "limite de peticiones"); raise HTTPException(429, "demasiadas peticiones")
    tipo, sub = intencion.clasificar(p.consulta, p.tecnica_contexto)
    if tipo in ("charla", "poco_texto", "fuera_de_tema"): return _respuesta_regla(p, tipo if tipo == "poco_texto" else f"{tipo}:{sub}", intencion.respuesta(tipo, sub))
    if tipo == "tecnica": return _responder_tecnica(p, sub)
    r = _consultar(p); g = r.get("grafo"); top = r["candidatas"][0]["puntaje"] if r["candidatas"] else 0.0
    if sub == "dudosa" and top < intencion.UMBRAL_DUDOSA and not p.forzar:
        almacen.auditar("chat_intencion", False, f"dudosa_baja top={top:.2f}")
        return {**{k: v for k, v in r.items() if k not in ("candidatas", "familias", "grafo")}, "candidatas": [], "familias": [], "respuesta": intencion.RECHAZO_DUDOSA, "modo": "regla", "aviso": None, "intencion": "dudosa_baja", "puede_forzar": True, "sesion_id": p.sesion_id}
    baja = top < (intencion.UMBRAL_DUDOSA if sub == "dudosa" else intencion.UMBRAL_ALTA)
    gu, omit = _contexto_util(p.consulta, g); r["omitido"] = omit
    texto, motivo = llm.generar(p.consulta, r, gu)
    r["respuesta"] = texto or llm.resumen_automatico(r, gu)
    r["modo"] = "llm" if texto else "sin-llm"; r["aviso"] = None if texto else motivo
    r["confianza"] = "baja" if baja else "normal"
    if baja: r["aviso_confianza"] = intencion.AVISO_CONFIANZA_BAJA
    ids = [c["id"] for c in r["candidatas"][:5]]
    r["sesion_id"] = almacen.registrar_turno(p.sesion_id, p.consulta, r["respuesta"], ids)
    almacen.auditar("chat", False, f"modo={r['modo']} cache={r['cache']} confianza={r['confianza']}")
    return r

class Asistida(BaseModel):
    tipo: str = Field(max_length=30)
    respuestas: dict[str, str | list[str]] = Field(default_factory=dict)

@app.get("/consulta-asistida/formulario")
def formulario_asistido():
    """El cuestionario (tipos de comportamiento, preguntas, opciones, ayudas) para que el front lo dibuje. Es SOLO para comportamientos sin alerta."""
    return asistida.FORMULARIO

@app.post("/consulta-asistida")
def consulta_asistida(p: Asistida):
    """Tecnicas de ATT&CK para un comportamiento SIN ALERTA descrito con el cuestionario: varias consultas por faceta fundidas (RRF) + pistas de tactica y sistema. Determinista, sin LLM."""
    if not cache.limite("asistida"): almacen.auditar("consulta_asistida", True, "limite de peticiones"); raise HTTPException(429, "demasiadas peticiones")
    try: limpio = asistida.validar(p.tipo, p.respuestas)
    except asistida.RespuestaInvalida as e: raise HTTPException(422, str(e))
    comp = asistida.componer(p.tipo, limpio); nombres = {t["id"]: t["nombre"] for t in tacticas.orden()}
    try: listas = [(buscador.buscar(q, 15)["candidatas"], w) for q, w in comp["consultas"]]
    except ValueError as e: raise HTTPException(422, str(e))
    cands = asistida.fundir(listas, comp["tacticas"], nombres, comp["sistema"], k=10); mx = max([c["puntaje"] for c in cands] + [1e-6])
    for c in cands: c["confianza"] = llm.confianza(c["puntaje"], mx)
    rel = []
    if any(limpio.get(k) for k in ("cuenta", "ip", "equipo")):
        inc, _ = _abiertos(); cu, ip, eq = (limpio.get(k, "").lower() for k in ("cuenta", "ip", "equipo"))
        def _motivo(i):                                             # por que aparece: la primera coincidencia (cuenta, IP o equipo), con el valor que escribio el analista
            if cu and cu in [u.lower() for u in i["usuarios"]]: return f"Ya hay un incidente con esa cuenta ({limpio['cuenta']})"
            if ip and ip in i["ips"]: return f"Ya hay un incidente con esa IP ({limpio['ip']})"
            if eq and (eq in [a.lower() for a in i["agentes"]] or eq in [e.lower() for e in i.get("equipos", [])]): return f"Ya hay un incidente con ese equipo ({limpio['equipo']})"
            return ""
        rel = [{"id": i["id"], "titulo": i["titulo"], "riesgo": i["riesgo"], "nivel": i["nivel"], "motivo": _motivo(i)} for i in inc if _motivo(i)][:3]
    almacen.auditar("consulta_asistida", False, f"tipo={p.tipo} preguntas={len(limpio)}")
    return {"tipo": p.tipo, "candidatas": cands, "por_tus_respuestas": comp["aporto"], "consultas_usadas": [q for q, _ in comp["consultas"]], "preguntas_siguientes": asistida.siguientes(p.tipo, limpio, cands),
            "incidentes_relacionados": rel, "aviso_alcance": asistida.ALCANCE, "aviso_privacidad": asistida.PRIVACIDAD, "modelo": C.MODELO}

@app.get("/contexto/{tid}")
def contexto(tid: str):
    if not re.fullmatch(r"T\d{4}(\.\d{3})?", tid) or tid not in wazuh.tecnicas_validas(): raise HTTPException(404, "tecnica desconocida")
    g = grafo.expandir([tid]) or grafo_local.expandir([tid])
    nombre = next((s["nombre"] for s in indice.autocompletar(tid, 3) if s["id"] == tid), tid)
    return {"id": tid, "nombre": nombre, "grafo": g}

@app.post("/buscar")
def buscar(p: Peticion):
    usuario = p.sesion_id or "anonimo"
    if not cache.limite(usuario): almacen.auditar("buscar", True, "limite de peticiones"); raise HTTPException(429, "demasiadas peticiones")
    try: r = buscador.buscar(p.consulta, p.k)
    except ValueError as e: raise HTTPException(422, str(e))
    if p.con_grafo:
        ids5 = [c["id"] for c in r["candidatas"][:5]]
        r["grafo"] = grafo.expandir(ids5) or grafo_local.expandir(ids5)        # Neo4j si esta; si no, el grafo local con las estructuras propias
    ids = [c["id"] for c in r["candidatas"][:5]]
    r["sesion_id"] = almacen.registrar_turno(p.sesion_id, p.consulta, "candidatas: " + ", ".join(ids), ids)
    almacen.auditar("buscar", False, f"k={p.k} cache={r['cache']}")
    return r


# ---------------------------------------------------------------- Wazuh
_ingestor = None
def _ing():
    global _ingestor
    if _ingestor is None:
        sem = (lambda texto: [c["id"] for c in buscador.buscar(texto, 5)["candidatas"]]) if os.environ.get("AEGIS_WAZUH_SEMANTICO", "0") == "1" else None
        _ingestor = wazuh.Ingestor(almacen.guardar_alerta, buscar_semantico=sem, nivel_min=int(os.environ.get("AEGIS_WAZUH_NIVEL_MIN", "3")))
    return _ingestor

@app.post("/wazuh/webhook")
async def wazuh_webhook(request: Request):
    """Recibe UNA alerta de la integracion personalizada de Wazuh. Exige firma HMAC-SHA256 (cabecera X-AEGIS-Firma); sin secreto el webhook esta deshabilitado."""
    try: secreto = C.secreto("wazuh_webhook_secret.txt", "AEGIS_WAZUH_WEBHOOK_SECRETO")
    except Exception:
        raise HTTPException(503, "webhook deshabilitado: falta el secreto compartido")
    cuerpo = await request.body()
    if len(cuerpo) > 256 * 1024: raise HTTPException(413, "alerta demasiado grande")
    if not wazuh.verificar_firma(secreto, cuerpo, request.headers.get("x-aegis-firma")):
        almacen.auditar("wazuh_webhook", True, "firma invalida"); raise HTTPException(401, "firma invalida")
    try: alerta = json.loads(cuerpo)
    except ValueError: raise HTTPException(422, "el cuerpo no es JSON")
    if not isinstance(alerta, dict): raise HTTPException(422, "se esperaba un objeto JSON")
    ing = _ing(); aceptada = ing.recibir(alerta, "webhook"); guardadas = ing.procesar(50)
    return {"aceptada": aceptada, "guardadas": len(guardadas), "tecnica": guardadas[0].get("tecnica_id") if guardadas else None}

def _abiertos() -> tuple[list[dict], dict[str, dict]]:
    """Incidentes sin cerrar y los casos cerrados por id. Un incidente cerrado sale de la bandeja."""
    cerrados = {c["incidente_id"]: c for c in almacen.casos_cerrados()}
    return [i for i in incidentes.construir(almacen.alertas_crudas(2000)) if i["id"] not in cerrados], cerrados

@app.get("/incidentes")
def listar_incidentes(limite: int = 50):
    inc, cerrados = _abiertos()
    return {"incidentes": inc[:max(1, min(limite, 200))], "total": len(inc), "cerrados": len(cerrados), "tacticas": tacticas.orden()}

class Cierre(BaseModel):
    resultado: str = Field(pattern="^(falso_positivo|confirmado|mitigado)$")
    nota: str = Field(default="", max_length=500)

def _buscar(iid: str) -> dict:
    if not re.fullmatch(r"[0-9a-f]{10}", iid): raise HTTPException(422, "id de incidente invalido")
    inc = next((i for i in incidentes.construir(almacen.alertas_crudas(2000)) if i["id"] == iid), None)
    if inc is None: raise HTTPException(404, "incidente no encontrado")
    return inc

@app.post("/incidentes/{iid}/cerrar")
def cerrar(iid: str, c: Cierre):
    """Cierra el incidente con su desenlace. Es la memoria que luego usan los casos parecidos."""
    inc = _buscar(iid); r = similares.rasgos(inc); almacen.cerrar_incidente(inc, c.resultado, c.nota, r); almacen.auditar("incidente_cerrado", False, f"{iid} {c.resultado}")
    try: memoria.registrar(inc, c.resultado, r); indexado = True
    except Exception: indexado = False                      # el registro en Mongo ya quedo; la busqueda cae a fuerza bruta sobre Mongo hasta que Qdrant vuelva
    return {"id": iid, "resultado": c.resultado, "indexado": indexado}

@app.post("/incidentes/{iid}/reabrir")
def reabrir(iid: str):
    if not re.fullmatch(r"[0-9a-f]{10}", iid): raise HTTPException(422, "id de incidente invalido")
    caso = almacen.reabrir_incidente(iid)
    if not caso: raise HTTPException(404, "ese incidente no estaba cerrado")
    almacen.auditar("incidente_reabierto", False, iid)
    try: memoria.quitar(iid, caso["resultado"], caso["rasgos"])
    except Exception: pass
    return {"id": iid}

def _sugerir(titulo: str) -> list[dict]:
    """Tecnica sugerida para UN hallazgo sin tecnica (busqueda semantica por hallazgo, no por incidente entero)."""
    return buscador.buscar(titulo, 3)["candidatas"]

@app.get("/incidentes/{iid}/analisis")
def analisis(iid: str, sugerir: bool = True):
    """Analisis para el analista: resumen, cadena por hallazgo, acciones inmediatas, que mas buscar y contexto. Plantilla fija, sin LLM."""
    if not cache.limite("analisis"): raise HTTPException(429, "demasiadas peticiones")
    inc = _buscar(iid); nt = {t["id"]: t["nombre"] for t in tacticas.orden()}
    r = analisis_mod.analizar(inc, grafo_local.nombres_tecnicas(), nt, _sugerir if sugerir else None, lambda ids: grafo.expandir(ids) or grafo_local.expandir(ids), atribuir=relevancia.atribucion, utiles=lambda ms: relevancia.mitigaciones_utiles(ms, False))
    almacen.auditar("analisis_incidente", False, f"{iid} prioridad={r['prioridad']}"); return r

@app.get("/avisos/parecidos")
def avisos_parecidos(limite: int = 40):
    """Para los incidentes abiertos mas riesgosos: cuales se parecen a un caso ya cerrado (el front lo muestra como aviso). Resultado guardado por incidente."""
    inc, _ = _abiertos(); out = []
    for i in inc[:max(1, min(limite, 100))]:
        try: c = memoria.aviso(i)
        except Exception: return {"avisos": [], "via": "no disponible"}          # Qdrant caido: sin avisos, sin romper la bandeja
        if c: out.append({"incidente_id": i["id"], "incidente": i["titulo"], "riesgo": i["riesgo"], "caso": c})
    return {"avisos": out, "via": "qdrant"}

@app.get("/casos/{iid}")
def caso(iid: str):
    """Un caso ya cerrado, completo (su linea de tiempo y como acabo), para que el operador lo abra desde un aviso."""
    if not re.fullmatch(r"[0-9a-f]{10}", iid): raise HTTPException(422, "id de caso invalido")
    c = almacen.caso_cerrado(iid)
    if not c: raise HTTPException(404, "caso no encontrado")
    return c

@app.get("/incidentes/{iid}/parecidos")
def parecidos(iid: str, k: int = 3):
    """Casos cerrados parecidos a este incidente y como acabaron. Solo sugerencia: no es una prediccion ni una orden."""
    inc = _buscar(iid); k = max(1, min(k, 5))
    try: r, via = memoria.buscar(inc, k=k), "qdrant"
    except Exception: r, via = similares.parecidos(inc, [c for c in almacen.casos_cerrados() if c["incidente_id"] != iid], k=k), "mongo (respaldo)"
    return {**r, "via": via, "aviso": "Sugerencia basada en casos cerrados; no es una predicción."}

@app.get("/alertas")
def alertas(estado: str | None = None, limite: int = 50):
    if estado is not None and estado not in ("nueva", "en_analisis", "analizada", "descartada"): raise HTTPException(422, "estado invalido")
    return {"alertas": almacen.listar_alertas(estado, limite)}


_web = C.RAIZ / "web"
if _web.exists():                                                         # el front se sirve desde la misma API (mismo origen: sin CORS y con CSP estricta)
    app.mount("/", StaticFiles(directory=str(_web), html=True), name="web")
