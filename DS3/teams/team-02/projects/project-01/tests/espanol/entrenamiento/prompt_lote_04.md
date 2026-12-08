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
T1205 | Traffic Signaling
T1021.008 | Direct Cloud VM Connections
T1218 | System Binary Proxy Execution
T1070.006 | Timestomp
T1557.004 | Evil Twin
T1620 | Reflective Code Loading
T1016.002 | Wi-Fi Discovery
T1564.011 | Ignore Process Interrupts
T1611 | Escape to Host
T1518.002 | Backup Software Discovery
T1547.009 | Shortcut Modification
T1010 | Application Window Discovery
T1569.003 | Systemctl
T1087.003 | Email Account
T1497.003 | Time Based Checks
T1218.003 | CMSTP
T1563.001 | SSH Hijacking
T1021.002 | SMB/Windows Admin Shares
T1525 | Implant Internal Image
T1218.002 | Control Panel
T1599.001 | Network Address Translation Traversal
T1608.002 | Upload Tool
T1036.011 | Overwrite Process Arguments
T1550 | Use Alternate Authentication Material
T1597.001 | Threat Intel Vendors
T1011 | Exfiltration Over Other Network Medium
T1602.002 | Network Device Configuration Dump
T1589 | Gather Victim Identity Information
T1560 | Archive Collected Data
T1021 | Remote Services
T1071.003 | Mail Protocols
T1556.007 | Hybrid Identity
T1595.002 | Vulnerability Scanning
T1596 | Search Open Technical Databases
T1218.015 | Electron Applications
T1207 | Rogue Domain Controller
T1553.006 | Code Signing Policy Modification
T1610 | Deploy Container
T1112 | Modify Registry
T1580 | Cloud Infrastructure Discovery
T1555.003 | Credentials from Web Browsers
T1574.008 | Path Interception by Search Order Hijacking
T1491 | Defacement
T1535 | Unused/Unsupported Cloud Regions
T1557.003 | DHCP Spoofing
T1563 | Remote Service Session Hijacking
T1564.013 | Bind Mounts
T1027.001 | Binary Padding
T1505.003 | Web Shell
T1484.001 | Group Policy Modification
T1685.006 | Clear Linux or Mac System Logs
T1217 | Browser Information Discovery
T1552.004 | Private Keys
T1583.004 | Server
T1021.006 | Windows Remote Management
T1011.001 | Exfiltration Over Bluetooth
T1078.001 | Default Accounts
T1547.003 | Time Providers
T1546.005 | Trap
