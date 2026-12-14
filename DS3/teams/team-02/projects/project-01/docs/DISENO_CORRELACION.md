# Diseño: correlación de hallazgos de Wazuh y patrones de MITRE

Borrador para decidir con Miguel, 2026-11-27. Lo que ya se verificó está marcado; lo que no, también. Objetivo del documento: **acotar el alcance** antes de construir, no sumar funciones.

## 1. Qué es AEGIS después de este diseño (una frase)
AEGIS toma los hallazgos de Wazuh 5.0, los agrupa por entidad (equipo, usuario, IP), mide cuánta actividad sospechosa se acumula, y **compara lo observado con patrones reales de intrusión de MITRE ATT&CK** para decir, solo cuando hay evidencia suficiente, «esto se parece a lo que hace tal grupo o campaña, y por esto».

Qué **no** es: un detector que reemplaza a Wazuh, un atribuidor de ataques, ni un sistema que decide por sí solo. Produce **hipótesis con evidencia** y puede **abstenerse**.

## 2. Qué información llega
Verificada con 8 findings reales del laboratorio (`tests/findings_wazuh5_reales.json`, índice `wazuh-findings-v5-*`):

| Dato | Campo | Estado |
|---|---|---|
| Cuándo pasó / cuándo se procesó | `event.start` / `@timestamp` | verificado |
| Regla y severidad | `wazuh.rule.id`, `wazuh.rule.title`, `wazuh.rule.level` (etiqueta: informational, low, medium, high, critical) | verificado |
| Técnica y táctica MITRE | `wazuh.rule.mitre.technique.id`, `wazuh.rule.mitre.tactic.id` (listas) | verificado |
| Fuente de logs | `wazuh.integration.name` | verificado |
| Quién y desde dónde | `source.ip`, `user.name`, `event.action` | verificado |
| Equipo | `wazuh.agent.name` | **sin verificar** (lo usa `risk_score.py` del laboratorio; no está en esos 8 documentos) |
| Resultado, usuario destino | `event.outcome`, `user.target.name` | **sin verificar** |
| Evento original | `event.index` + `event.doc_id` apuntan al evento en `wazuh-events-v5-*` | verificado que existen los campos; **no se sabe qué trae el evento** (proceso, línea de comandos…) |

Limitaciones que condicionan todo lo demás:
- Un finding **no trae causa** («viene de tal evento»). No hay proceso padre ni sesión en el finding.
- Solo tiene técnica si la regla la declara. Sin técnica, un hallazgo aporta severidad pero no patrón.
- En 5.0 no existe `alerts.json`; la lectura es por el indexer.

## 3. Qué se puede hacer con eso (y qué no)
| Capacidad | Posible con lo que llega | Observación |
|---|---|---|
| Agrupar hallazgos por entidad y ventana de tiempo | Sí | Claves: agente, usuario, IP. |
| Riesgo acumulado explicable | Sí | Nivel, repetición con saturación y decaimiento. Base: `risk_score.py` del laboratorio. |
| Comparar el conjunto de técnicas con grupos y campañas de MITRE | Sí | Es el aporte central (sección 4). |
| Contexto del grafo (actores, mitigaciones) | Sí | Ya existe. |
| Detección de cadenas con causalidad real | **No, salvo enriquecimiento** | Requeriría los eventos originales; ver decisión D2. |
| Atribuir a un grupo | **No** | Muchos grupos comparten técnicas; solo se puede decir «consistente con». |

## 4. Patrones de MITRE: de dónde salen y cómo se usan
Datos que ya tenemos (ATT&CK 20.1, `data/raw/`): 178 grupos (mediana de 19 técnicas, máximo 130), **57 campañas** (mediana 18, máximo 71; 26 atribuidas a un grupo), 842 programas (malware y herramientas) con 11 608 relaciones «usa técnica», 706 estrategias de detección con 1 773 analíticas. Además, informes de CTI con técnicas anotadas por humanos (TRAM, AnnoCTR, CTI-HAL) que ya usamos para el buscador.

