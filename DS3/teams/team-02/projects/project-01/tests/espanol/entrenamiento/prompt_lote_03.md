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
T1003.007 | Proc Filesystem
T1583.005 | Botnet
T1555.005 | Password Managers
T1675 | ESXi Administration Command
T1608.004 | Drive-by Target
T1007 | System Service Discovery
T1040 | Network Sniffing
T1530 | Data from Cloud Storage
T1565.003 | Runtime Data Manipulation
T1552.002 | Credentials in Registry
T1135 | Network Share Discovery
T1120 | Peripheral Device Discovery
T1036.009 | Break Process Trees
T1590.004 | Network Topology
T1222.001 | Windows Permissions
T1505.002 | Transport Agent
T1082 | System Information Discovery
T1071 | Application Layer Protocol
T1574.014 | AppDomainManager
T1074.002 | Remote Data Staging
T1098.006 | Additional Container Cluster Roles
T1053 | Scheduled Task/Job
T1218.007 | Msiexec
T1590.003 | Network Trust Dependencies
T1498.002 | Reflection Amplification
T1556.002 | Password Filter DLL
T1505.005 | Terminal Services DLL
T1059.002 | AppleScript
T1176 | Software Extensions
T1499.002 | Service Exhaustion Flood
T1195.003 | Compromise Hardware Supply Chain
T1106 | Native API
T1558.004 | AS-REP Roasting
T1584.003 | Virtual Private Server
T1059.010 | AutoHotKey & AutoIT
T1600.001 | Reduce Key Space
T1070.003 | Clear Command History
T1202 | Indirect Command Execution
T1091 | Replication Through Removable Media
T1586.003 | Cloud Accounts
T1586.002 | Email Accounts
T1098.007 | Additional Local or Domain Groups
T1195 | Supply Chain Compromise
T1190 | Exploit Public-Facing Application
T1558 | Steal or Forge Kerberos Tickets
T1555 | Credentials from Password Stores
T1567 | Exfiltration Over Web Service
T1583.001 | Domains
T1560.002 | Archive via Library
T1055.003 | Thread Execution Hijacking
T1684 | Social Engineering
T1036 | Masquerading
T1546.011 | Application Shimming
T1552 | Unsecured Credentials
T1547.010 | Port Monitors
T1070.008 | Clear Mailbox Data
T1037.002 | Login Hook
T1659 | Content Injection
T1055 | Process Injection
