"""Redis: cache de respuestas (24 h), limite de peticiones (60 s). Claves segun docs/CONTRATO_IDS.md: cache:{sha256(consulta normalizada)}, ratelimit:{usuario}. Si Redis cae, el servicio sigue sin cache."""
import hashlib, json, re
import redis
from aegis.ds import LRUCache
from . import config as C

_l1 = LRUCache(512, ttl=600, thread_safe=True)        # nivel 1: memoria del proceso (LRU propio, 10 min). Nivel 2: Redis (24 h).

_r = None
def _cliente():
    global _r
    if _r is None: _r = redis.Redis.from_url(C.REDIS_URL, password=C.secreto("redis_password.txt", "REDIS_PASSWORD"), socket_timeout=2, decode_responses=True)
    return _r

def normalizar(t: str) -> str: return re.sub(r"\s+", " ", t.strip().lower())
def clave(consulta: str, k: int) -> str: return "cache:" + hashlib.sha256(f"{C.MODELO}|{k}|{normalizar(consulta)}".encode()).hexdigest()

def leer(consulta: str, k: int):
    cl = clave(consulta, k)
    v = _l1.get(cl)
    if v is not None: return v
    try:
        raw = _cliente().get(cl)
        if raw:
            v = json.loads(raw); _l1.put(cl, v); return v        # promueve a nivel 1
    except Exception: pass
    return None
def guardar(consulta: str, k: int, valor: dict) -> None:
    cl = clave(consulta, k); _l1.put(cl, valor)
    try: _cliente().set(cl, json.dumps(valor, ensure_ascii=False), ex=24 * 3600)
    except Exception: pass
def limite(usuario: str, maximo: int = 30) -> bool:
    """True si puede seguir; False si superó el maximo de peticiones en 60 s."""
    try:
        r = _cliente(); k = f"ratelimit:{usuario}"; n = r.incr(k)
        if n == 1: r.expire(k, 60)
        return n <= maximo
    except Exception: return True