Tres tipos de patrón, de más a menos sólido:

**P1. Cobertura ponderada de un perfil (grupo o campaña).** Se construye el conjunto observado `S` de técnicas de una entidad en la ventana. Cada técnica pesa por su especificidad `idf(t) = log(N / (1 + df(t)))`, con `df` = cuántos perfiles la usan: T1059 o T1082 aparecen en casi todos y pesan poco; una técnica rara pesa mucho. Para cada perfil `g`, `cobertura(g) = Σ idf(t) para t en S∩U_g / Σ idf(t) para t en S`, es decir, **qué parte de lo observado explica ese perfil**.
*Control de azar:* se compara contra conjuntos aleatorios del mismo tamaño y de la misma frecuencia de técnicas (permutación, 2 000 sorteos) para obtener un p-valor, con **corrección por comparaciones múltiples** (hay ≈235 perfiles). Esto evita que un conjunto de técnicas comunes «coincida» con todo.

**P2. Co-ocurrencia inusual.** Con los informes de CTI: `PMI(a,b) = log P(a,b) / (P(a)·P(b))`, suavizado. Marca pares de técnicas que aparecen juntas en intrusiones reales mucho más de lo esperado. Es una señal complementaria, más débil, y depende del tamaño de los informes anotados.

**P3. Secuencia plausible.** El orden entre etapas (táctica) y las transiciones observadas en informes. El orden de tácticas de MITRE **no** es una cadena estricta (se saltan etapas y se repiten), así que solo entra como señal débil. Es lo último en el plan.

## 5. Cuándo informar y cuándo callar
Dos ejes **separados**, sin fusionarlos en un número mágico:
- **Actividad** (qué tanto se acumula): puntaje de riesgo explicable, 0 a 100.
- **Patrón** (qué tanto se parece a MITRE): cobertura, p-valor corregido y perfiles principales.

Reglas de aviso:
- Se informa un patrón solo si hay **≥ 3 técnicas distintas**, **≥ 2 tácticas distintas**, p-valor corregido < 0,01 y las técnicas rastreadas no son todas de las «comunes».
- Si no se cumple, el resultado válido es **«sin patrón claro»**; no se muestra ningún grupo.
- El texto siempre dice «consistente con» y **«el uso de técnicas en ATT&CK no es atribución»**, y muestra la evidencia (qué técnicas coinciden y cuáles no).
- El modelo de lenguaje solo **redacta** la explicación; no decide nada. Si no está disponible, la plantilla automática dice lo mismo.

## 6. Alcance: qué entra y qué no
| Prioridad | Entra | Razón |
|---|---|---|
| **P0** | Front rediseñado (bandeja de incidentes, detalle, chat contextual); adaptador de Wazuh 5.0 (hecho); agrupación por entidad; riesgo acumulado explicable | Es el producto visible y lo que ya se puede sostener con datos reales. |
| **P1** | Patrón P1 (cobertura de grupos y campañas) con control de azar y evaluación | Es el aporte original y se puede evaluar bien. |
| **P2** | Grafo dirigido de hipótesis con aristas tipadas; patrón P2 (co-ocurrencia); Union-Find para incidentes | Suma al DS y al análisis, pero depende de heurísticas y de enriquecimiento. |
| **P3** | Patrón P3 (secuencias); enriquecimiento con los eventos originales; modelos de lenguaje para resumir | Solo si sobra tiempo. |
| **Fuera** | Atribución, respuesta automática, memoria con LLM, entrenamiento de modelos nuevos | Fuera de alcance y de riesgo. |

Calendario (hoy 27 nov; el plan cierra ≈ 9 dic, 12 días): front con ciclo de capturas 3 días; ingesta, entidades y riesgo 2; patrón P1 y su evaluación 3; P2 2 (opcional); informe, Model Card, pruebas de seguridad y demo 2. Si hay retraso, **P2 se corta primero**.

