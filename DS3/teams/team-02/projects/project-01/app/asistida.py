"""Consulta ASISTIDA: un cuestionario guiado para describir un COMPORTAMIENTO QUE NINGUNA ALERTA CUBRIO y obtener la tecnica de ATT&CK con mas precision que con texto libre.
NO es para incidentes que ya traen alerta de Wazuh (esos traen su propia tecnica: se abren desde la bandeja).
Como gana precision: (1) cada respuesta aporta frases tecnicas (el buscador rinde mucho mas con rasgos tecnicos que con relato vago), (2) pistas de TACTICA y de SISTEMA reordenan,
(3) se busca por varias facetas (lo principal, las señales, el contexto, lo libre) y se FUNDEN los rankings (RRF). Todo determinista, sin LLM; el formulario (FORMULARIO) lo sirve la API y Design lo dibuja.
Contrato y pantallas: docs/CONSULTA_ASISTIDA.md."""
from __future__ import annotations

import re

ALCANCE = "Para comportamientos que viste y que ninguna alerta cubrió. Si ya hay una alerta de Wazuh, abre el incidente: trae su propia técnica y la cadena."
PRIVACIDAD = "Lo que escribas se envía a Modal para calcular el vector de búsqueda. No pegues contraseñas ni datos personales."
OS = {"windows": ("Windows",), "linux": ("Linux",), "macos": ("macOS",), "nube": ("IaaS", "SaaS", "Azure AD", "Office 365", "Google Workspace", "Identity Provider"), "red": ("Network Devices", "Network")}


def op(id: str, etiqueta: str, frase: str, tacticas: tuple = ()) -> dict:
    return {"id": id, "etiqueta": etiqueta, "frase": frase, "tacticas": list(tacticas)}


SISTEMA = {"id": "sistema", "etiqueta": "¿En qué sistema pasó?", "tipo": "opcion", "ayuda": "Ayuda a descartar técnicas de otras plataformas.", "bucket": "principal", "opciones": [
    op("windows", "Windows", "en Windows"), op("linux", "Linux", "en Linux"), op("macos", "macOS", "en macOS"), op("nube", "Nube o aplicación en línea", "en un servicio en la nube"), op("red", "Equipo de red", "en un equipo de red")]}
CUENTA = {"id": "cuenta", "etiqueta": "¿Qué cuenta estuvo involucrada?", "tipo": "texto", "ayuda": "Opcional. Sirve para avisarte si ya hay un incidente con esa cuenta.", "bucket": None}
IP = {"id": "ip", "etiqueta": "¿Desde o hacia qué IP o dominio?", "tipo": "texto", "ayuda": "Opcional. Igual: para relacionarlo con incidentes abiertos.", "bucket": None}
EQUIPO = {"id": "equipo", "etiqueta": "¿En qué equipo?", "tipo": "texto", "ayuda": "Opcional.", "bucket": None}
LIBRE = {"id": "descripcion", "etiqueta": "¿Algo más que quieras contar?", "tipo": "texto", "ayuda": "En tus palabras.", "bucket": "libre", "max": 400}
CMD = {"id": "linea_comando", "etiqueta": "Línea de comandos o ruta exacta, si la tienes", "tipo": "texto", "ayuda": "Pégala tal cual; es lo que más ayuda a afinar.", "bucket": "libre", "max": 400}

