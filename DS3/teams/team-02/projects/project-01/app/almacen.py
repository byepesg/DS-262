"""MongoDB (usuario de minimo privilegio 'aegis_app'): conversaciones con mensajes embebidos y auditoria (audit_logs es de SOLO insercion, TTL 90 dias). Esquema en mongo/schema.js."""
from datetime import datetime, timezone
from bson import ObjectId
from pymongo import MongoClient
from . import config as C

_db = None
def db():
    global _db
    if _db is None: _db = MongoClient(C.MONGO_URL, username="aegis_app", password=C.secreto("mongo_app_password.txt", "MONGO_APP_PASSWORD"), authSource="aegis", serverSelectionTimeoutMS=2500)["aegis"]
    return _db
ahora = lambda: datetime.now(timezone.utc)  # noqa: E731

def registrar_turno(sesion_id: str | None, consulta: str, resumen: str, fuentes: list[str]) -> str:
    """Anade (consulta del usuario, respuesta del asistente con las tecnicas citadas) a la conversacion; la crea si no existe. Devuelve el id de la conversacion."""
    msgs = [{"rol": "usuario", "contenido": consulta, "fecha": ahora()}, {"rol": "asistente", "contenido": resumen, "fuentes": fuentes, "fecha": ahora()}]
    if sesion_id:
        r = db().conversations.update_one({"_id": ObjectId(sesion_id)}, {"$push": {"mensajes": {"$each": msgs}}, "$set": {"fecha": ahora()}})
        if r.matched_count: return sesion_id
    return str(db().conversations.insert_one({"usuario_id": ObjectId(), "mensajes": msgs, "fecha": ahora()}).inserted_id)   # sesion anonima hasta tener login

def auditar(accion: str, bloqueado: bool = False, detalle: str = "") -> None:
    try: db().audit_logs.insert_one({"accion": accion, "bloqueado": bloqueado, "detalle": detalle[:300], "fecha": ahora()})
    except Exception: pass


def doc_alerta(h: dict) -> dict:
    """Documento de la coleccion `alerts` a partir de un hallazgo normalizado (separado de guardar para poder evaluar sin Mongo)."""
    doc = {"wazuh_finding_id": h["wazuh_finding_id"], "estado": "nueva", "fecha": h["fecha"], "puntaje": float(h["puntaje"]), "cve_ids": h.get("cve_ids", []),
           "nivel": h["nivel"], "regla_id": h.get("regla_id"), "descripcion": h["descripcion"][:500], "agente": h.get("agente", ""), "fuente": h.get("fuente"),
           "tecnica_origen": h.get("tecnica_origen"), "tacticas": h.get("tacticas", []), "ip": h.get("ip", ""), "usuario": h.get("usuario", ""), "accion": h.get("accion", ""), "integracion": h.get("integracion", ""),
           "tecnicas_candidatas": h.get("tecnicas_candidatas", []), "tecnicas_descartadas": h.get("tecnicas_descartadas", []), "contexto": h.get("contexto", {})}
    if h.get("tecnica_id"): doc["technique_id"] = h["tecnica_id"]
    return doc

def guardar_alerta(h: dict) -> bool:
    """Guarda un hallazgo de Wazuh en `alerts`. False si ya existia (wazuh_finding_id es unico: no se procesa dos veces)."""
    from pymongo.errors import DuplicateKeyError
    try:
        db().alerts.insert_one(doc_alerta(h))
        return True
    except DuplicateKeyError:
        if h.get("contexto"):                                   # ya existia: se le rellena el contexto si no lo tenia (hallazgos guardados antes de conservarlo)
            db().alerts.update_one({"wazuh_finding_id": h["wazuh_finding_id"], "contexto": {"$exists": False}}, {"$set": {"contexto": h["contexto"]}})
        return False

def listar_alertas(estado: str | None = None, limite: int = 50) -> list[dict]:
    filtro = {"estado": estado} if estado else {}
    out = []
    for d in db().alerts.find(filtro, {"_id": 0}).sort([("puntaje", -1), ("fecha", -1)]).limit(max(1, min(limite, 200))):
        d["fecha"] = d["fecha"].isoformat(); out.append(d)
    return out


def alertas_crudas(limite: int = 2000) -> list[dict]:
    """Las alertas mas recientes, tal cual estan guardadas (para agrupar en incidentes)."""
    return list(db().alerts.find({}, {"_id": 0}).sort("fecha", -1).limit(max(1, min(limite, 5000))))


# ---------- incidentes cerrados (memoria para "casos parecidos") ----------
def cerrar_incidente(inc: dict, resultado: str, nota: str, rasgos: list[str]) -> None:
    """Guarda una FOTO del incidente al cerrarlo (los incidentes se recalculan; el caso cerrado no debe cambiar). Un solo cierre por incidente (upsert)."""
    db().incident_cases.update_one({"incidente_id": inc["id"]}, {"$set": {
        "incidente_id": inc["id"], "resultado": resultado, "nota": nota[:500], "cerrado": ahora(), "titulo": inc["titulo"][:200], "riesgo": float(inc["riesgo"]), "nivel": inc["nivel"],
        "rasgos": rasgos, "hallazgos_ids": [h["id"] for h in inc["hallazgos"]][:500], "demo": bool(inc.get("demo")),
        # foto compacta para poder ABRIR el caso despues aunque las alertas ya no esten (se recorta a 80 filas)
        "ips": inc.get("ips", []), "usuarios": inc.get("usuarios", []), "tacticas_en_orden": inc.get("tacticas_en_orden", []), "porque": inc.get("porque", "")[:400],
        "hallazgos": [{k: h.get(k) for k in ("fecha", "titulo", "tecnica", "tactica", "accion", "usuario", "ip", "puntaje")} for h in inc["hallazgos"][:80]]}}, upsert=True)

def reabrir_incidente(incidente_id: str) -> dict | None:
    """Borra el cierre y devuelve el caso (para deshacer su aporte en la memoria de Qdrant), o None si no estaba cerrado."""
    return db().incident_cases.find_one_and_delete({"incidente_id": incidente_id}, {"_id": 0})

def casos_cerrados(limite: int = 5000) -> list[dict]:
    out = []
    for d in db().incident_cases.find({}, {"_id": 0}).sort("cerrado", -1).limit(limite):
        d["cerrado"] = d["cerrado"].isoformat(); out.append(d)
    return out


def caso_cerrado(incidente_id: str) -> dict | None:
    d = db().incident_cases.find_one({"incidente_id": incidente_id}, {"_id": 0, "rasgos": 0})
    if d: d["cerrado"] = d["cerrado"].isoformat()
    return d
