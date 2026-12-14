"""Intencion del texto del operador, SIN LLM y en microsegundos, ANTES de gastar un embedding (Modal) y una busqueda (Qdrant).
Tipos: charla (saludo, gracias, quien eres, ayuda...), poco_texto (casi sin contenido), fuera_de_tema (sin nada de seguridad/TI), tecnica (pide contexto de un ID T####), observacion (describe algo visto: se busca).
Regla de oro: el error caro es BLOQUEAR una descripcion real de un ataque; es preferible dejar pasar algo dudoso (la segunda capa, el puntaje minimo de la mejor tecnica, lo detiene despues).
La regla es un lexico de raices en espanol e ingles + patrones tecnicos (IP, dominio, ruta, extension, hash, CVE, ID de tecnica, bandera de comando). Se mide con scripts/evaluar_intencion.py."""
from __future__ import annotations

import re
import unicodedata

ID_TECNICA = re.compile(r"\bT\d{4}(?:\.\d{3})?\b", re.I)
PATRONES_TECNICOS = [
    re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"),                                    # IP
    re.compile(r"\b[\w-]+(?:\.[\w-]+)*\.(?:exe|dll|ps1|bat|cmd|vbs|js|jar|sh|py|lnk|iso|zip|rar|7z|docm?x?|xlsm?x?|pdf|sys|msi|tmp|log|evtx|bin)\b", re.I),   # archivo
    re.compile(r"\b[a-z0-9-]{2,}\.(?:com|net|org|io|ru|cn|xyz|top|info|onion|co|gov|edu)\b", re.I),   # dominio
    re.compile(r"(?:[a-z]:\\|\\\\|/etc/|/var/|/tmp/|/usr/|/bin/|~/|%\w+%|hk(?:ey_)?(?:lm|cu|cr)\\)", re.I),          # ruta, variable de entorno, clave de registro
    re.compile(r"\b[a-f0-9]{32,64}\b", re.I),                                       # hash
    re.compile(r"\bcve-\d{4}-\d{4,}\b", re.I),
    re.compile(r"(?:^|\s)-{1,2}[a-z]{2,}\b", re.I),                                 # bandera de comando (-enc, --hidden)
    re.compile(r"\b(?:event\s?id|evento)\s*\d{3,5}\b", re.I),                       # Event ID 4625
    re.compile(r"\b(?:puerto|port)\s*\d{2,5}\b", re.I),
]

# Señales FUERTES: casi nunca aparecen fuera de seguridad/TI. Las cortas (<=4 letras) coinciden EXACTAS; las largas por prefijo ("ejecut" cubre ejecutó, ejecutaron).
FUERTES_EXACTAS = set("su sudo root ssh rdp smb vpn dns ftp http https edr siem xss sql cve cmd usb ntlm sam ldap cron c2 aws gcp s3 dll exe ps1 lnk iso hash logs".split())
FUERTES_PREFIJO = tuple("""autentic login logon logoff contrasen password credencial token kerberos lsass privileg powershell pwsh bash shell script macro mshta rundll regsvr wmi psexec comando consola terminal
ejecut ofusc phishing escane nmap lateral persist exfil volcado beacon firewall cortafuego tunel antivirus sysmon wazuh malware ransomware troyano virus gusano backdoor rootkit spyware keylogger botnet payload
shellcode exploit vulnerab inyec cifr descifr encript cuarentena sandbox honeypot forense kerberos mimikatz cobalt metasploit sliver reverse webshell
docker kubernetes bucket powersploit bloodhound impacket netcat ncat socat certutil bitsadmin schtasks reg.exe wevtutil vssadmin""".split())
# Señales DÉBILES: palabras de TI que también se usan en el día a día ("mi cuenta bancaria", "el proceso de matrícula"): solas no bastan.
DEBILES_EXACTAS = set("red bd ip url pdf rar zip rol log api".split())
DEBILES_PREFIJO = tuple("""proces archiv fichero carpeta usuari cuenta cuentas correo mail email enlace link docx xlsx clave llave firma certific servidor servicio equipo host estacion laptop maquina redes trafic conex puerto
registr tarea programad instal actualiz descarg subid borr elimin modific acces evento alerta bloque detect memoria disco extern dispositivo sospech anomal inusual extran desconoc intento fallid fallo rechaz denegad
grupo roles permiso domin directorio agente sesion inici lanz cargo adjunt cambio nube cloud repositorio respaldo backup copia sincroniz""".split())
FRASES = ("fuerza bruta", "base de datos", "fuera de horario", "comando y control", "tarea programada", "cuenta de servicio", "inicio de sesion", "cambio de rol")
PARADA = set("""cuentame cuenta-me dime dame quiero necesito puedes puedo el la los las un una unos unas de del al a en y o u que se su sus es son fue fueron ha han he hay lo le les me mi mis nos te tu tus por para con sin sobre entre desde hasta como cuando donde porque pero si no ni ya muy mas menos esto eso esta ese estos esas
vi vio veo ver note noto detecte detecto aparecio aparecen algo alguien cosa cosas raro rara raros raras nuevo nueva""".split())

