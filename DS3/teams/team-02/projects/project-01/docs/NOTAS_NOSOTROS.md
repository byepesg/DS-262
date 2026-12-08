# Notas para nosotros (problemas, ideas, decisiones)

> **Actualización 2026-11-27 (noche).** Desde que se escribió lo de abajo cambió mucho: Neo4j integrado y verificado contra el grafo local; memoria de incidentes en Qdrant (probada hasta 1 M de puntos); filtro de intención y relevancia sin LLM; consulta asistida (lógica lista, falta el diseño); Wazuh 5.0 real en Docker con lectura de solo lectura; consola nueva con Curru. Lo vigente está en [INDICE.md](INDICE.md) y [RESULTADOS.md](RESULTADOS.md). **Pendiente real hoy:** (1) capturar el contexto del evento al llegar el hallazgo (el `mget` funciona; falta usarlo, y redactar antes de mandar nada a un LLM); (2) sembrar la memoria de incidentes con casos de arranque (perfiles de MITRE) y datos sintéticos fiables en todas las bases; (3) incidente de 270 eventos del actor recurrente y las IP compartidas; (4) contenedor de la API sin probar de punta a punta; (5) pantalla de la consulta asistida (Design); (6) LLM opcional: ver [LLM_GRATIS.md](LLM_GRATIS.md). Los puntos 1 a 13 de más abajo son la lista original; varios ya están resueltos.

Escrito el 2026-11-27 al parar la sesión por falta de uso. Es una lista de trabajo honesta, no un documento de entrega. Lo que se midió está dicho con su límite.

## Dónde estamos
Funciona y está probado (141 pruebas): buscador, caché, `aegis.ds` (13 estructuras, 100 % de cobertura), API, adaptador de Wazuh 5.0 (verificado con 8 findings reales), agrupación de incidentes, front servido por la propia API con CSP estricta.
**No probado:** el contenedor de la API, el enriquecimiento con eventos originales, el front en móvil y con el autocompletado, el grafo con los datos limpios.
Cómo retomar y los comandos: memoria `aegis-project` (y `docs/ESTRUCTURAS_DATOS.md`, `docs/WAZUH.md`, `docs/DISENO_CORRELACION.md`).

## Decisiones tomadas
- Chat como pantalla principal; bandeja de incidentes como panel vertical a la derecha.
- Grafo de relaciones no dirigido y ponderado con aristas tipadas; **las aristas débiles nunca fusionan incidentes, solo sugieren**.
- La búsqueda semántica para alertas de Wazuh queda apagada (Wazuh no toca la base vectorial). `AEGIS_WAZUH_SEMANTICO=1` la enciende.
- Riesgo y patrón son dos ejes separados, nunca un solo número mágico.
- Evaluación honesta: la semilla 1 sirve para ajustar y la 2025 solo se reporta; los datos sintéticos prueban el algoritmo, no el mundo real.
- Diseño visual en manos de Claude Design (`/design`); encargo en `docs/BRIEF_DISENO.md`.

