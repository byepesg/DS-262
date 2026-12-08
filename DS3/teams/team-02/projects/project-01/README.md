# AEGIS

Asistente de triaje para un **SOC** (centro de operaciones de seguridad). Recibe los hallazgos de **Wazuh 5.0**, los agrupa en **incidentes con riesgo acumulado** (lo que Wazuh 5.0 no hace: sus reglas juzgan un evento a la vez), y ayuda a entenderlos con **MITRE ATT&CK**: qué técnica encaja, qué etapa del ataque es, qué hacer ahora y si ya pasó algo parecido antes. Proyecto semestral del equipo 02, materia **Estructuras de Datos** (UNAL) — el equipo decidió hacerlo más ambicioso de lo habitual, por lo que usa bases de datos reales (Neo4j, Qdrant, MongoDB, Redis) como infraestructura, además de las estructuras propias que exige la materia.

> **Documento técnico de la entrega:** [docs/main.pdf](docs/main.pdf) (fuente en `docs/main.tex` y `docs/sections/`, compilable con pdfLaTeX en Overleaf). Documento de entrada. Si vienes a estudiar el grafo (Neo4j), ve directo a [docs/PARA_ESTEBAN.md](docs/PARA_ESTEBAN.md). Índice de todo: [docs/INDICE.md](docs/INDICE.md). Cifras medidas y sus límites: [docs/RESULTADOS.md](docs/RESULTADOS.md).

## Qué hace
- **Incidentes** (`app/incidentes.py`): une hallazgos por IP y por cuenta con Union-Find, calcula un riesgo explicable (0 a 100) y una cadena de etapas ATT&CK. Probado con datos sucios que mezclan ataques, trabajos legítimos y pentests autorizados.
- **Análisis por hallazgo** (`app/analisis.py`): resumen en una línea, cadena **agrupada por etapa** (un incidente de 110 pasos se lee como 9 etapas), acciones inmediatas, qué más buscar. Solo nombra a un grupo de ATT&CK si hay cadena larga y evidencia clara (`app/relevancia.py`).
- **Buscador de técnicas** (`app/buscador.py`): consulta en lenguaje natural → embeddings (Qwen3-Embedding-4B afinado, en Modal) → Qdrant (706 técnicas de ATT&CK 20.1) → candidatas con grafo de contexto.
- **Consulta asistida** (`app/asistida.py`): cuestionario guiado para comportamientos que **ninguna alerta cubrió**; más preciso que el texto libre. Ver [docs/CONSULTA_ASISTIDA.md](docs/CONSULTA_ASISTIDA.md).
- **Memoria de incidentes** (`app/memoria.py`, `app/similares.py`): al cerrar un incidente (falso positivo, confirmado, mitigado) se guarda su estructura en Qdrant; cuando llega otro parecido, AEGIS avisa y deja abrir el caso pasado. Solo sugiere. Ver [docs/MEMORIA_INCIDENTES.md](docs/MEMORIA_INCIDENTES.md).
- **Filtro de intención** (`app/intencion.py`): sin LLM y en ~0,25 ms separa saludos, texto fuera de tema y descripciones reales **antes** de gastar un embedding. Ver [docs/FILTRO_INTENCION.md](docs/FILTRO_INTENCION.md).
- **Integración con Wazuh 5.0** (`app/wazuh.py`, `integraciones/`): lee hallazgos del indexer (con usuario de solo lectura y verificando el certificado) o por webhook firmado. Ver [docs/WAZUH.md](docs/WAZUH.md) y [docs/WAZUH_DOCKER.md](docs/WAZUH_DOCKER.md).
- **Consola web** (`web/`): HTML, CSS y JS puros, sin CDN, con CSP estricta; diseñada en Claude Design (ver [docs/diseno/](docs/diseno/)). Incluye a **Curru**, la mascota (un búho en pixel art que muestra el estado de AEGIS).

## Estructuras de datos propias (`aegis/ds/`)
Hechas desde cero, sin `collections`, `heapq` ni librerías de grafos: `DoublyLinkedList`, `Queue`, `Stack`, `BinaryHeap` / `PriorityQueue` / `top_k`, `HashTable`, `LRUCache`, `AVLTree`, `Trie`, `Vector` (coseno y `top_k_cosine`), `Graph` (BFS, DFS, Dijkstra), `UnionFind`. **72 pruebas, 100 % de cobertura** (`pytest tests/ds --cov=aegis`). Dónde se usa cada una y qué se midió contra la librería estándar (pierde contra C, y se dice): [docs/ESTRUCTURAS_DATOS.md](docs/ESTRUCTURAS_DATOS.md) y [docs/BENCHMARKS_DS.md](docs/BENCHMARKS_DS.md).

