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
T1606 | Forge Web Credentials
T1621 | Multi-Factor Authentication Request Generation
T1552.008 | Chat Messages
T1059.001 | PowerShell
T1055.014 | VDSO Hijacking
T1071.002 | File Transfer Protocols
T1212 | Exploitation for Credential Access
T1546.014 | Emond
T1102.003 | One-Way Communication
T1590 | Gather Victim Network Information
T1210 | Exploitation of Remote Services
T1534 | Internal Spearphishing
T1574.010 | Services File Permissions Weakness
T1547.001 | Registry Run Keys / Startup Folder
T1199 | Trusted Relationship
T1136.003 | Cloud Account
T1069.001 | Local Groups
T1593 | Search Open Websites/Domains
T1098 | Account Manipulation
T1048 | Exfiltration Over Alternative Protocol
T1547.006 | Kernel Modules and Extensions
T1678 | Delay Execution
T1686.002 | Network Device Firewall
T1588.002 | Tool
T1052.001 | Exfiltration over USB
T1597 | Search Closed Sources
T1053.006 | Systemd Timers
T1566 | Phishing
T1542.004 | ROMMONkit
T1218.001 | Compiled HTML File
T1496.001 | Compute Hijacking
T1070.005 | Network Share Connection Removal
T1110 | Brute Force
T1059.004 | Unix Shell
T1137.003 | Outlook Forms
T1219.003 | Remote Access Hardware
T1565 | Data Manipulation
T1001 | Data Obfuscation
T1584.006 | Web Services
T1601 | Modify System Image
T1059.011 | Lua
T1027.005 | Indicator Removal from Tools
T1543.005 | Container Service
T1571 | Non-Standard Port
T1585.001 | Social Media Accounts
T1055.012 | Process Hollowing
T1068 | Exploitation for Privilege Escalation
T1564.009 | Resource Forking
T1531 | Account Access Removal
T1556.006 | Multi-Factor Authentication
T1114.002 | Remote Email Collection
T1505.004 | IIS Components
T1036.001 | Invalid Code Signature
T1683 | Generate Content
T1564.006 | Run Virtual Instance
T1027.014 | Polymorphic Code
T1201 | Password Policy Discovery
T1546 | Event Triggered Execution
T1134.005 | SID-History Injection