## Problemas abiertos (por importancia)
1. **Mega-incidente falso arriba de la bandeja.** Los actores recurrentes (respaldo nocturno de `svc-backup`) encadenan días porque la ventana de 24 h entre eventos consecutivos es arbitraria. Falta un **tope de duración** del incidente y una ventana más corta para el usuario.
2. **IP compartidas (NAT, escáner) como hubs.** Unirlas funde incidentes; ignorarlas fragmenta ataques (de 94 a 335 incidentes de 1 evento con la semilla 1). No hay configuración que arregle ambas: hay que pasarlas a **arista débil que sugiere**.
3. **El riesgo no supera a la severidad máxima sola** (AUC 0,978 contra 0,993; precisión@k 56 % contra 81 %). El factor "más etapas" lo engañan los trabajos legítimos que tocan varias tácticas. Hay que contar **progresión en orden y gravedad** de las etapas, o simplificar.
4. **Cuota de Gemini agotada.** El chat cae al resumen automático y lo avisa. Falta decidir facturación o alternativa. Sin LLM la respuesta es una plantilla.
5. **Front sin aprobar.** Miguel lo considera feo; falta el resultado de Claude Design. Pendiente de revisar con capturas: móvil (400 px), autocompletado, tema claro de la ficha, tira de tácticas.
6. **Docker de la API sin probar.** Falta `sh scripts/preparar_secretos_modal.sh` (lo corre Miguel) y `docker compose -f compose.yml -f compose.dev.yml up -d --build`. En esa sesión el socket de Docker me daba permiso denegado.
7. **Neo4j integrado y VERIFICADO (2026-11-27): arriba, cargado, `/salud` neo4j true.** `app/grafo.py` devuelve la misma forma que `grafo_local` (3 pruebas con driver falso; el Cypher no se ha probado contra una base real). Servicios `neo4j` y `graph-loader` en `compose.yml`, secreto `secrets/neo4j_password.txt` creado. Falta: `docker compose -f compose.yml -f compose.dev.yml up -d`, `docker compose --profile tools run --rm graph-loader`, y comprobar `/salud` y una consulta. Faltan Sigma, D3FEND y CVE en su grafo.
8. **Campos de Wazuh sin verificar:** `wazuh.agent.name` (el evento usa `host.name`), `event.outcome`, `user.target.name`, y que `event.doc_id` resuelva contra el índice de eventos (un `mget`). Solo hay 8 findings reales: es una muestra pequeña.
9. **Datos sucios cargados en Mongo.** 821 eventos con fuente `demo-sintetico`. Para volver a limpio: `scripts/generar_demo.py --borrar` y luego `scripts/sembrar_laboratorio.py`.
10. **Privacidad del chat.** El texto va a Modal y a Gemini. Si se añaden líneas de comandos de eventos originales hay que **redactar** antes de enviarlas.
11. ~~Créditos de Modal vencen el 2026-11-30.~~ Falso: son los créditos gratis mensuales y se reinician (Miguel, 2026-11-27). Solo vigilar el tope mensual.
12. **El AVL no tiene trabajo real** hasta que haya CVE cargados (ordenarlos por rango de riesgo).
13. **La fuente `archivo`** del adaptador de Wazuh es casi inútil en 5.0 (no hay `alerts.json`); la vía principal es el indexer.

## Ideas (con lo que se sabe de cada una)
- **Vectorizar incidentes para ver casos parecidos y en qué acabaron.** Sí es buena idea. Necesita un **botón de cierre con resultado** (falso positivo, confirmado, mitigado) porque hoy no existe ningún "cómo acabó". Vector estructurado (técnicas y subtécnicas con peso por rareza, orden de etapas, tipo de acciones y de entidades, severidad) con nuestro `Vector` y `top_k_cosine`. Con solo técnicas: top-1 de 33 a 53 % con 3 técnicas y 87 a 93 % con 8 (cota optimista). Abstenerse por margen. Los 230 perfiles de MITRE sirven como casos pasados públicos. Solo sugerencia, nunca IR.
- **«Qué revisar después»:** otras técnicas que usan los perfiles compatibles, con aviso de que no es predicción.
- **Enriquecer con el evento original:** `process.entity_id` y `process.parent.entity_id` dan el árbol de procesos real (únicas aristas fuertes y dirigidas). Línea de comandos como texto para el analista y el modelo. Requiere un usuario del indexer de solo lectura.
- **Patrón de MITRE (P1):** con las 3 técnicas del laboratorio no se distingue del azar (p ≈ 0,47). Solo con más técnicas o técnicas raras. Co-uso por PMI: señal débil (percentil 85 a 88).
- **Estrategias de detección de ATT&CK (706 estrategias, 1 773 analíticas):** decir qué fuentes de log hacen falta para cubrir una técnica.
- **Attack Flow (CTID):** secuencias reales de técnicas para transiciones (no verificada la licencia ni el contenido).
- **Cierre de incidentes con estados** (`nueva`, `en_analisis`, `analizada`, `descartada` ya existen en Mongo).
- **Opción de embedding local** en el contenedor (hoy depende de Modal).
- **Faltan por hacer del diseño original:** login con Argon2 y JWT, Nginx con TLS, defensa de prompt injection más probada, separación de redes, CI/CD, STRIDE, prueba de ataque, Model Card y Datasheet, informe y demo.
- **Ventana por tipo de entidad** y detección automática de hubs ("esta IP aparece con muchos usuarios: ¿es un NAT o un escáner?").