## Bases de datos y por qué cada una
| Base | Para qué | Dónde |
|---|---|---|
| **MongoDB** | Alertas, conversaciones, auditoría (solo inserción, TTL 90 días), casos cerrados, frecuencias de rasgos. Usuario de mínimo privilegio. | `mongo/schema.js`, `app/almacen.py` |
| **Qdrant** | Dos colecciones **separadas** con tokens JWT por colección: `aegis_tecnicas` (catálogo público de MITRE, vectores densos) y `aegis_incidentes` (memoria de la organización, vectores dispersos). | `app/buscador.py`, `app/memoria.py` |
| **Neo4j** | Grafo de ATT&CK: tácticas, técnicas, grupos, software, mitigaciones. Lo construye Esteban. | `grafo/`, `app/grafo.py` |
| **Redis** | Caché de consultas, límite de peticiones. | `app/cache.py` |

## Cómo correrlo
Requisitos: Docker con Compose, Python 3.12, ~10 GB libres (sin los pesos del modelo).
```bash
git clone <este repo> && cd aegis
sh scripts/gen-secrets.sh                         # genera claves de Qdrant, Mongo, Redis y Neo4j en secrets/ (nunca se versionan)
python -m venv .venv && .venv/bin/pip install -r requirements.txt pytest pytest-cov
bash grafo/scripts/download_attack.sh && cp grafo/data/raw/*.json data/raw/   # STIX de ATT&CK 20.1, se necesita en ambos lados
docker compose -f compose.yml -f compose.dev.yml up -d qdrant mongo redis neo4j
docker compose --profile tools run --rm graph-loader   # carga ATT&CK en Neo4j (15 tácticas, 706 técnicas, 178 grupos, 842 software, 44 mitigaciones)
.venv/bin/python -m pytest tests -q               # 180 pruebas; no necesitan Modal ni Wazuh
.venv/bin/python -I -c "import sys; sys.path.insert(0,'.'); import uvicorn; uvicorn.run('app.api:app', host='127.0.0.1', port=8000)"
# abre http://127.0.0.1:8000
```
**Lo que NO se puede reproducir solo con este repo:** el buscador semántico necesita (1) una cuenta de Modal con el modelo afinado y (2) la colección `aegis_tecnicas` en Qdrant, hecha con embeddings que no se versionan (los pesos pesan 26 GB). Sin eso, la API arranca pero `/chat` y `/buscar` no devuelven candidatas. Todo lo demás (incidentes, análisis, grafo, memoria, intención, estructuras de datos y las 180 pruebas) corre sin ellos.

## API
`GET /salud`, `GET /incidentes`, `GET /incidentes/{id}/analisis`, `GET /incidentes/{id}/parecidos`, `POST /incidentes/{id}/cerrar` y `/reabrir`, `GET /avisos/parecidos`, `GET /casos/{id}`, `POST /chat`, `POST /buscar`, `GET /contexto/{tecnica}`, `GET /autocompletar`, `GET /consulta-asistida/formulario`, `POST /consulta-asistida`, `GET /alertas`, `POST /wazuh/webhook` (firma HMAC). Documentación interactiva en `/docs` con la API en marcha.

## Seguridad
Secretos solo en `secrets/` (ignorado por git). CSP estricta (`style-src 'self'`, sin estilos en línea). Puertos de las bases solo en `127.0.0.1`. Qdrant con `jwt_rbac`: la clave maestra es solo administración. El webhook de Wazuh exige firma HMAC. El texto de las consultas sale hacia Modal (embedding) y, si hay LLM, hacia Gemini/NVIDIA/Groq: ver [docs/LLM_GRATIS.md](docs/LLM_GRATIS.md) para las implicaciones de privacidad.

## Estado honesto
- Las cifras de precisión y eficiencia son con **datos sintéticos** hechos por nosotros (más perfiles reales de MITRE); prueban la mecánica y la escala, no el mundo real. Cada documento dice sus límites.
- La memoria de incidentes arranca vacía: hasta que se cierren incidentes reales no hay nada que encontrar.
- Wazuh 5.0 se probó en su versión candidata `5.0.0-rc2` (no hay versión final todavía).
- No están: login con roles, TLS (Nginx), CI/CD, ni el contenedor de la API probado de punta a punta.

## Autoría
Miguel: buscador vectorial, resto de las estructuras de datos, API, Mongo/Redis/Qdrant, integración con Wazuh. Johan: `aegis/ds/heap.py` y la consola web (`web/`, incluida Curru). Esteban: grafo en Neo4j (`grafo/`). Diseño visual con Claude Design; el código se escribió con asistencia de Claude (Anthropic) y se revisó con pruebas y mediciones.
