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
T1578.002 | Create Cloud Instance
T1555.006 | Cloud Secrets Management Stores
T1003.008 | /etc/passwd and /etc/shadow
T1569 | System Services
T1059.003 | Windows Command Shell
T1055.009 | Proc Memory
T1601.001 | Patch System Image
T1558.002 | Silver Ticket
T1070.009 | Clear Persistence
T1059.012 | Hypervisor CLI
T1555.004 | Windows Credential Manager
T1036.010 | Masquerade Account Name
T1200 | Hardware Additions
T1219.002 | Remote Desktop Software
T1505 | Server Software Component
T1485 | Data Destruction
T1132.002 | Non-Standard Encoding
T1556.001 | Domain Controller Authentication
T1537 | Transfer Data to Cloud Account
T1027.006 | HTML Smuggling
T1556.005 | Reversible Encryption
T1070.004 | File Deletion
T1189 | Drive-by Compromise
T1498 | Network Denial of Service
T1651 | Cloud Administration Command
T1546.016 | Installer Packages
T1595.001 | Scanning IP Blocks
T1221 | Template Injection
T1037.004 | RC Scripts
T1134 | Access Token Manipulation
T1111 | Multi-Factor Authentication Interception
T1584.007 | Serverless
T1564.005 | Hidden File System
T1543.002 | Systemd Service
T1668 | Exclusive Control
T1136 | Create Account
T1547.013 | XDG Autostart Entries
T1584.004 | Server
T1204.004 | Malicious Copy and Paste
T1018 | Remote System Discovery
T1046 | Network Service Discovery
T1590.001 | Domain Properties
T1538 | Cloud Service Dashboard
T1055.005 | Thread Local Storage
T1622 | Debugger Evasion
T1547.007 | Re-opened Applications
T1608.006 | SEO Poisoning
T1052 | Exfiltration Over Physical Medium
T1105 | Ingress Tool Transfer
T1216.002 | SyncAppvPublishingServer
T1098.002 | Additional Email Delegate Permissions
T1588.003 | Code Signing Certificates
T1648 | Serverless Execution
T1027.018 | Invisible Unicode
T1653 | Power Settings
T1027.007 | Dynamic API Resolution
T1021.001 | Remote Desktop Protocol
T1037.001 | Logon Script (Windows)
T1055.015 | ListPlanting