## Incidentes parecidos (2026-11-27, implementado)
`app/similares.py` + botón «Cerrar este incidente» (falso positivo / confirmado / mitigado) + sección «Casos parecidos» en la ficha. Se guarda una foto de los rasgos al cerrar (`incident_cases` en Mongo, rol `aegis_app_rol` actualizado a mano en la base viva; `schema.js` ya lo trae para volúmenes nuevos). Vector: técnicas (+padre), tácticas, transiciones ordenadas, acciones, nivel; peso IDF; coseno con `aegis.ds`. Solo sugiere y se abstiene bajo 0,55.
**Medido (`scripts/evaluar_similares.py`, memoria semilla 1, prueba 2025, cota optimista porque comparten plantillas):** el vecino más cercano acierta 89 %, **peor que decir siempre «falso positivo» (95 %)** porque hay 5 % de ataques; el voto de 3 vecinos reconoce ataques con precisión 95 % y recall 86 %. Por eso la ficha muestra «N de 3 casos parecidos acabaron confirmados», no una predicción. Límite: casos con estructura idéntica y desenlaces distintos dan similitud 100 % y resultado mixto (es lo correcto: no distingue). Falta: sembrar casos públicos (perfiles de MITRE), ajustar el umbral con casos reales.

## Memoria de incidentes en Qdrant (2026-11-27, implementada)
- **Dónde:** colección `aegis_incidentes` (vectores dispersos, `on_disk`, modificador IDF), SEPARADA de `aegis_tecnicas`. Un punto por estructura única con contadores por desenlace; Mongo guarda el registro de cada cierre (`incident_cases`) y el IDF global (`rasgos_df`). Búsqueda en dos etapas: Qdrant trae 30 candidatos, `aegis.ds` reordena exacto. Si Qdrant cae, fuerza bruta sobre Mongo.
- **Accesos:** Qdrant con `jwt_rbac`: clave maestra = solo administración (crear colecciones); API usa `qdrant_jwt_tecnicas_ro` (solo lee `aegis_tecnicas`) y `qdrant_jwt_incidentes_rw` (solo `aegis_incidentes`). Verificado: el de lectura recibe 403 al escribir o leer la otra colección; token falso 401. `scripts/emitir_tokens_qdrant.py` (vencen a 365 días; rotar = volver a correr). **Contabilidad:** Qdrant no tiene bitácora propia; el quién-hizo-qué se registra en la API (`audit_logs`, solo inserción). Falta login/roles reales (analista/administrador) para saber QUIÉN.
- **Vectorización (sin modelo ni entrenamiento):** rasgos estructurados con peso por rareza. Medido con perfiles REALES de MITRE (125 grupos, `scripts/evaluar_patrones_mitre.py`; azar top-1 0,8 %): viendo 3/5/8 técnicas, el perfil correcto es top-1 en 66/86/97 % si la consulta sale del perfil conocido (optimista) y 38/56/76 % si la memoria solo conoce el 60 % del perfil. El IDF mejora 3-7 puntos sobre binario; la técnica padre no aporta; un espacio latente SVD aprendido no mejora (no hace falta entrenar). Un protocolo de mitades disjuntas se descartó por defectuoso (salía peor que el azar por construcción).
- **Medido en sintético (`scripts/evaluar_memoria_qdrant.py`, memoria semilla 1 = 405 cierres → 60 estructuras; prueba 2025):** misma estructura vecina que la fuerza bruta en 98,9 % de las consultas; resumir con la estructura MÁS parecida reconoce ataques con precisión 95 % y recall 86 %. Sumar varios casos (voto ponderado) se hundió a recall 24 %: la ficha usa la estructura más parecida. Aviso: comparé 4 reglas de resumen sobre la semilla 2025 y elegí la mejor (la A, la más simple y la que ya funcionaba antes de agrupar): no es una cifra limpia de prueba.
- **Pendiente:** prueba de carga (1 M de puntos sintéticos) para tener una cifra real de latencia y espacio; sembrar los perfiles de MITRE como casos de arranque (`fuente: mitre`); umbral con casos reales; login/roles.

## Si queda poco tiempo (prioridad sugerida)
1. Arreglar los problemas 1 a 3 (incidentes y riesgo), midiendo con la semilla 1 y reportando la 2025 al final.
2. Implementar el diseño que traiga Claude Design y revisarlo con capturas.
3. Probar el contenedor de la API con `docker compose up`.
4. Botón de cierre con resultado (habilita la búsqueda de casos parecidos).
5. Informe, Model Card y Datasheet.
