# Guía para Esteban: el grafo y dónde se conecta con AEGIS

Esta guía es para estudiar **tu parte** (el grafo en Neo4j) y ver exactamente qué espera el resto del sistema de ella. Todo lo de aquí se verificó el 2026-11-27 contra un Neo4j real levantado con `docker compose` y cargado con tu `load_attack.py` (rama `main` en `d5aa005`).

## 1. Qué usa AEGIS de tu grafo
AEGIS le pide al grafo **contexto para una o varias técnicas**: qué grupos y software las usan, qué mitigaciones tienen, y qué tan grande es su vecindario. Eso se hace en un solo lugar: [`app/grafo.py`](../app/grafo.py). Cuando Neo4j no responde, la API cae a [`app/grafo_local.py`](../app/grafo_local.py), que construye el **mismo** grafo en memoria desde el mismo STIX con nuestras estructuras de datos (`aegis.ds.Graph`). Los dos deben devolver lo mismo; así el resto del sistema (front, análisis, chat) no sabe qué fuente usó.

### Esquema que asumimos (viene de tu loader)
| Elemento | Detalle |
|---|---|
| Nodos | `Tactic`, `Technique`, `Group`, `Software`, `Mitigation`, todos con `id` único (restricción) y `nombre` |
| Aristas | `(Technique)-[:BELONGS_TO]->(Tactic)`, `(Technique)-[:SUBTECHNIQUE_OF]->(Technique)`, `(Group\|Software)-[:USES]->(Technique)`, `(Group)-[:USES]->(Software)`, `(Technique)-[:MITIGATED_BY]->(Mitigation)` |
| IDs | los de ATT&CK (`T1110`, `T1110.003`, `G0007`, `S0154`, `M1032`): [CONTRATO_IDS.md](CONTRATO_IDS.md) |

### La forma que devuelve `grafo.expandir(ids)` (y debe devolver también el grafo local)
```json
{ "fuente": "neo4j", "tecnica_principal": "T1110",
  "actores":  [ {"id": "G0007", "nombre": "APT28", "tipo": "grupo", "tecnicas": ["T1110"], "n": 1} ],
  "mitigaciones": [ {"id": "M1032", "nombre": "Multi-factor Authentication"} ],
  "ruta_a_mitigacion": null,
  "alcance_2_saltos": 628 }
```
- `actores`: hasta 12 grupos y software que usan **varias** de las técnicas pedidas, de más a menos coincidencias; **empates por ID ascendente** (igual que `ORDER BY n DESC, id`).
- `mitigaciones`: las de la técnica principal (la primera de la lista).
- `ruta_a_mitigacion`: solo si la técnica no tiene mitigación directa (p. ej. una subtécnica): el camino más barato hasta una mitigación (costos: `MITIGATED_BY` 0,5 y `SUBTECHNIQUE_OF` 0,2).
- `alcance_2_saltos`: cuántos nodos hay a 2 saltos (más el propio).

Las consultas Cypher están al inicio de `app/grafo.py` (`Q_EXISTEN`, `Q_ACTORES`, `Q_MITIGACIONES`, `Q_RUTA`, `Q_ALCANCE`). Léelas primero: son cinco y cortas.

## 2. Compruébalo tú mismo
```bash
sh scripts/gen-secrets.sh                                   # crea secrets/neo4j_password.txt
docker compose -f compose.yml -f compose.dev.yml up -d neo4j   # 127.0.0.1:7474 (Browser) y :7687 (bolt)
docker compose --profile tools run --rm graph-loader       # tu loader, desde ./grafo/scripts
.venv/bin/python -I scripts/comparar_grafos.py             # Neo4j contra el grafo local, técnica por técnica
.venv/bin/python -m pytest tests/test_grafo_neo4j.py -q    # forma de la respuesta, con un driver falso (sin base real)
```
Salida real de `comparar_grafos.py` (2026-11-27): en las 11 técnicas probadas la **forma es idéntica**, los **actores y mitigaciones coinciden al 100 %** y solo difiere el alcance a 2 saltos (p. ej. T1110: 628 en Neo4j, 467 en el local).

## 3. Diferencias esperadas (y por qué)
- **`alcance_2_saltos` mayor en Neo4j:** tu grafo trae aristas `Technique→Tactic` y `Group→Software` que el grafo local no tiene (el local solo conoce `USES`, `MITIGATED_BY` y `SUBTECHNIQUE_OF`). No es un error; si quieres, se puede añadir al local.
- **`T1070.001` sin datos en los dos:** en ATT&CK 20.1 esa técnica ya no existe con ese ID (se renumeró, p. ej. `T1685.006`); ambos lados lo dicen igual.

## 4. Lo que falta de tu lado (en orden de utilidad para AEGIS)
1. **Puertos solo en `127.0.0.1`.** Tu `compose.override.yml` publica `7474` y `7687` en todas las interfaces; en nuestro `compose.dev.yml` ya van a `127.0.0.1`. Conviene igualar el tuyo.
2. **Estrategias de detección de ATT&CK** (`x-mitre-detection-strategy`, 706 en el STIX 20.1, con sus analíticas): permitirían responder «¿cómo detecto esta técnica?», que hoy AEGIS no sabe. Es el siguiente nodo con más valor.
3. **Sigma, D3FEND y CVE** (lo contemplaba el diseño original). Hoy el AVL de `aegis.ds` no tiene trabajo real porque no hay CVE cargados.
4. **Campañas** (`campaign`, 57 en el STIX): enlazan grupos con técnicas en el tiempo.
5. **Un índice o consulta para «técnicas que usan juntos estos grupos»**: lo usamos para atribuir una cadena a un grupo (ver [RESULTADOS.md](RESULTADOS.md), «Atribución»), pero lo calculamos en memoria; en Neo4j sería una consulta natural.

## 5. Por qué cada base (para el informe de Bases de datos)
| Pregunta que responde el sistema | Base | Por qué ahí |
|---|---|---|
| «¿Qué técnica se parece a lo que describo?» | Qdrant (vectores densos) | Búsqueda por similitud sobre 706 vectores con índice |
| «¿Quién usa esta técnica? ¿Cómo se mitiga? ¿Qué tiene alrededor?» | **Neo4j** | Relaciones de varios saltos entre entidades: es un grafo |
| «¿Ya vimos un incidente así?» | Qdrant (vectores dispersos) | Rasgos ponderados por rareza, millones de puntos, índice invertido |
| «Alertas, conversaciones, auditoría, casos cerrados» | MongoDB | Documentos con esquema flexible y validación; auditoría de solo inserción con TTL |
| «¿Esta consulta ya se hizo? ¿Demasiadas peticiones?» | Redis | Caché y contadores en memoria con expiración |

## 6. Orden de lectura sugerido
1. [README.md](../README.md) (visión general y cómo correrlo).
2. Esta guía y [CONTRATO_GRAPHRAG.md](CONTRATO_GRAPHRAG.md) (el contrato original; ahora con partes verificadas).
3. `app/grafo.py` → `app/grafo_local.py` → `scripts/comparar_grafos.py`.
4. [DISENO_CORRELACION.md](DISENO_CORRELACION.md): cómo se arman los incidentes (donde el grafo ayudará más adelante).
5. [WAZUH_DOCKER.md](WAZUH_DOCKER.md): la fuente de los datos reales.
6. [RESULTADOS.md](RESULTADOS.md): qué se midió y qué no.
