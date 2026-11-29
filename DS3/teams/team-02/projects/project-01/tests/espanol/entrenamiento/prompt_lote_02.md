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
T1069.003 | Cloud Groups
T1574.011 | Services Registry Permissions Weakness
T1596.001 | DNS/Passive DNS
T1499.003 | Application Exhaustion Flood
T1195.001 | Compromise Software Dependencies and Development Tools
T1588.004 | Digital Certificates
T1583.002 | DNS Server
T1561 | Disk Wipe
T1071.004 | DNS
T1552.005 | Cloud Instance Metadata API
T1615 | Group Policy Discovery
T1025 | Data from Removable Media
T1074.001 | Local Data Staging
T1036.005 | Match Legitimate Resource Name or Location
T1587.003 | Digital Certificates
T1565.001 | Stored Data Manipulation
T1114.001 | Local Email Collection
T1600 | Weaken Encryption
T1606.002 | SAML Tokens
T1036.008 | Masquerade File Type
T1587.001 | Malware
T1652 | Device Driver Discovery
T1087.002 | Domain Account
T1564 | Hide Artifacts
T1559.002 | Dynamic Data Exchange
T1204.002 | Malicious File
T1591.003 | Identify Business Tempo
T1685.004 | Disable or Modify Linux Audit System Log
T1071.005 | Publish/Subscribe Protocols
T1592.001 | Hardware
T1080 | Taint Shared Content
T1484.002 | Trust Modification
T1213.006 | Databases
T1573.001 | Symmetric Cryptography
T1087.001 | Local Account
T1586.001 | Social Media Accounts
T1176.001 | Browser Extensions
T1542.005 | TFTP Boot
T1686.003 | Windows Host Firewall
T1543.003 | Windows Service
T1568.001 | Fast Flux DNS
T1497.001 | System Checks
T1053.003 | Cron
T1069.002 | Domain Groups
T1566.002 | Spearphishing Link
T1499.004 | Application or System Exploitation
T1137 | Office Application Startup
T1218.004 | InstallUtil
T1598.003 | Spearphishing Link
T1021.004 | SSH
T1098.003 | Additional Cloud Roles
T1547.012 | Print Processors
T1566.001 | Spearphishing Attachment
T1027.008 | Stripped Payloads
T1559.001 | Component Object Model
T1574.001 | DLL
T1119 | Automated Collection
T1689 | Downgrade Attack
T1115 | Clipboard Data