TIPOS = [
    {"id": "ejecucion", "titulo": "Se ejecutó un programa o comando", "frase": "se ejecutó un programa o comando", "ayuda": "Un proceso que arrancó o un comando que se corrió.", "preguntas": [
        {"id": "objeto", "etiqueta": "¿Qué programa o comando era?", "tipo": "texto", "ayuda": "Por ejemplo svchost.exe, powershell, un .bat. Opcional.", "bucket": "principal", "max": 120},
        {"id": "padre", "etiqueta": "¿Quién lo lanzó?", "tipo": "opcion", "ayuda": "El proceso padre.", "bucket": "contexto", "opciones": [
            op("office", "Un documento de Office o un PDF", "lanzado por un documento de Office o PDF (proceso hijo de Word, Excel o Acrobat)", ("TA0001", "TA0002")),
            op("navegador", "El navegador", "lanzado por el navegador tras una descarga", ("TA0001", "TA0002")),
            op("correo", "El cliente de correo", "lanzado desde un adjunto de correo", ("TA0001",)),
            op("servicio", "Un servicio o una tarea programada", "lanzado por un servicio o una tarea programada", ("TA0003", "TA0002")),
            op("usuario", "El usuario desde el escritorio", "lanzado manualmente por el usuario desde el escritorio", ("TA0002",)),
            op("remoto", "Una sesión remota", "lanzado desde una sesión remota", ("TA0008",)),
            op("desconocido", "No lo sé", "")]},
        {"id": "ruta", "etiqueta": "¿Desde qué ruta corría?", "tipo": "opcion", "ayuda": "", "bucket": "contexto", "opciones": [
            op("sistema", "Carpeta del sistema (System32, /usr/bin)", "ejecutado desde una carpeta del sistema"),
            op("temporal", "Carpeta temporal, descargas o de usuario", "ejecutable lanzado desde una carpeta temporal o de descargas del usuario", ("TA0002", "TA0005")),
            op("externa", "Una unidad externa o USB", "ejecutable lanzado desde una unidad USB o medio extraíble", ("TA0001",)),
            op("red", "Un recurso de red compartido", "ejecutable lanzado desde un recurso compartido de red", ("TA0008",)),
            op("desconocida", "No lo sé", "")]},
        {"id": "senales", "etiqueta": "¿Notaste alguna de estas señales?", "tipo": "multi", "ayuda": "Marca todas las que apliquen.", "bucket": "senales", "opciones": [
            op("codificada", "Línea de comandos codificada u ofuscada", "línea de comandos codificada en base64 u ofuscada", ("TA0002", "TA0005")),
            op("oculto", "Se lanzó oculto, sin ventana", "ejecución con ventana oculta", ("TA0005",)),
            op("memoria", "Tocó la memoria de otro proceso o un proceso del sistema se comportaba raro", "inyección de código en otro proceso, proceso legítimo creado en estado suspendido y su memoria reemplazada (process hollowing)", ("TA0005", "TA0004")),
            op("hijos", "Creó otros procesos o shells", "creó procesos hijo o abrió una shell", ("TA0002",)),
            op("internet", "Se conectó a internet", "conexión de red saliente desde el proceso", ("TA0011",)),
            op("archivos", "Escribió o borró archivos", "creó o borró archivos en disco", ()),
            op("registro", "Cambió el registro o instaló servicios", "modificó el registro de Windows o instaló un servicio", ("TA0003",)),
            op("credenciales", "Leyó credenciales o la memoria de lsass", "accedió a credenciales o a la memoria del proceso lsass", ("TA0006",))]},
        SISTEMA, EQUIPO, CUENTA, CMD, LIBRE]},
    {"id": "acceso", "titulo": "Inicio de sesión o uso de una cuenta", "frase": "actividad de inicio de sesión o uso de una cuenta", "ayuda": "Logins, fallos, cuentas usadas de forma rara.", "preguntas": [
        {"id": "resultado", "etiqueta": "¿Cómo terminó?", "tipo": "opcion", "bucket": "principal", "opciones": [
            op("fallo", "Fallaron los intentos", "intentos de autenticación fallidos", ("TA0006",)), op("exito", "Entró", "inicio de sesión correcto", ("TA0001",)), op("ambos", "Fallaron varios y al final entró", "muchos intentos fallidos seguidos de un inicio de sesión correcto", ("TA0006", "TA0001"))]},
        {"id": "patron", "etiqueta": "¿Qué patrón viste?", "tipo": "opcion", "bucket": "senales", "opciones": [
            op("una_muchos", "Una cuenta con muchas contraseñas", "muchos intentos de contraseña contra una misma cuenta (fuerza bruta)", ("TA0006",)),
            op("muchas_una", "Muchas cuentas con la misma contraseña", "la misma contraseña probada contra muchas cuentas (password spraying)", ("TA0006",)),
            op("lugar_nuevo", "Una cuenta válida desde un lugar o equipo nuevo", "uso de una cuenta válida desde una ubicación o equipo inusual", ("TA0001", "TA0003")),
            op("servicio", "Una cuenta de servicio usada por una persona", "cuenta de servicio usada de forma interactiva", ("TA0001", "TA0003")),
            op("horario", "Fuera de horario", "inicio de sesión fuera del horario habitual", ("TA0001",)),
            op("credenciales_filtradas", "Credenciales que parecen filtradas o reutilizadas", "uso de credenciales robadas o reutilizadas", ("TA0001", "TA0006")),
            op("ninguno", "Ninguno en especial", "")]},
        {"id": "via", "etiqueta": "¿Por qué medio?", "tipo": "opcion", "bucket": "contexto", "opciones": [
            op("ssh", "SSH", "por SSH"), op("rdp", "Escritorio remoto (RDP)", "por escritorio remoto RDP"), op("vpn", "VPN", "por VPN"), op("web", "Aplicación web o nube", "en una aplicación web o servicio en la nube"), op("consola", "Consola o equipo físico", "en la consola local"), op("smb", "Recurso compartido (SMB)", "por recurso compartido SMB")]},
        {"id": "origen", "etiqueta": "¿De dónde venía?", "tipo": "opcion", "bucket": "contexto", "opciones": [op("interno", "De la red interna", "desde la red interna"), op("externo", "De internet", "desde una IP externa en internet"), op("desconocido", "No lo sé", "")]},
        SISTEMA, EQUIPO, CUENTA, IP, LIBRE]},
    {"id": "persistencia", "titulo": "Algo quedó configurado para volver a ejecutarse", "frase": "se configuró algo para que se ejecute de nuevo", "ayuda": "Tareas, servicios, cuentas nuevas, arranque.", "preguntas": [
        {"id": "mecanismo", "etiqueta": "¿Qué se creó o cambió?", "tipo": "opcion", "bucket": "senales", "obligatoria": True, "opciones": [
            op("tarea", "Una tarea programada o cron", "creación de una tarea programada o entrada de cron que ejecuta un programa", ("TA0003", "TA0002")),
            op("servicio", "Un servicio nuevo", "instalación de un servicio nuevo que ejecuta un binario", ("TA0003",)),
            op("arranque", "Algo que corre al iniciar sesión o el equipo", "programa agregado al inicio automático (clave Run, carpeta Startup, rc.local)", ("TA0003",)),
            op("cuenta", "Una cuenta nueva", "creación de una cuenta local nueva", ("TA0003",)),
            op("clave_ssh", "Una clave SSH autorizada", "clave pública agregada a authorized_keys", ("TA0003",)),
            op("wmi", "Una suscripción WMI o un hook del sistema", "suscripción de eventos WMI o modificación de un componente del sistema para ejecutar código", ("TA0003", "TA0004"))]},
        {"id": "objeto", "etiqueta": "¿Qué ejecuta o cómo se llama?", "tipo": "texto", "bucket": "principal", "max": 120},
        {"id": "ruta", "etiqueta": "¿El binario está en una ruta rara?", "tipo": "opcion", "bucket": "contexto", "opciones": [op("rara", "Sí, carpeta temporal o de usuario", "apunta a un binario en una carpeta temporal o de usuario", ("TA0005",)), op("normal", "No, ruta del sistema", ""), op("nose", "No lo sé", "")]},
        SISTEMA, EQUIPO, CUENTA, CMD, LIBRE]},
    {"id": "privilegios", "titulo": "Cambió permisos, rol o se escalaron privilegios", "frase": "cambio de permisos, rol o escalada de privilegios", "ayuda": "sudo, roles de administrador, grupos, tokens.", "preguntas": [
        {"id": "mecanismo", "etiqueta": "¿Qué pasó?", "tipo": "opcion", "bucket": "senales", "obligatoria": True, "opciones": [
            op("sudo", "Se usó sudo o runas con comandos raros", "uso de sudo o ejecución elevada para comandos inusuales", ("TA0004",)),
            op("rol", "Una cuenta recibió rol o grupo de administrador", "una cuenta fue agregada a un rol o grupo de administradores", ("TA0004", "TA0003")),
            op("rol_nube", "Se otorgó un rol de administrador en la nube", "se otorgó un rol privilegiado en un servicio en la nube", ("TA0004", "TA0003")),
            op("token", "Se usó un token o ticket de otro usuario", "uso de un token o ticket robado para actuar como otro usuario", ("TA0004", "TA0008")),
            op("exploit", "Un proceso pasó a ser SYSTEM/root sin motivo", "un proceso obtuvo privilegios de SYSTEM o root de forma inesperada", ("TA0004",)),
            op("uac", "Se saltó el aviso de elevación (UAC)", "elusión del control de cuentas de usuario UAC", ("TA0004", "TA0005"))]},
        {"id": "origen", "etiqueta": "¿Lo hizo la misma cuenta o otra?", "tipo": "opcion", "bucket": "contexto", "opciones": [op("misma", "La misma cuenta", ""), op("otra", "Otra cuenta administradora", "otorgado por otra cuenta administradora"), op("nose", "No lo sé", "")]},
        SISTEMA, EQUIPO, CUENTA, CMD, LIBRE]},
    {"id": "archivos", "titulo": "Se tocaron, copiaron, comprimieron o cifraron archivos", "frase": "actividad sobre archivos", "ayuda": "Búsqueda de archivos, compresión, copias, cifrado, borrado.", "preguntas": [
        {"id": "accion", "etiqueta": "¿Qué se hizo con ellos?", "tipo": "multi", "bucket": "senales", "obligatoria": True, "opciones": [
            op("enumerar", "Se recorrieron o listaron muchos", "enumeración masiva de archivos y directorios", ("TA0007",)),
            op("comprimir", "Se comprimieron o empaquetaron", "compresión de muchos archivos en un archivo comprimido antes de sacarlos", ("TA0009",)),
            op("copiar", "Se copiaron a otra carpeta o unidad", "copia de archivos a una carpeta de preparación o a un medio externo", ("TA0009",)),
            op("subir", "Se subieron a internet o a la nube", "subida de un gran volumen de datos a un servicio web o almacenamiento en la nube", ("TA0010",)),
            op("cifrar", "Se cifraron o renombraron en masa", "cifrado masivo de archivos con cambio de extensión", ("TA0040",)),
            op("borrar", "Se borraron, incluidas copias de respaldo", "borrado de archivos y de copias de seguridad o sombra", ("TA0040",)),
            op("leer_sensibles", "Se leyeron archivos de credenciales o claves", "lectura de archivos de credenciales, claves o contraseñas", ("TA0006",))]},
        {"id": "volumen", "etiqueta": "¿Cuánto?", "tipo": "opcion", "bucket": "contexto", "opciones": [op("pocos", "Pocos", ""), op("muchos", "Muchos, cientos o más", "un gran número de archivos"), op("nose", "No lo sé", "")]},
        SISTEMA, EQUIPO, CUENTA, IP, CMD, LIBRE]},
    {"id": "red", "titulo": "Tráfico o conexiones de red raras", "frase": "tráfico de red inusual", "ayuda": "Escaneos, DNS raro, conexiones periódicas, subidas grandes, túneles.", "preguntas": [
        {"id": "patron", "etiqueta": "¿Qué patrón viste?", "tipo": "opcion", "bucket": "senales", "obligatoria": True, "opciones": [
            op("escaneo", "Un equipo probó muchos puertos o equipos", "escaneo de puertos o de equipos de la red", ("TA0007",)),
            op("dns", "Consultas DNS largas o a dominios raros", "consultas DNS largas o con subdominios aleatorios (posible túnel por DNS)", ("TA0011",)),
            op("periodica", "Conexiones periódicas a una misma IP", "conexiones salientes regulares a una misma dirección externa (beaconing)", ("TA0011",)),
            op("subida", "Una subida grande hacia fuera", "transferencia grande de datos hacia un destino externo", ("TA0010",)),
            op("tunel", "Un túnel o proxy no autorizado", "túnel de red o proxy no autorizado", ("TA0011",)),
            op("puerto_raro", "Un protocolo en un puerto que no le toca", "protocolo estándar sobre un puerto no habitual", ("TA0011", "TA0005")),
            op("lateral", "Conexiones entre equipos internos que no suelen hablar", "conexiones internas inusuales entre equipos (movimiento lateral)", ("TA0008",))]},
        {"id": "protocolo", "etiqueta": "¿Qué protocolo?", "tipo": "opcion", "bucket": "contexto", "opciones": [op("http", "HTTP o HTTPS", "sobre HTTP o HTTPS"), op("dns", "DNS", "sobre DNS"), op("smb", "SMB", "sobre SMB"), op("ssh", "SSH", "sobre SSH"), op("rdp", "RDP", "sobre RDP"), op("otro", "Otro o no lo sé", "")]},
        SISTEMA, EQUIPO, IP, LIBRE]},
    {"id": "defensas", "titulo": "Se apagó o alteró una defensa o un registro", "frase": "se desactivó o alteró una defensa o un registro de auditoría", "ayuda": "Antivirus, logs, auditoría, firewall.", "preguntas": [
        {"id": "que", "etiqueta": "¿Qué se tocó?", "tipo": "opcion", "bucket": "senales", "obligatoria": True, "opciones": [
            op("antivirus", "El antivirus o el EDR", "se deshabilitó o se detuvo el antivirus o el EDR", ("TA0112", "TA0005")),
            op("logs", "Se borraron registros de eventos", "borrado de los registros de eventos del sistema", ("TA0005",)),
            op("auditoria", "Se detuvo la auditoría o el agente", "se detuvo el servicio de auditoría o el agente de monitoreo", ("TA0112",)),
            op("firewall", "El firewall", "se modificaron o desactivaron reglas del firewall", ("TA0112",)),
            op("exclusion", "Se agregó una exclusión", "se agregó una exclusión de análisis al antivirus", ("TA0112", "TA0005")),
            op("tiempo", "Se cambió la hora o los archivos de log", "manipulación de marcas de tiempo o de archivos de log", ("TA0005",))]},
        SISTEMA, EQUIPO, CUENTA, CMD, LIBRE]},
    {"id": "otro", "titulo": "Otra cosa", "frase": "", "ayuda": "Si no encaja en ninguno: cuéntalo en tus palabras.", "preguntas": [SISTEMA, EQUIPO, CUENTA, IP, {**LIBRE, "obligatoria": True, "etiqueta": "Cuéntalo en tus palabras", "bucket": "principal"}]},
]
FORMULARIO = {"alcance": ALCANCE, "privacidad": PRIVACIDAD, "tipos": TIPOS}
_TIPO = {t["id"]: t for t in TIPOS}