CHARLA = [
    ("saludo", re.compile(r"^(?:hola+|holi+|holis|buenas?|buenos dias|buen dia|buenas tardes|buenas noches|hey+|ey+|hello|hi|saludos|que tal|que hubo|quiubo|que mas|como va|como estas|como esta|como andas|todo bien)\b")),
    ("gracias", re.compile(r"^(?:gracias+|muchas gracias|mil gracias|thanks|thank you|vale gracias|ok gracias|listo gracias|perfecto|genial|excelente|buenisimo|chevere|bacano)\b")),
    ("despedida", re.compile(r"^(?:chao+|chau|adios|hasta luego|hasta pronto|nos vemos|bye|me voy|hasta manana)\b")),
    ("identidad", re.compile(r"\b(?:quien eres|quien sos|que eres|como te llamas|cual es tu nombre|eres un bot|eres una ia|eres humano|quien te creo|quien te hizo|que modelo eres)\b")),
    ("ayuda", re.compile(r"^(?:ayuda|help|ayudame|que puedes hacer|que haces|que sabes hacer|para que sirves|como funciona|como te uso|como se usa|que hace aegis|instrucciones|opciones)\b")),
    ("ok", re.compile(r"^(?:ok+|okey|okay|vale|dale|si|sip|no|nop|nada|jaja+|jeje+|jiji+|jojo+|xd+|lol|aja|mmm+|hmm+|uhm+|ah|oh|eh|a ver|probando|prueba|test|testing|\.+|\?+|!+)$")),
]
RESPUESTAS = {
    "saludo": "Hola. Este chat es para consultas de SOC: describe un comportamiento que viste (proceso, login, comando, conexión), pregunta por una técnica (por ejemplo T1110) o abre un incidente.",
    "gracias": "De nada.",
    "despedida": "Hasta luego.",
    "identidad": "Soy Curru, el asistente de AEGIS: busco técnicas de ATT&CK para el comportamiento que describes y explico incidentes. No es un chat para conversar.",
    "ayuda": "Puedes describirme algo que viste (por ejemplo «muchos logins fallidos desde una IP»), preguntarme por una técnica («¿qué es T1110?», «¿qué la mitiga?») o pedirme el análisis de un incidente desde su ficha.",
    "ok": "Describe lo que viste cuando quieras.",
    "referencia": "No sé a qué te refieres todavía. Dime el ID de una técnica (por ejemplo T1110) o cuéntame lo que viste.",
    "poco_texto": "Eso es muy corto para buscar. Dime un poco más: qué proceso, cuenta, IP, archivo o comando viste, y qué hizo.",
    "fuera_seguro": "Eso no es una consulta de SOC. Este chat solo responde sobre comportamientos de seguridad, técnicas de ATT&CK e incidentes: describe lo que viste, pregunta por una técnica (T1110) o abre un incidente.",
    "fuera_dudoso": "No logro relacionar eso con seguridad, así que no voy a inventar nada. Si es una observación de SOC, descríbela con un proceso, cuenta, IP, archivo o comando; si no lo es, este chat no la responde.",
}

# Evidencia POSITIVA de que no es de SOC (temas cotidianos inequivocos). Sin ella, «no entiendo que es» NO se afirma como fuera de tema: se dice que no se logra relacionar con seguridad.
FUERA_SEGURO = re.compile(r"\b(?:receta\w*|cocin\w*|comida|almuerz\w*|pizza|clima|lluvia|pronostico|futbol|mundial|deporte\w*|pelicula\w*|musica|cancion\w*|chiste\w*|poema\w*|cuento\w*|horoscopo|capital de|dinosaur\w*|bailar|baile|vacaciones|novia|novio|me duele|dormir|hambre|cumpleanos|navidad|traduce|traducir|que hora es|que dia es|cuanto es \d|cuantos dias|donde queda|quien gano|pon musica|chisme\w*|chistoso)\b")

def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower()); t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[¿¡]", " ", t)).strip()

def _tokens(t: str) -> list[str]: return re.findall(r"[a-z0-9_.\\/-]+", t)

def _cuenta(toks: list[str], exactas: set, prefijos: tuple) -> set:
    return {w for w in toks if w in exactas or (len(w) >= 5 and any(w.startswith(p) for p in prefijos))}

