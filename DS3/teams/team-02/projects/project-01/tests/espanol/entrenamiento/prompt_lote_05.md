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
T1574.006 | Dynamic Linker Hijacking
T1136.001 | Local Account
T1681 | Search Threat Vendor Data
T1092 | Communication Through Removable Media
T1585.002 | Email Accounts
T1557.001 | Name Resolution Poisoning and SMB Relay
T1222 | File and Directory Permissions Modification
T1003.001 | LSASS Memory
T1176.002 | IDE Extensions
T1595 | Active Scanning
T1027.016 | Junk Code Insertion
T1548 | Abuse Elevation Control Mechanism
T1134.002 | Create Process with Token
T1547.004 | Winlogon Helper DLL
T1021.003 | Distributed Component Object Model
T1090.002 | External Proxy
T1056.003 | Web Portal Capture
T1598.004 | Spearphishing Voice
T1683.001 | Written Content
T1098.004 | SSH Authorized Keys
T1673 | Virtual Machine Discovery
T1590.006 | Network Security Appliances
T1546.012 | Image File Execution Options Injection
T1218.008 | Odbcconf
T1591.002 | Business Relationships
T1548.005 | Temporary Elevated Cloud Access
T1125 | Video Capture
T1055.013 | Process Doppelgänging
T1016 | System Network Configuration Discovery
T1578.003 | Delete Cloud Instance
T1593.003 | Code Repositories
T1574.005 | Executable Installer File Permissions Weakness
T1546.008 | Accessibility Features
T1496.002 | Bandwidth Hijacking
T1087 | Account Discovery
T1059 | Command and Scripting Interpreter
T1204.005 | Malicious Library
T1685.005 | Clear Windows Event Logs
T1136.002 | Domain Account
T1564.014 | Extended Attributes
T1589.003 | Employee Names
T1677 | Poisoned Pipeline Execution
T1482 | Domain Trust Discovery
T1558.001 | Golden Ticket
T1020 | Automated Exfiltration
T1592.004 | Client Configurations
T1036.002 | Right-to-Left Override
T1588.001 | Malware
T1027.017 | SVG Smuggling
T1542.002 | Component Firmware
T1070 | Indicator Removal
T1048.001 | Exfiltration Over Symmetric Encrypted Non-C2 Protocol
T1137.001 | Office Template Macros
T1583.003 | Virtual Private Server
T1213.001 | Confluence
T1550.003 | Pass the Ticket
T1609 | Container Administration Command
T1083 | File and Directory Discovery
T1036.004 | Masquerade Task or Service