class RespuestaInvalida(ValueError): pass


def validar(tipo: str, resp: dict) -> dict:
    """Limpia y valida las respuestas contra el formulario. Lanza RespuestaInvalida con un mensaje legible."""
    if tipo not in _TIPO: raise RespuestaInvalida("tipo de comportamiento desconocido")
    pregs = {q["id"]: q for q in _TIPO[tipo]["preguntas"]}; limpio: dict = {}
    for k, v in (resp or {}).items():
        q = pregs.get(k)
        if q is None: raise RespuestaInvalida(f"pregunta desconocida: {k}")
        ids = {o["id"] for o in q.get("opciones", [])}
        if q["tipo"] == "texto":
            if v is None or str(v).strip() == "": continue
            limpio[k] = re.sub(r"\s+", " ", str(v)).strip()[: q.get("max", 200)]
        elif q["tipo"] == "opcion":
            if v in (None, ""): continue
            if v not in ids: raise RespuestaInvalida(f"opción no válida en «{q['etiqueta']}»")
            limpio[k] = v
        else:
            v = [x for x in (v or []) if x]
            if any(x not in ids for x in v): raise RespuestaInvalida(f"opción no válida en «{q['etiqueta']}»")
            if v: limpio[k] = list(dict.fromkeys(v))
    faltan = [q["etiqueta"] for q in pregs.values() if q.get("obligatoria") and q["id"] not in limpio]
    if faltan: raise RespuestaInvalida("falta responder: " + "; ".join(faltan))
    if not limpio: raise RespuestaInvalida("responde al menos una pregunta")
    return limpio


