"""Vector disperso (palabras clave) calculado en local, sin API. Qdrant aplica el IDF (modifier=idf)."""
import re
import zlib
from collections import Counter

_TOKEN = re.compile(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*")

# Palabras que no ayudan a distinguir una tecnica de otra (ingles + espanol). Se aplican solo a
# palabras sueltas: los ids (t1021.002, cve-2024-3400) y sus partes nunca se filtran.
VACIAS = frozenset("""
a an the at on in of to and or for with from by is was were be been being it its this that these those as are
has have had not no into over under after before up down out off than then so via using use used when which who
whom also can may might will would should could such their they them he she we you i am pm if but about
el la los las un una unos unas de del al y o u en con por para que se su sus es fue fueron son lo como mas pero
si sobre entre desde hasta tras ya ni le les me mi tu te nos hay ser sido esta este esto estos estas ese esa
""".split())


def tokens(texto: str) -> list[str]:
    out = []
    for t in _TOKEN.findall(texto.lower()):
        if re.search(r"[.\-]", t):
            out.append(t)                               # id completo: t1021.002, cve-2024-3400
            out += re.findall(r"[a-z0-9]+", t)          # y sus partes: t1021, 002
        elif t not in VACIAS and not (t.isdigit() and len(t) <= 2):
            out.append(t)                               # palabra suelta (sin vacias ni numeros de 1-2 cifras)
    return out


def vector_disperso(texto: str) -> dict:
    """{'indices': [...], 'values': [...]} con indice = crc32(token) (u32, determinista) y valor = frecuencia."""
    cuenta = Counter(zlib.crc32(t.encode()) for t in tokens(texto))
    idx = sorted(cuenta)
    return {"indices": idx, "values": [float(cuenta[i]) for i in idx]}
