Eres un analista SOC senior en Colombia. Voy a darte una lista de 60 técnicas de MITRE ATT&CK. Para CADA técnica escribe 2 alertas de seguridad realistas EN ESPAÑOL, como las que mostraría un SIEM/EDR (Wazuh, Elastic, Defender, Sigma) cuando alguien ejecuta esa técnica. Total: 120 alertas.

Para cada técnica genera:
- una alerta "corta": solo un título de regla/alerta, 4 a 12 palabras (ej.: "Ejecución sospechosa de PowerShell con parámetros codificados desde un adjunto").
- una alerta "larga": 2 a 4 oraciones, con detalles concretos de telemetría: nombre del host (inventa nombres creíbles como SRV-FIN-02, PC-VENTAS-14), usuario, proceso padre e hijo, línea de comandos o ruta, IP o dominio, hora, etc.

REGLAS ESTRICTAS (si las rompes, la alerta no sirve):
1. NUNCA escribas el nombre de la técnica, su ID (T1059, etc.), ni el nombre de la táctica (persistencia, movimiento lateral, etc.) dentro del texto de la alerta. La alerta debe describir lo OBSERVADO, no la etiqueta.
2. No copies ni parafrasees la descripción oficial de MITRE. Describe lo que vería un analista en logs, con herramientas y comandos reales cuando aplique.
3. Varía: sistemas (Windows, Linux, macOS, nube/AWS/Azure/Okta/GitHub, contenedores, redes), nivel técnico y estilo de redacción. Que no todas empiecen igual ni usen la misma plantilla.
4. Incluye en unas 20 de las 120 alertas un poco de ruido realista: una herramienta legítima que también pudo ser usada por un administrador, o datos incompletos. Sigue siendo una alerta de esa técnica.
5. Todo inventado: no uses nombres de empresas reales, personas reales ni IPs públicas reales (usa rangos privados o de documentación 203.0.113.x).
6. No generes contenido que sirva para atacar (nada de payloads funcionales ni cadenas de explotación completas): solo lo que se ve en una alerta defensiva.

FORMATO DE SALIDA: SOLO un arreglo JSON válido, sin texto antes ni después, sin markdown. Cada elemento:
{"tecnica": "T1059.001", "tipo": "corta" | "larga", "alerta": "texto en español"}
El campo "tecnica" debe ser exactamente el ID de la lista que te di. Deben salir 2 elementos por técnica (uno "corta" y uno "larga").

LISTA DE TÉCNICAS (ID | nombre):
T1001.002 | Steganography
T1003.004 | LSA Secrets
T1021.005 | VNC
T1027 | Obfuscated Files or Information
T1027.003 | Steganography
T1036.012 | Browser Fingerprint
T1037.005 | Startup Items
T1055.008 | Ptrace System Calls
T1059.005 | Visual Basic
T1078 | Valid Accounts
T1078.002 | Domain Accounts
T1090 | Proxy
T1090.003 | Multi-hop Proxy
T1110.002 | Password Cracking
T1110.004 | Credential Stuffing
T1137.005 | Outlook Rules
T1140 | Deobfuscate/Decode Files or Information
T1187 | Forced Authentication
T1197 | BITS Jobs
T1203 | Exploitation for Client Execution
T1213 | Data from Information Repositories
T1218.013 | Mavinject
T1219 | Remote Access Tools
T1219.001 | IDE Tunneling
T1220 | XSL Script Processing
T1480.001 | Environmental Keying
T1490 | Inhibit System Recovery
T1499.001 | OS Exhaustion Flood
T1518 | Software Discovery
T1526 | Cloud Service Discovery
T1542.003 | Bootkit
T1543.004 | Launch Daemon
T1546.003 | Windows Management Instrumentation Event Subscription
T1546.007 | Netsh Helper DLL
T1547.005 | Security Support Provider
T1548.001 | Setuid and Setgid
T1548.003 | Sudo and Sudo Caching
T1548.006 | TCC Manipulation
T1552.007 | Container API
T1553.001 | Gatekeeper Bypass
T1553.003 | SIP and Trust Provider Hijacking
T1554 | Compromise Host Software Binary
T1556 | Modify Authentication Process
T1559 | Inter-Process Communication
T1563.002 | RDP Hijacking
T1565.002 | Transmitted Data Manipulation
T1572 | Protocol Tunneling
T1574 | Hijack Execution Flow
T1578 | Modify Cloud Compute Infrastructure
T1583.007 | Serverless
T1584.002 | DNS Server
T1587 | Develop Capabilities
T1588.007 | Artificial Intelligence
T1589.002 | Email Addresses
T1591.004 | Identify Roles
T1593.002 | Search Engines
T1602 | Data from Configuration Repository
T1608.001 | Upload Malware
T1674 | Input Injection
T1685.002 | Disable or Modify Cloud Log