def componer(tipo: str, resp: dict) -> dict:
    """Respuestas -> consultas por faceta (con peso) + pistas de tactica y de sistema + la lista de lo que cada respuesta aporto (para explicar el resultado)."""
    t = _TIPO[tipo]; cubos: dict[str, list[str]] = {"principal": [], "senales": [], "contexto": [], "libre": []}; tacticas: dict[str, int] = {}; aporto: list[str] = []; sistema = None
    if t["frase"]: cubos["principal"].append(t["frase"])
    for q in t["preguntas"]:
        v = resp.get(q["id"])
        if v is None: continue
        if q["tipo"] == "texto":
            if q["bucket"]: cubos[q["bucket"]].append(v)
            continue
        for oid in (v if isinstance(v, list) else [v]):
            o = next(o for o in q["opciones"] if o["id"] == oid)
            if q["id"] == "sistema": sistema = oid
            if o["frase"] and q["bucket"]: cubos[q["bucket"]].append(o["frase"])
            for ta in o["tacticas"]: tacticas[ta] = tacticas.get(ta, 0) + 1
            if o["frase"]: aporto.append(f"{q['etiqueta'].rstrip('?¿').lstrip('¿')}: {o['etiqueta']}")
    consultas = [(" ".join(cubos[b]).strip(), w) for b, w in (("principal", 1.0), ("senales", 1.3), ("contexto", 0.7), ("libre", 1.0)) if cubos[b]]
    # una sola faceta no se parte: la consulta completa tambien cuenta (da coherencia)
    todo = " ".join(" ".join(cubos[b]) for b in ("principal", "senales", "contexto", "libre")).strip()
    if len(consultas) > 1: consultas.append((todo, 1.0))
    return {"consultas": [(q[:900], w) for q, w in consultas if q], "tacticas": tacticas, "sistema": sistema, "aporto": aporto}


