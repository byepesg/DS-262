Eres un analista SOC senior en Colombia. Voy a darte 55 técnicas de MITRE ATT&CK. Para CADA una escribe 2 consultas EN ESPAÑOL, tal como las escribiría un operador de SOC en una herramienta de búsqueda cuando describe con sus palabras QUÉ COMPORTAMIENTO observó o sospecha. Total: 110 consultas.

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
T1665 | Hide Infrastructure
T1484 | Domain or Tenant Policy Modification
T1596.005 | Scan Databases
T1564.001 | Hidden Files and Directories
T1578.001 | Create Snapshot
T1591.001 | Determine Physical Locations
T1003.003 | NTDS
T1686.001 | Cloud Firewall
T1602.001 | SNMP (MIB Dump)
T1686 | Disable or Modify System Firewall
T1204.001 | Malicious Link
T1550.001 | Application Access Token
T1547.008 | LSASS Driver
T1569.002 | Service Execution
T1078.004 | Cloud Accounts
T1008 | Fallback Channels
T1680 | Local Storage Discovery
T1564.004 | NTFS File Attributes
T1558.003 | Kerberoasting
T1003.006 | DCSync
T1124 | System Time Discovery
T1053.002 | At
T1055.001 | Dynamic-link Library Injection
T1588.005 | Exploits
T1546.017 | Udev Rules
T1495 | Firmware Corruption
T1566.003 | Spearphishing via Service
T1090.001 | Internal Proxy
T1216 | System Script Proxy Execution
T1001.001 | Junk Data
T1598.001 | Spearphishing Service
T1505.006 | vSphere Installation Bundles
T1584.001 | Domains
T1505.001 | SQL Stored Procedures
T1556.004 | Network Device Authentication
T1048.003 | Exfiltration Over Unencrypted Non-C2 Protocol
T1027.015 | Compression
T1574.004 | Dylib Hijacking
T1601.002 | Downgrade System Image
T1684.002 | Email Spoofing
T1078.003 | Local Accounts
T1669 | Wi-Fi Networks
T1211 | Exploitation for Stealth
T1127 | Trusted Developer Utilities Proxy Execution
T1529 | System Shutdown/Reboot
T1218.014 | MMC
T1564.010 | Process Argument Spoofing
T1696 | Anti-Automation Evasion
T1697 | Steal Application Specific Passwords
T1699 | Direct Prompt Injection
T1608.007 | AI Result Poisoning
T1696.001 | Automate CAPTCHA Completion
T1696.002 | Avoid CAPTCHA
T1685.007 | Impair Autonomous Defenses
T1700 | AI-Enabled Exfiltration
