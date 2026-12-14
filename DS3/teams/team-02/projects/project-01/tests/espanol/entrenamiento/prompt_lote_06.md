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
T1055.004 | Asynchronous Procedure Call
T1020.001 | Traffic Duplication
T1647 | Plist File Modification
T1127.003 | JamPlus
T1546.009 | AppCert DLLs
T1114.003 | Email Forwarding Rule
T1074 | Data Staged
T1649 | Steal or Forge Authentication Certificates
T1098.005 | Device Registration
T1049 | System Network Connections Discovery
T1584 | Compromise Infrastructure
T1553.005 | Mark-of-the-Web Bypass
T1600.002 | Disable Crypto Hardware
T1542 | Pre-OS Boot
T1612 | Build Image on Host
T1055.002 | Portable Executable Injection
T1218.012 | Verclsid
T1586 | Compromise Accounts
T1569.001 | Launchctl
T1584.005 | Botnet
T1059.008 | Network Device CLI
T1552.003 | Shell History
T1559.003 | XPC Services
T1102 | Web Service
T1568.003 | DNS Calculation
T1218.005 | Mshta
T1547.015 | Login Items
T1608 | Stage Capabilities
T1608.005 | Link Target
T1104 | Multi-Stage Channels
T1657 | Financial Theft
T1480 | Execution Guardrails
T1619 | Cloud Storage Object Discovery
T1606.001 | Web Cookies
T1134.001 | Token Impersonation/Theft
T1567.001 | Exfiltration to Code Repository
T1021.007 | Cloud Services
T1205.001 | Port Knocking
T1027.012 | LNK Icon Smuggling
T1583.006 | Web Services
T1528 | Steal Application Access Token
T1598.002 | Spearphishing Attachment
T1098.001 | Additional Cloud Credentials
T1204 | User Execution
T1491.001 | Internal Defacement
T1564.002 | Hidden Users
T1134.003 | Make and Impersonate Token
T1552.006 | Group Policy Preferences
T1048.002 | Exfiltration Over Asymmetric Encrypted Non-C2 Protocol
T1087.004 | Cloud Account
T1683.002 | Audio-Visual Content
T1556.008 | Network Provider DLL
T1596.004 | CDNs
T1497.002 | User Activity Based Checks
T1496.004 | Cloud Service Hijacking
T1585.003 | Cloud Accounts
T1072 | Software Deployment Tools
T1134.004 | Parent PID Spoofing
T1591 | Gather Victim Org Information