def fundir(listas: list[tuple[list[dict], float]], tacticas_pista: dict[str, int], nombres_tactica: dict[str, str], sistema: str | None, k: int = 10) -> list[dict]:
    """RRF de los rankings de cada faceta + bonos por tactica y por sistema. Devuelve candidatas con 'puntaje' (relativo, hasta ~1,2) y 'por_que'."""
    acum: dict[str, float] = {}; meta: dict[str, dict] = {}
    for cands, w in listas:
        for rango, c in enumerate(cands):
            acum[c["id"]] = acum.get(c["id"], 0.0) + w / (60 + rango + 1); meta.setdefault(c["id"], c)
    if not acum: return []
    mx = max(acum.values()); pista_nombres = {nombres_tactica.get(ta, ta): n for ta, n in tacticas_pista.items()}; total_pistas = sum(pista_nombres.values()) or 1
    out = []
    for tid, s in acum.items():
        c = meta[tid]; puntaje = s / mx; por_que = []
        coinc = [n for n in (c.get("tacticas") or []) if n in pista_nombres]
        if coinc:
            puntaje += 0.15 * min(1.0, sum(pista_nombres[n] for n in coinc) / total_pistas * 1.5); por_que.append("Táctica coincide con tus respuestas: " + ", ".join(coinc))
        if sistema and sistema in OS and c.get("plataformas"):
            pl = set(c["plataformas"])
            if pl & set(OS[sistema]): puntaje += 0.04; por_que.append(f"Aplica a {OS[sistema][0]}")
            elif sistema != "red": puntaje -= 0.15; por_que.append("No aplica al sistema que indicaste")
        out.append({**c, "puntaje": round(puntaje, 4), "por_que": por_que})
    out.sort(key=lambda x: -x["puntaje"])
    return out[:k]


def siguientes(tipo: str, resp: dict, candidatas: list[dict], n: int = 2) -> list[dict]:
    """Si las dos primeras estan cerca, que preguntar despues: las preguntas del tipo que aun no se respondieron (opciones/senales primero)."""
    if len(candidatas) < 2 or candidatas[0]["puntaje"] - candidatas[1]["puntaje"] > 0.12: return []
    pend = [q for q in _TIPO[tipo]["preguntas"] if q["id"] not in resp and q["tipo"] in ("opcion", "multi") and q["id"] != "sistema"]
    return [{"id": q["id"], "etiqueta": q["etiqueta"]} for q in pend[:n]]