## 7. Cómo se evalúa (honestamente)
No hay telemetría real etiquetada, así que no se puede medir «detecta ataques reales». Lo que sí se mide:
1. **Recuperación de perfil con datos reales de MITRE.** Para cada grupo y campaña con ≥ 8 técnicas: se muestrean `k ∈ {2, 3, 4, 5, 8}` técnicas, se añade ruido de técnicas comunes (0, 2 o 5), y se mide si el perfil de origen queda en el top-1/top-3 y si pasa el umbral. Comparado con: (a) elegir siempre el perfil más popular, (b) Jaccard sin pesos. Se mide también a nivel de «familia» de perfiles parecidos, porque muchos grupos son casi indistinguibles.
2. **Calibración del umbral.** Con conjuntos aleatorios con la frecuencia real, la tasa de avisos debe ser ≈ 1 % al nivel 0,01. Si no, el control de azar está mal.
3. **Falsos positivos de ruido.** Conjuntos típicos de ruido (mucho Discovery) no deben disparar un patrón.
4. **Caso real pequeño:** los eventos del laboratorio (spray de contraseñas, login, `sudo`, creación de usuario) como una verificación de que el riesgo acumulado sube en la cadena y no con el ruido.
5. Intervalos de confianza por bootstrap por perfil, como en las evaluaciones anteriores. Lo que **no** se afirma: que funciona en producción.

## 8. Riesgos
- **Pocas técnicas por entidad.** Muchas reglas de Wazuh no traen MITRE y cada entidad verá pocas técnicas; el patrón rara vez pasará el umbral. Hay que medir cuántos hallazgos del laboratorio traen técnica antes de prometer nada.
- **Perfiles solapados.** Muchos grupos comparten técnicas; lo honesto es mostrar varios candidatos o ninguno.
- **Sobreajuste a ATT&CK.** Los perfiles son lo que MITRE publicó, sesgado hacia lo reportado públicamente.
- **Complejidad.** Es fácil sumar cosas. La regla: si no se puede probar y explicar en un párrafo, no entra.

## 9. Decisiones que le tocan a Miguel
- **D1.** ¿La pantalla principal es la bandeja de incidentes (con el chat como panel contextual) o sigue siendo el chat?
- **D2.** ¿Se enriquece con los eventos originales (`event.index` + `event.doc_id`)? Requiere acceso al indexer del laboratorio y verificar qué campos traen.
- **D3.** ¿Fuente de los patrones solo ATT&CK, o también los informes de CTI (co-ocurrencia, P2)?
- **D4.** ¿El grafo dirigido de hipótesis (P2) entra, o se corta para llegar con calma?

## 10. Prueba en crudo del patrón P1 con el caso real del laboratorio (2026-11-27)
Observación: spray de contraseñas, cambio de rol a administrador y exportación masiva de datos, todo desde una misma IP (T1110, T1098, T1213; tres tácticas distintas). Datos: ATT&CK 20.1, 230 perfiles (grupos y campañas), técnicas comparadas a nivel de técnica padre.
- Perfiles que usan las 3 técnicas: **6** (APT28, HAFNIUM, NIMBUS MANTICORE, VOID MANTICORE, APT41 y una campaña). Que usan al menos 2: 23.
- Control de azar: conjuntos de 3 técnicas con la misma frecuencia de uso cubren en mediana **5** perfiles (p90: 22). **p-valor empírico ≈ 0,47.**
- **Conclusión:** con 3 técnicas, P1 no distingue esta cadena del azar. Con las reglas de la sección 5 el sistema diría «sin patrón claro», que es lo honesto. Este patrón solo tendrá poder cuando haya más técnicas, o técnicas poco comunes, en la misma entidad.
- **Consecuencia de diseño:** el valor principal de AEGIS en cadenas cortas está en **vincular los hallazgos (IP y usuario), medir el riesgo acumulado y dar contexto**, no en el patrón de MITRE. P1 pasa de «aporte central» a «señal adicional cuando hay evidencia rica». Una salida más útil con los mismos datos: **qué otras técnicas usan los perfiles compatibles** («qué revisar después», p. ej. exfiltración), con la advertencia de que no es predicción.
- Limitación de esta prueba: la referencia aleatoria ignora la co-ocurrencia real entre técnicas; es una primera estimación, no la evaluación de la sección 7.

