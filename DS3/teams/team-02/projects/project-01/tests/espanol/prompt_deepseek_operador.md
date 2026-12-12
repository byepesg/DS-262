Eres un analista SOC senior en Colombia. Voy a darte 60 técnicas de MITRE ATT&CK. Para CADA una escribe 2 consultas EN ESPAÑOL, tal como las escribiría un operador de SOC en una herramienta de búsqueda cuando describe con sus palabras QUÉ COMPORTAMIENTO observó o sospecha. Total: 120 consultas.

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
T1003.002 | Security Account Manager
T1003.005 | Cached Domain Credentials
T1005 | Data from Local System
T1027.002 | Software Packing
T1027.010 | Command Obfuscation
T1029 | Scheduled Transfer
T1030 | Data Transfer Size Limits
T1036.006 | Space after Filename
T1039 | Data from Network Shared Drive
T1041 | Exfiltration Over C2 Channel
T1053.005 | Scheduled Task
T1056.002 | GUI Input Capture
T1056.004 | Credential API Hooking
T1057 | Process Discovery
T1059.009 | Cloud API
T1069 | Permission Groups Discovery
T1070.007 | Clear Network Connection History and Configurations
T1071.001 | Web Protocols
T1102.001 | Dead Drop Resolver
T1110.003 | Password Spraying
T1137.002 | Office Test
T1137.006 | Add-ins
T1185 | Browser Session Hijacking
T1195.002 | Compromise Software Supply Chain
T1204.003 | Malicious Image
T1213.002 | Sharepoint
T1213.003 | Code Repositories
T1213.005 | Messaging Applications
T1480.002 | Mutual Exclusion
T1489 | Service Stop
T1497 | Virtualization/Sandbox Evasion
T1499 | Endpoint Denial of Service
T1543.001 | Launch Agent
T1546.001 | Change Default File Association
T1546.004 | Unix Shell Configuration Modification
T1547 | Boot or Logon Autostart Execution
T1547.014 | Active Setup
T1548.002 | Bypass User Account Control
T1550.002 | Pass the Hash
T1552.001 | Credentials In Files
T1553.002 | Code Signing
T1555.001 | Keychain
T1555.002 | Securityd Memory
T1558.005 | Ccache Files
T1561.001 | Disk Content Wipe
T1567.004 | Exfiltration Over Webhook
T1568 | Dynamic Resolution
T1574.009 | Path Interception by Unquoted Path
T1574.012 | COR_PROFILER
T1574.013 | KernelCallbackTable
T1583 | Acquire Infrastructure
T1587.002 | Code Signing Certificates
T1588.006 | Vulnerabilities
T1596.003 | Digital Certificates
T1650 | Acquire Access
T1654 | Log Enumeration
T1671 | Cloud Application Integration
T1679 | Selective Exclusion
T1690 | Prevent Command History Logging
T1698 | Indirect Prompt Injection
