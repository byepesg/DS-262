"""Redaccion REVERSIBLE de datos sensibles antes de enviar texto a un servicio externo (LLM, embedding en Modal).
Cada IP, correo, MAC, ruta de usuario y nombre conocido se reemplaza por una etiqueta estable (<IP1>, <CUENTA2>, <EQUIPO1>...) y la respuesta se restaura localmente con `restaurar`:
el proveedor razona sobre la estructura sin ver los valores, y el analista ve la respuesta con los datos reales. Lo que NO cubre: secretos con formato libre (una contrasena en
medio de una frase), nombres que no se le indicaron en `conocidos` y datos que el propio texto describa en palabras. Es una reduccion de exposicion, no anonimato."""
from __future__ import annotations

import re

RE_IPV4 = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")
RE_IPV6 = re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}\b")
RE_CORREO = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
RE_MAC = re.compile(r"\b(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}\b")
RE_HOME = re.compile(r"(?i)((?:/home/|/Users/|[A-Z]:\\Users\\))([^/\\\s\"']+)")
RE_URL_CRED = re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://)([^/\s:@]+):([^/\s@]+)@")
RE_SECRETO = re.compile(r"(?i)\b(pass(?:word|wd)?|contrase[nñ]a|secret|token|api[_-]?key)\s*[=:]\s*(\S+)")


class Redactor:
    def __init__(self, conocidos: dict[str, list[str]] | None = None) -> None:
        self.mapa: dict[str, str] = {}           # etiqueta -> valor real
        self._inv: dict[tuple[str, str], str] = {}
        self._n: dict[str, int] = {}
        self.conocidos = {tipo: [v for v in vs if v and len(v) >= 3] for tipo, vs in (conocidos or {}).items()}

    def _tag(self, tipo: str, valor: str) -> str:
        k = (tipo, valor.lower())
        if k not in self._inv:
            self._n[tipo] = self._n.get(tipo, 0) + 1
            etiqueta = f"<{tipo}{self._n[tipo]}>"
            self._inv[k] = etiqueta; self.mapa[etiqueta] = valor
        return self._inv[k]

    def redactar(self, texto: str) -> str:
        t = texto or ""
        t = RE_URL_CRED.sub(lambda m: f"{m.group(1)}{self._tag('CUENTA', m.group(2))}:<SECRETO>@", t)
        t = RE_SECRETO.sub(lambda m: f"{m.group(1)}=<SECRETO>", t)
        for tipo, valores in self.conocidos.items():
            for v in sorted(valores, key=len, reverse=True):                   # lo mas largo primero: "svc-backup" antes que "svc"
                t = re.sub(rf"(?<![\w-]){re.escape(v)}(?![\w-])", lambda m, tipo=tipo: self._tag(tipo, m.group(0)), t, flags=re.I)
        t = RE_CORREO.sub(lambda m: self._tag("CORREO", m.group(0)), t)
        t = RE_MAC.sub(lambda m: self._tag("MAC", m.group(0)), t)
        t = RE_IPV4.sub(lambda m: self._tag("IP", m.group(0)), t)
        t = RE_IPV6.sub(lambda m: self._tag("IP", m.group(0)), t)
        t = RE_HOME.sub(lambda m: m.group(1) + self._tag("CUENTA", m.group(2)), t)
        return t

    def restaurar(self, texto: str) -> str:
        for etiqueta in sorted(self.mapa, key=len, reverse=True):               # <IP10> antes que <IP1>
            texto = texto.replace(etiqueta, self.mapa[etiqueta])
        return texto
