"""Integracion con Wazuh: lee alertas de CUALQUIER Wazuh (Docker o servidor) por tres vias y las convierte en hallazgos de AEGIS.

Vias (se eligen con AEGIS_WAZUH_FUENTE):
  indexer  -> API REST del Wazuh indexer (OpenSearch): consulta incremental por fecha. URL + usuario/contrasena o token JWT; verificacion TLS con CA propia.
  archivo  -> lee alerts.json (un JSON por linea) con desplazamiento guardado y tolerancia a rotacion; sirve para un volumen de Docker o un servidor local.
  webhook  -> Wazuh EMPUJA cada alerta con una integracion personalizada (integraciones/wazuh/custom-aegis); se valida con firma HMAC-SHA256.
La tecnica MITRE: si la alerta ya trae rule.mitre.id (valido en ATT&CK 20.1) se usa ESA y no se busca; solo si falta, se busca por semantica con el buscador de AEGIS.
Campos por defecto = Wazuh 5.0, VERIFICADOS con findings reales del laboratorio (indice wazuh-findings-v5-*); los de 4.x/ECS quedan como alternativa. Se pueden cambiar sin tocar codigo (CAMPOS).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from aegis.ds import PriorityQueue, Queue

from . import config as C
from .redaccion import Redactor

# rutas de campo candidatas, en orden de preferencia (4.x primero; el resto es ECS/WCS sin verificar)
CAMPOS: dict[str, list[str]] = {
    # Wazuh 5.0 (VERIFICADO con findings reales del laboratorio: indice wazuh-findings-v5-*; wazuh.rule.level es una ETIQUETA) y despues, como alternativa, 4.x / ECS.
    "id": ["id", "event.doc_id", "wazuh.event.id", "event.id", "_id"],
    "tiempo": ["event.start", "timestamp", "@timestamp"],            # event.start = cuando paso; @timestamp = cuando se proceso
    "nivel": ["wazuh.rule.level", "rule.level", "event.severity"],
    "regla_id": ["wazuh.rule.id", "rule.id"],
    "descripcion": ["wazuh.rule.title", "rule.description", "rule.name", "message"],
    "mitre": ["wazuh.rule.mitre.technique.id", "rule.mitre.id", "threat.technique.id"],
    "tacticas": ["wazuh.rule.mitre.tactic.id", "rule.mitre.tactic", "threat.tactic.id"],
    "cve": ["data.vulnerability.cve", "vulnerability.id"],
    "cvss": ["data.vulnerability.cvss.cvss3.base_score", "data.vulnerability.cvss.cvss2.base_score", "vulnerability.score.base"],
    "agente": ["wazuh.agent.name", "agent.name", "host.name"],
    "ip": ["source.ip", "data.srcip"],
    "usuario": ["user.name", "data.srcuser", "data.dstuser"],
    "accion": ["event.action"],
    "integracion": ["wazuh.integration.name"],
    "log": ["full_log", "event.original"],
    # Contexto del evento: en Wazuh 5.0.0-rc2 el hallazgo YA TRAE una copia completa de los campos del evento (verificado: 27 de 27 pares, el evento no aporta ni un campo mas),
    # asi que se conserva aqui, al ingerir, y no hace falta buscar el evento (que Wazuh borra en horas o dias). Solo verificado con la integracion system-auth (Linux).
    "proceso": ["process.name"], "comando": ["process.command_line"], "directorio": ["process.working_directory"], "usuario_efectivo": ["user.effective.name"],
    "resultado": ["event.outcome"], "agente_id": ["wazuh.agent.id"], "equipo": ["wazuh.agent.host.hostname", "host.hostname"], "so": ["wazuh.agent.host.os.name"],
}
# etiquetas de severidad de Wazuh 5.0 -> escala 0-15 de las reglas 4.x (para un solo puntaje de urgencia)
NIVELES_5X = {"informational": 2, "low": 4, "medium": 7, "high": 11, "critical": 14}
RE_TECNICA = re.compile(r"^T\d{4}(\.\d{3})?$")
RE_CVE = re.compile(r"^CVE-\d{4}-\d{4,}$", re.I)


class FuenteError(RuntimeError):
    """Error de lectura de una fuente de Wazuh. Los mensajes NUNCA incluyen credenciales."""


# ------------------------------------------------------------------ normalizacion
def _get(d: Any, ruta: str) -> Any:
    if isinstance(d, dict) and ruta in d:                              # clave plana con puntos (p. ej. "@timestamp" o un indice aplanado)
        return d[ruta]
    for k in ruta.split("."):
        d = d.get(k) if isinstance(d, dict) else None
        if d is None:
            return None
    return d


def _primero(d: dict, rutas: list[str]) -> Any:
    for r in rutas:
        v = _get(d, r)
        if v not in (None, "", []):
            return v
    return None


def _lista(v: Any) -> list[str]:
    if v is None:
        return []
    return [str(x).strip() for x in (v if isinstance(v, list) else [v]) if str(x).strip()]


def _fecha(v: Any) -> datetime:
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000 if v > 1e11 else v, tz=timezone.utc)
    s = str(v or "").strip()
    for intento in (s, re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", s), s.replace("Z", "+00:00")):      # Wazuh 4.x usa +0000 sin dos puntos
        try:
            d = datetime.fromisoformat(intento)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return datetime.now(timezone.utc)


_TECNICAS_VALIDAS: set[str] | None = None


def tecnicas_validas() -> set[str]:
    global _TECNICAS_VALIDAS
    if _TECNICAS_VALIDAS is None:
        _TECNICAS_VALIDAS = set(json.loads((C.RAIZ / "colab/bundle_q/ents.json").read_text()))
    return _TECNICAS_VALIDAS


def normalizar(alerta: dict, fuente: str = "desconocida", campos: dict[str, list[str]] | None = None, validas: set[str] | None = None) -> dict | None:
    """Alerta cruda de Wazuh -> hallazgo normalizado. None si no es una alerta utilizable (sin regla ni descripcion)."""
    cp = {**CAMPOS, **(campos or {})}
    validas = tecnicas_validas() if validas is None else validas
    descripcion = str(_primero(alerta, cp["descripcion"]) or "").strip()
    regla_id = _primero(alerta, cp["regla_id"])
    if not descripcion and regla_id is None:
        return None
    bruto = _primero(alerta, cp["nivel"])
    if isinstance(bruto, str) and bruto.strip().lower() in NIVELES_5X:
        nivel = NIVELES_5X[bruto.strip().lower()]
    else:
        try:
            nivel = int(float(bruto or 0))
        except (TypeError, ValueError):
            nivel = 0
    fecha = _fecha(_primero(alerta, cp["tiempo"]))
    agente = str(_primero(alerta, cp["agente"]) or "")
    log = str(_primero(alerta, cp["log"]) or "")
    fid = _primero(alerta, cp["id"])
    if fid is None:                                                    # sin id propio: huella estable de lo que identifica el evento
        fid = hashlib.sha1(f"{fecha.isoformat()}|{regla_id}|{agente}|{log[:200]}".encode()).hexdigest()
    mitre = [t.upper() for t in _lista(_primero(alerta, cp["mitre"]))]
    cves = sorted({c.upper() for c in _lista(_primero(alerta, cp["cve"])) if RE_CVE.match(c)})
    try:
        cvss = float(_primero(alerta, cp["cvss"])) if _primero(alerta, cp["cvss"]) is not None else None
    except (TypeError, ValueError):
        cvss = None
    ctx = {k: str(v)[:400] for k in ("proceso", "comando", "directorio", "usuario_efectivo", "resultado", "agente_id", "equipo", "so") if (v := _primero(alerta, cp[k])) not in (None, "")}
    return {"wazuh_finding_id": str(fid), "fecha": fecha, "contexto": ctx, "nivel": max(0, min(15, nivel)), "regla_id": str(regla_id) if regla_id is not None else None,
            "descripcion": descripcion, "agente": agente, "log": log[:300], "fuente": fuente,
            "tecnicas_wazuh": [t for t in mitre if RE_TECNICA.match(t) and t in validas], "tecnicas_descartadas": [t for t in mitre if not (RE_TECNICA.match(t) and t in validas)],
            "tacticas": sorted({x.upper() for x in _lista(_primero(alerta, cp["tacticas"])) if re.match(r"^TA\d{4}$", x, re.I)}),
            "ip": str(_primero(alerta, cp["ip"]) or ""), "usuario": str(_primero(alerta, cp["usuario"]) or ""), "accion": str(_primero(alerta, cp["accion"]) or ""),
            "integracion": str(_primero(alerta, cp["integracion"]) or ""),
            "cve_ids": cves, "cvss": cvss if cvss is None or 0 <= cvss <= 10 else None}


def puntaje(h: dict) -> float:
    """Urgencia 0-100: el nivel de la regla (0-15) escalado; si hay CVSS se promedia con el. KEV y EPSS se sumaran cuando se cargue esa fuente (pendiente)."""
    base = h["nivel"] / 15 * 100
    if h.get("cvss") is not None:
        base = 0.5 * base + 0.5 * h["cvss"] * 10
    return round(max(0.0, min(100.0, base)), 1)


# ------------------------------------------------------------------ webhook
def verificar_firma(secreto: str, cuerpo: bytes, cabecera: str | None) -> bool:
    if not secreto or not cabecera or not cabecera.startswith("sha256="):
        return False
    esperado = hmac.new(secreto.encode(), cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, cabecera[len("sha256="):].strip())


# ------------------------------------------------------------------ estado (punto de lectura) persistente
class Estado:
    def __init__(self, ruta: str | Path) -> None:
        self.ruta = Path(ruta)

    def leer(self) -> dict:
        try:
            return json.loads(self.ruta.read_text())
        except (OSError, ValueError):
            return {}

    def guardar(self, datos: dict) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.ruta.parent, suffix=".tmp")
        with os.fdopen(fd, "w") as f:
            json.dump(datos, f)
        os.replace(tmp, self.ruta)                                     # atomico: un corte a medias no deja el archivo roto


# ------------------------------------------------------------------ via 1: Wazuh indexer (REST)
class FuenteIndexer:
    def __init__(self, url: str, *, usuario: str | None = None, contrasena: str | None = None, token: str | None = None, indice: str = "wazuh-findings-v5-*",
                 campo_tiempo: str = "@timestamp", ca: str | None = None, verificar_tls: bool = True, verificar_host: bool = True, tam: int = 200, cliente: Any = None, estado: Estado | None = None) -> None:
        import httpx
        self.indice, self.campo, self.tam, self.estado = indice, campo_tiempo, tam, estado
        if cliente is not None:
            self.http = cliente
        else:
            cabeceras = {"Authorization": f"Bearer {token}"} if token else {}
            auth = (usuario, contrasena) if usuario and contrasena and not token else None
            verify: Any = ca if ca else verificar_tls
            if ca and not verificar_host:
                # La CA se sigue verificando (cadena completa); solo se omite que el NOMBRE del certificado coincida, y unicamente hacia la propia maquina
                # (p. ej. el indexer de Docker emite su certificado para "wazuh.indexer", no para 127.0.0.1).
                import ssl
                from urllib.parse import urlparse
                if urlparse(url).hostname not in ("127.0.0.1", "localhost", "::1"): raise FuenteError("AEGIS_WAZUH_VERIFICAR_HOST=0 solo se permite hacia 127.0.0.1 o localhost")
                verify = ssl.create_default_context(cafile=ca); verify.check_hostname = False
            self.http = httpx.Client(base_url=url.rstrip("/"), headers=cabeceras, auth=auth, timeout=20, verify=verify)

    def leer(self) -> list[dict]:
        est = self.estado.leer().get("indexer", {}) if self.estado else {}
        ts, vistos = est.get("ts"), set(est.get("vistos", []))
        filtro = {"range": {self.campo: {"gte": ts}}} if ts else {"match_all": {}}                      # gte + lista de vistos: no se pierden eventos con la misma marca de tiempo
        cuerpo: dict[str, Any] = {"size": self.tam, "query": filtro, "sort": [{self.campo: "asc"}, {"_doc": "asc"}]}
        salida: list[dict] = []
        ultimo_ts = ts
        while True:
            try:
                r = self.http.post(f"/{self.indice}/_search", json=cuerpo)
            except Exception as e:                                                               # no se imprime e: podria traer la URL con credenciales
                raise FuenteError(f"no se pudo conectar al indexer ({type(e).__name__})") from None
            if r.status_code in (401, 403):
                raise FuenteError(f"el indexer rechazo las credenciales (HTTP {r.status_code})")
            if r.status_code != 200:
                raise FuenteError(f"el indexer respondio HTTP {r.status_code}")
            hits = r.json().get("hits", {}).get("hits", [])
            if not hits:
                break
            for h in hits:
                src = dict(h.get("_source", {}))
                src.setdefault("id", h.get("_id"))
                if str(src.get("id")) in vistos:
                    continue
                salida.append(src)
                t = _get(src, self.campo) if "." in self.campo else src.get(self.campo)
                ultimo_ts = t or ultimo_ts
            if len(hits) < self.tam:
                break
            cuerpo["search_after"] = hits[-1].get("sort")
        if self.estado and salida:
            ids_ultimo = [str(s["id"]) for s in salida if (_get(s, self.campo) if "." in self.campo else s.get(self.campo)) == ultimo_ts]
            self.estado.guardar({**self.estado.leer(), "indexer": {"ts": ultimo_ts, "vistos": (list(vistos) + ids_ultimo)[-2000:]}})
        return salida


# ------------------------------------------------------------------ via 2: archivo alerts.json
class FuenteArchivo:
    def __init__(self, ruta: str | Path, estado: Estado | None = None) -> None:
        self.ruta, self.estado = Path(ruta), estado
        self.invalidas = 0

    def leer(self) -> list[dict]:
        try:
            st = self.ruta.stat()
        except OSError as e:
            raise FuenteError(f"no se puede leer el archivo de alertas ({type(e).__name__})") from None
        est = (self.estado.leer().get("archivo", {}) if self.estado else {})
        offset = est.get("offset", 0) if est.get("inode") == st.st_ino and st.st_size >= est.get("offset", 0) else 0     # otro inodo o mas corto: rotado, se lee desde el inicio
        salida: list[dict] = []
        with open(self.ruta, "rb") as f:
            f.seek(offset)
            while True:
                linea = f.readline()
                if not linea:
                    break
                if not linea.endswith(b"\n"):                          # linea a medio escribir: se deja para la proxima lectura
                    break
                offset += len(linea)
                try:
                    obj = json.loads(linea)
                    if isinstance(obj, dict):
                        salida.append(obj)
                except ValueError:
                    self.invalidas += 1
        if self.estado:
            self.estado.guardar({**self.estado.leer(), "archivo": {"inode": st.st_ino, "offset": offset}})
        return salida


# ------------------------------------------------------------------ procesamiento: cola de llegada -> heap por urgencia -> guardado
class Ingestor:
    """Cada alerta entra a la COLA (orden de llegada) y se procesa por URGENCIA con el heap propio (aegis.ds): lo mas urgente se resuelve primero aunque haya llegado despues."""

    def __init__(self, guardar: Callable[[dict], bool], *, buscar_semantico: Callable[[str], list[str]] | None = None, nivel_min: int = 3, tope_semantico: int = 20,
                 campos: dict[str, list[str]] | None = None, validas: set[str] | None = None) -> None:
        self.guardar, self.buscar_semantico, self.nivel_min, self.tope_semantico, self.campos, self.validas = guardar, buscar_semantico, nivel_min, tope_semantico, campos, validas
        self.llegada: Queue[dict] = Queue()
        self._vistos: set[str] = set()                                  # dedupe temprano: evita gastar una busqueda semantica en algo ya recibido
        self.stats = {"recibidas": 0, "ignoradas_nivel": 0, "invalidas": 0, "duplicadas": 0, "guardadas": 0, "tecnica_wazuh": 0, "tecnica_semantica": 0, "sin_tecnica": 0, "errores_semantica": 0}

    def recibir(self, alerta: dict, fuente: str) -> bool:
        h = normalizar(alerta, fuente, self.campos, self.validas)
        if h is None:
            self.stats["invalidas"] += 1
            return False
        if h["nivel"] < self.nivel_min:
            self.stats["ignoradas_nivel"] += 1
            return False
        if h["wazuh_finding_id"] in self._vistos:
            self.stats["duplicadas"] += 1
            return False
        if len(self._vistos) > 50_000:
            self._vistos.clear()
        self._vistos.add(h["wazuh_finding_id"])
        h["puntaje"] = puntaje(h)
        self.llegada.enqueue(h)
        self.stats["recibidas"] += 1
        return True

    def _resolver(self, h: dict, semanticas: list[int]) -> None:
        h["tecnica_id"], h["tecnicas_candidatas"], h["tecnica_origen"] = None, [], None
        if h["tecnicas_wazuh"]:                                         # Wazuh ya la trae: se usa directo, sin buscar
            h["tecnica_id"], h["tecnicas_candidatas"], h["tecnica_origen"] = h["tecnicas_wazuh"][0], h["tecnicas_wazuh"], "wazuh"
            self.stats["tecnica_wazuh"] += 1
        elif self.buscar_semantico and semanticas[0] < self.tope_semantico and h["descripcion"]:
            semanticas[0] += 1
            try:
                c = h.get("contexto") or {}                                       # al embedding (Modal) no salen cuentas, equipos ni IPs: la tecnica depende de la forma del evento, no de quien
                red = Redactor({"CUENTA": [h.get("usuario", ""), c.get("usuario_efectivo", "")], "EQUIPO": [h.get("agente", ""), c.get("equipo", "")]})
                ids = self.buscar_semantico(red.redactar(h["descripcion"] + " " + h["log"])[:600])
            except Exception:
                self.stats["errores_semantica"] += 1
                ids = []
            if ids:
                h["tecnica_id"], h["tecnicas_candidatas"], h["tecnica_origen"] = ids[0], ids[:5], "aegis-semantico"
                self.stats["tecnica_semantica"] += 1
        if h["tecnica_id"] is None:
            self.stats["sin_tecnica"] += 1

    def procesar(self, max_n: int = 100) -> list[dict]:
        """Vacia la cola de llegada hacia el heap por urgencia y procesa hasta `max_n`, lo mas urgente primero. Devuelve los hallazgos guardados."""
        pq: PriorityQueue[dict] = PriorityQueue(max_first=True)
        while self.llegada:
            h = self.llegada.dequeue()
            pq.push(h, h["puntaje"])
        guardados, semanticas = [], [0]
        for _ in range(min(max_n, len(pq))):
            h = pq.pop()
            self._resolver(h, semanticas)
            if self.guardar(h):
                self.stats["guardadas"] += 1
                guardados.append(h)
            else:
                self.stats["duplicadas"] += 1
        for sobrante in _drenar(pq):                                    # lo que no cupo en este ciclo vuelve a la cola, sin perderse
            self.llegada.enqueue(sobrante)
        return guardados


def _drenar(pq: PriorityQueue) -> list[dict]:
    out = []
    while pq:
        out.append(pq.pop())
    return out


# ------------------------------------------------------------------ construccion desde la configuracion
def construir_fuente(estado: Estado) -> FuenteIndexer | FuenteArchivo | None:
    tipo = os.environ.get("AEGIS_WAZUH_FUENTE", "ninguna").lower()
    if tipo == "indexer":
        url = os.environ.get("AEGIS_WAZUH_INDEXER_URL")
        if not url:
            raise FuenteError("falta AEGIS_WAZUH_INDEXER_URL")
        pw_archivo = C.RAIZ / "secrets/wazuh_indexer_password.txt"
        return FuenteIndexer(url, usuario=os.environ.get("AEGIS_WAZUH_INDEXER_USUARIO"), token=os.environ.get("AEGIS_WAZUH_INDEXER_TOKEN"),
                             contrasena=(os.environ.get("AEGIS_WAZUH_INDEXER_PASSWORD") or (pw_archivo.read_text().strip() if pw_archivo.exists() else None)),
                             indice=os.environ.get("AEGIS_WAZUH_INDICE", "wazuh-findings-v5-*"), campo_tiempo=os.environ.get("AEGIS_WAZUH_CAMPO_TIEMPO", "@timestamp"),
                             ca=os.environ.get("AEGIS_WAZUH_CA"), verificar_tls=os.environ.get("AEGIS_WAZUH_VERIFICAR_TLS", "1") != "0", verificar_host=os.environ.get("AEGIS_WAZUH_VERIFICAR_HOST", "1") != "0", estado=estado)
    if tipo == "archivo":
        return FuenteArchivo(os.environ.get("AEGIS_WAZUH_ARCHIVO", "/var/ossec/logs/alerts/alerts.json"), estado)
    return None