def senales(texto: str) -> dict:
    n = _norm(texto); toks = _tokens(n); utiles = [w for w in toks if w not in PARADA and len(w) > 1]
    pat = sum(bool(p.search(texto)) for p in PATRONES_TECNICOS) + bool(ID_TECNICA.search(texto))
    fuertes = _cuenta(toks, FUERTES_EXACTAS, FUERTES_PREFIJO) | {f for f in FRASES if f in n}
    debiles = _cuenta(toks, DEBILES_EXACTAS, DEBILES_PREFIJO) - fuertes
    return {"tokens": len(toks), "utiles": len(utiles), "patrones": pat, "fuertes": len(fuertes), "debiles": len(debiles), "norm": n}

CLITICO = re.compile(r"\b\w+(?:mela|melo|melas|melos|nosla|noslo)\b")                              # descríbemela, explícamelo
ANAFORA_CORTA = re.compile(r"\b(?:la|lo|eso|esa|ese|esto|esta|este)\b")

def _es_continuacion(n: str, s: dict, hay_contexto: bool) -> bool:
    """¿Habla del tema anterior? Con contexto: pide algo concreto (qué es / mitigaciones / grupos) o usa «…mela»; sin contexto: solo la forma «…mela» en una frase mínima.
    Una frase con «la cuenta del usuario» NO es una referencia: describe algo (por eso no basta con ver un artículo)."""
    if s["patrones"] or s["fuertes"] or s["tokens"] > 8: return False
    if not hay_contexto: return bool(CLITICO.search(n)) and s["tokens"] <= 3
    from . import relevancia
    return bool(CLITICO.search(n) or (relevancia.pregunta(n) - {"deteccion"}) or (s["tokens"] <= 4 and ANAFORA_CORTA.search(n)))

def clasificar(texto: str, tecnica_contexto: str | None = None) -> tuple[str, str]:
    """-> (tipo, subtipo). 'observacion' (subtipo 'alta' o 'dudosa') se busca; 'tecnica' pide contexto de un ID; lo demás se responde sin buscar.
    'alta' = hay patron tecnico o una señal fuerte. 'dudosa' = solo palabras ambiguas: se busca, pero la segunda capa exige un puntaje mayor."""
    s = senales(texto); n = s["norm"]
    ids = ID_TECNICA.findall(texto)
    if not ids and _es_continuacion(n, s, bool(tecnica_contexto)):                                            # «pero descríbemela», «y las mitigaciones», «qué grupos la usan»
        if tecnica_contexto: return "tecnica", tecnica_contexto
        return "charla", "referencia"
    if ids and s["utiles"] <= 6 and not any(p.search(texto) for p in PATRONES_TECNICOS[:3]): return "tecnica", ids[0].upper()
    if s["patrones"] or s["fuertes"]: return "observacion", "alta"
    charla = next((sub for sub, rx in CHARLA if rx.search(n)), None)
    if charla and (s["utiles"] <= 3 or s["debiles"] == 0): return "charla", charla
    if s["debiles"] >= 1 and s["utiles"] >= 2: return "observacion", "dudosa"
    if charla: return "charla", charla
    if s["tokens"] <= 2: return "poco_texto", ""            # una o dos palabras sin contenido: pedir detalle
    return "fuera_de_tema", ("seguro" if FUERA_SEGURO.search(n) else "dudoso")

def respuesta(tipo: str, sub: str = "") -> str:
    if tipo == "fuera_de_tema": return RESPUESTAS["fuera_seguro" if sub == "seguro" else "fuera_dudoso"]
    return RESPUESTAS.get(sub if tipo == "charla" else tipo, RESPUESTAS["fuera_dudoso"])


# Segunda capa (despues de buscar): puntaje minimo de la tecnica #1. Medido con embeddings reales (scripts/evaluar_puntaje_minimo.py, 168 consultas con señal fuerte, 80 con solo
# palabras ambiguas y 46 frases cotidianas engañosas): con 0.40 pasan ~90 % de las consultas dudosas reales y ~17 % de las cotidianas; el percentil 1 de las de señal fuerte es 0.356.
UMBRAL_DUDOSA = 0.40
UMBRAL_ALTA = 0.36
RECHAZO_DUDOSA = "No me queda claro que eso sea un evento de seguridad: las técnicas más cercanas no encajan bien. Si lo es, dame más detalle (qué hizo la cuenta, el proceso o el equipo, desde dónde y cuándo)."
AVISO_CONFIANZA_BAJA = "Ninguna técnica encaja con buena confianza: tómalas como pistas, no como respuesta."
