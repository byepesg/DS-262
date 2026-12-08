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
T1599 | Network Boundary Bridging
T1486 | Data Encrypted for Impact
T1553 | Subvert Trust Controls
T1548.004 | Elevated Execution with Prompt
T1592.003 | Firmware
T1573 | Encrypted Channel
T1547.002 | Authentication Package
T1218.010 | Regsvr32
T1567.003 | Exfiltration to Text Storage Sites
T1592.002 | Software
T1056 | Input Capture
T1566.004 | Spearphishing Voice
T1587.004 | Exploits
T1685 | Disable or Modify Tools
T1593.001 | Social Media
T1213.004 | Customer Relationship Management Software
T1546.015 | Component Object Model Hijacking
T1589.001 | Credentials
T1036.003 | Rename Legitimate Utilities
T1102.002 | Bidirectional Communication
T1595.003 | Wordlist Scanning
T1667 | Email Bombing
T1137.004 | Outlook Home Page
T1573.002 | Asymmetric Cryptography
T1567.002 | Exfiltration to Cloud Storage
T1570 | Lateral Tool Transfer
T1608.003 | Install Digital Certificate
T1614.001 | System Language Discovery
T1095 | Non-Application Layer Protocol
T1059.013 | Container CLI/API
T1001.003 | Protocol or Service Impersonation
T1012 | Query Registry
T1550.004 | Web Session Cookie
T1218.009 | Regsvcs/Regasm
T1546.018 | Python Startup Hooks
T1553.004 | Install Root Certificate
T1037.003 | Network Logon Script
T1027.004 | Compile After Delivery
T1688 | Safe Mode Boot
T1614 | System Location Discovery
T1564.007 | VBA Stomping
T1127.001 | MSBuild
T1578.005 | Modify Cloud Compute Configurations
T1090.004 | Domain Fronting
T1557.002 | ARP Cache Poisoning
T1518.001 | Security Software Discovery
T1564.003 | Hidden Window
T1127.002 | ClickOnce
T1059.006 | Python
T1070.010 | Relocate Malware
T1132 | Data Encoding
T1546.010 | AppInit DLLs
T1598 | Phishing for Information
T1496 | Resource Hijacking
T1684.001 | Impersonation
T1585 | Establish Accounts
T1588 | Obtain Capabilities
T1546.002 | Screensaver
T1556.009 | Conditional Access Policies