## 11. Correlación con el grafo de MITRE y decisión sobre la dirección de las aristas (2026-11-27)
- **Decisión D4 (Miguel):** el grafo dirigido no es obligatorio; basta describir las relaciones con eficiencia. Se usa un **grafo no dirigido ponderado con aristas tipadas** (más simple; la dirección solo importaría si hubiera causalidad explícita, que Wazuh no entrega).
- **Medición** (ATT&CK 20.1, 230 perfiles, PMI de co-uso de técnicas padre): T1110–T1098 = 1,22 (percentil 85 frente a 20 000 pares al azar), T1098–T1213 = 1,31 (percentil 88), T1110–T1213 = 1,22 (percentil 85). Percentil 90 del azar: 1,39. **Los pares de la cadena real quedan por encima de la mediana pero no se separan del azar**, así que el co-uso de MITRE es una señal débil.
- **Regla de diseño:** las aristas débiles **nunca fusionan incidentes por sí solas**. Fuerte (IP o usuario compartido dentro de la ventana): une. Media (misma familia de técnica): refuerza. Débil (co-uso por encima del percentil 90): solo sugiere «posiblemente relacionado con el incidente X», con evidencia visible.

## 12. Enriquecer con el evento que disparó el hallazgo (decisión D2, 2026-11-27)
Pregunta de Miguel: ¿AEGIS puede usar el evento original del hallazgo como contexto? **Sí.** Cada finding trae `event.index` y `event.doc_id`, que apuntan al evento normalizado en `wazuh-events-v5-*`.

Campos que trae un evento real de 5.0 (Sysmon, evento 1, salida del Log test del laboratorio; `evidence/3c/3c-logtest-B1-malicious.txt`):
`process.command_line`, `process.executable`, `process.name`, `process.pid`, `process.working_directory`, `process.entity_id`, `process.parent.{name, executable, command_line, pid, entity_id}`, `user.{name, domain, id}`, `host.name`, `event.{code, action, outcome, reason, dataset, category}`, `event.original` (el XML crudo) y `wazuh.integration.{name, decoders}`.

Qué aporta, en orden de valor:
1. **Causalidad real.** `process.entity_id` y `process.parent.entity_id` (GUID de proceso de Sysmon) permiten construir el árbol padre-hijo **sin heurística**. Estas son las únicas aristas fuertes y dirigidas que existen de verdad; el resto del grafo sigue siendo hipótesis.
2. **Texto real para el modelo y para el analista:** la línea de comandos y el proceso padre (`wsmprovhost.exe → schtasks.exe /create /tn "OneDriveSync" /tr "rundll32.exe C:\Users\Public\update.dll,Start"`), en vez del título genérico de la regla.
3. **Nombre del equipo.** El evento usa `host.name`; el finding no trae el equipo en los 8 documentos revisados. El adaptador debe leer `host.name` como primera opción.

Límites y riesgos:
- **Solo hay proceso donde el decodificador lo produce** (Sysmon y eventos de proceso de Windows; en Linux depende de auditd). Los eventos de autenticación traen `source.ip`, no proceso.
- **Es sensible.** Las líneas de comandos pueden contener contraseñas, tokens y rutas internas. Antes de enviarlas a un servicio externo (Gemini, Modal) hay que **redactar** y/o pedir confirmación; la opción segura es no enviarlas y solo mostrarlas.
- **No está verificado** que `event.doc_id` de un finding se resuelva contra el índice de eventos (los 8 documentos del laboratorio traen el par, pero no se hizo la consulta). Primer paso: una consulta `mget` contra el indexer del laboratorio.
- Requiere un usuario del indexer con **solo lectura** sobre `wazuh-events-v5-*` (mínimo privilegio) y una consulta adicional por lote.
