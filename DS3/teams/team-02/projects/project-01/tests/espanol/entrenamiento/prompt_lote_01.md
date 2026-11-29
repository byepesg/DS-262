Eres un analista SOC senior en Colombia. Voy a darte 59 técnicas de MITRE ATT&CK. Para CADA una escribe 2 consultas EN ESPAÑOL, tal como las escribiría un operador de SOC en una herramienta de búsqueda cuando describe con sus palabras QUÉ COMPORTAMIENTO observó o sospecha. Total: 118 consultas.

Para cada técnica:
- "breve": UNA frase de 8 a 20 palabras, informal, centrada en lo que hizo el proceso, usuario, host o cuenta (ej.: "un proceso hijo de Word lanzó PowerShell con algo en base64 y luego salió a internet").
- "detallada": 2 a 3 oraciones en lenguaje natural que cuentan la secuencia de lo observado: qué se ejecutó, desde dónde, qué cambió y qué tiene de raro. Puede mencionar herramientas, comandos o rutas cuando sea natural, pero NO es un volcado de logs: nada de listas de campos, hashes ni tablas.

REGLAS ESTRICTAS (si las rompes, la consulta no sirve):
1. NUNCA escribas el nombre de la técnica, su ID (T1059, etc.) ni el nombre de la táctica dentro de la consulta. Describe lo observado, no la etiqueta.
2. No copies ni parafrasees la descripción oficial de MITRE. Escribe como habla un analista: directo, a veces incompleto o con dudas ("creo que", "no estoy seguro si").
3. Varía sistemas (Windows, Linux, macOS, nube, contenedores, red, identidad), nivel técnico y estilo; no uses una plantilla repetida.
4. En unas 20 de las 120 consultas deja la descripción algo ambigua o con ruido (podría ser un administrador), sin dejar de corresponder a esa técnica.
5. Todo inventado: sin nombres de empresas ni personas reales, ni IPs públicas reales (usa rangos privados o 203.0.113.x).
6. Nada de payloads funcionales ni pasos para atacar: solo lo que un analista defensivo ve y cuenta.

FORMATO DE SALIDA: SOLO un arreglo JSON válido, sin texto antes ni después ni markdown. Cada elemento:
{"tecnica": "T1059.001", "tipo": "breve" | "detallada", "consulta": "texto en español"}
El campo "tecnica" debe ser exactamente el ID de la lista. Deben salir 2 elementos por técnica (uno "breve" y uno "detallada").

LISTA DE TÉCNICAS (ID | nombre):
T1055.011 | Extra Window Memory Injection
T1205.002 | Socket Filters
T1560.001 | Archive via Utility
T1047 | Windows Management Instrumentation
T1687 | Exploitation for Defense Impairment
T1113 | Screen Capture
T1027.011 | Fileless Storage
T1037 | Boot or Logon Initialization Scripts
T1557 | Adversary-in-the-Middle
T1033 | System Owner/User Discovery
T1218.011 | Rundll32
T1613 | Container and Resource Discovery
T1132.001 | Standard Encoding
T1027.009 | Embedded Payloads
T1556.003 | Pluggable Authentication Modules
T1578.004 | Revert Cloud Instance
T1592 | Gather Victim Host Information
T1056.001 | Keylogging
T1564.012 | File/Path Exclusions
T1222.002 | Linux and Mac Permissions
T1110.001 | Password Guessing
T1216.001 | PubPrn
T1597.002 | Purchase Technical Data
T1003 | OS Credential Dumping
T1129 | Shared Modules
T1561.002 | Disk Structure Wipe
T1498.001 | Direct Network Flood
T1574.007 | Path Interception by PATH Environment Variable
T1006 | Direct Volume Access
T1666 | Modify Cloud Resource Hierarchy
T1564.008 | Email Hiding Rules
T1491.002 | External Defacement
T1027.013 | Encrypted/Encoded File
T1590.005 | IP Addresses
T1014 | Rootkit
T1546.013 | PowerShell Profile
T1059.007 | JavaScript
T1685.003 | Modify or Spoof Tool UI
T1590.002 | DNS
T1485.001 | Lifecycle-Triggered Deletion
T1123 | Audio Capture
T1543 | Create or Modify System Process
T1133 | External Remote Services
T1546.006 | LC_LOAD_DYLIB Addition
T1539 | Steal Web Session Cookie
T1053.007 | Container Orchestration Job
T1568.002 | Domain Generation Algorithms
T1036.007 | Double File Extension
T1496.003 | SMS Pumping
T1016.001 | Internet Connection Discovery
T1685.001 | Disable or Modify Windows Event Log
T1682 | Query Public AI Services
T1560.003 | Archive via Custom Method
T1584.008 | Network Devices
T1583.008 | Malvertising
T1114 | Email Collection
T1596.002 | WHOIS
T1542.001 | System Firmware
T1594 | Search Victim-Owned Websites
