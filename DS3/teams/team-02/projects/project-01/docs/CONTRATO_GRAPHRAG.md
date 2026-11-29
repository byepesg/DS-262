# Contrato de integración GraphRAG (buscador vectorial ↔ grafo Neo4j)

Borrador para coordinar con Esteban (repo `emoritax/aegis`). Fecha: 2026-11-26. Todo lo marcado «sin probar» no se ha ejecutado contra un Neo4j real: el grafo no está levantado en esta máquina.

## 1. Qué hace cada parte
| Parte | Responsable | Entrada | Salida |
|---|---|---|---|
| Buscador vectorial (Qwen3-Embedding-4B afinado + corrección de hubness + niveles de confianza) | Miguel | consulta del operador (y entidades extraídas, ver §3) | lista de técnicas `[{id, puntaje, confianza}]` |
| Grafo (Neo4j) y consultas de expansión | Esteban | ids de técnica (y nombres de herramientas) | contexto: tácticas, grupos, software, mitigaciones, reglas, contramedidas, CVE |
| Integración (API que une los dos) | a definir | consulta | respuesta con candidatos + contexto del grafo |

## 2. Identificadores (ya acordado, verificado)
- El `id` de cada nodo es el ID oficial de ATT&CK (`T1021.002`, `G0016`, `S0029`, `M1026`, `TA0008`), igual que el `entity_id` de Qdrant. **Verificado:** el script de carga de Esteban produce exactamente las mismas **706 técnicas** que usa el buscador (conjuntos iguales, ATT&CK 20.1, sin revocadas ni deprecadas).

## 3. Lo que el buscador le entrega al grafo
```json
{
  "candidatas": [{"id": "T1003.001", "puntaje": 0.71, "confianza": "alta|media|baja"}],
  "entidades": {"sistema": "windows", "herramientas": ["mimikatz"], "procesos": [], "comandos": [], "artefactos": []}
}
```
- `candidatas`: top-10 ya ordenado. `confianza` sale del margen entre el 1.º y el 2.º puntaje (en el examen del operador: 88 % de acierto en el 1.º al 35 % de cobertura; **no sirve en alertas de telemetría**, ver `docs/BUSQUEDA_EXPERIMENTOS.md` E38).
- `entidades`: vienen del prompt de entrada interactivo (`docs/PROMPT_ENTRADA_INTERACTIVO.md`). Las `herramientas` sirven como puntos de entrada directos al grafo (nodos `Software`).

## 4. Lo que el grafo debe devolver (consultas propuestas, SIN PROBAR)
Con el esquema actual de Esteban (`Tactic`, `Technique`, `Group`, `Software`, `Mitigation`; `BELONGS_TO`, `SUBTECHNIQUE_OF`, `USES`, `MITIGATED_BY`):

```cypher
// A. Contexto de una técnica
MATCH (t:Technique {id: $id})
OPTIONAL MATCH (t)-[:BELONGS_TO]->(ta:Tactic)
OPTIONAL MATCH (t)-[:SUBTECHNIQUE_OF]->(padre:Technique)
OPTIONAL MATCH (hijo:Technique)-[:SUBTECHNIQUE_OF]->(t)
OPTIONAL MATCH (t)-[:MITIGATED_BY]->(m:Mitigation)
RETURN t.id, t.nombre, t.plataformas,
       collect(DISTINCT ta.id+' '+ta.nombre) AS tacticas, padre.id AS padre,
       collect(DISTINCT hijo.id) AS hijas, collect(DISTINCT m.id+' '+m.nombre) AS mitigaciones;

// B. Quién la usa (grupos y software), con cuántas técnicas de la lista candidata comparten
MATCH (a)-[:USES]->(t:Technique) WHERE t.id IN $ids AND (a:Group OR a:Software)
RETURN a.id, a.nombre, labels(a)[0] AS tipo, collect(DISTINCT t.id) AS tecnicas, count(DISTINCT t) AS n
ORDER BY n DESC LIMIT 20;

// C. Punto de entrada por herramienta nombrada por el operador: técnicas del software (refuerzo de la búsqueda vectorial)
MATCH (s:Software) WHERE toLower(s.nombre) = toLower($herramienta)
MATCH (s)-[:USES]->(t:Technique) RETURN t.id, t.nombre;
```

## 5. Huecos del grafo actual (verificados leyendo `scripts/load_attack.py` y el STIX local)
- **Carga:** 15 tácticas, 706 técnicas, 178 grupos, 842 software, 44 mitigaciones; relaciones `BELONGS_TO` 881, `SUBTECHNIQUE_OF` 479, `USES` 16 423 (4815 grupo→técnica y 11 608 software→técnica), `MITIGATED_BY` 1477.
- **Se descartan 1166 relaciones grupo→software** que el STIX sí trae (`intrusion-set uses malware/tool`), porque su `MATCH` exige que el destino sea técnica. Útiles para «¿qué grupos usan esta herramienta?»: pendiente de decidir si se agregan como `(Group)-[:USES]->(Software)`.
- **No existen todavía** (están en el contrato de IDs, pero no cargados): `DetectionRule` (Sigma), D3FEND, CVE/CWE/CPE. La cadena de la visión del proyecto (alerta → técnica → grupos → CVE → Sigma → D3FEND) solo está completa hasta grupos y mitigaciones de ATT&CK.
- **Operación:** el `compose.yml` de Neo4j no publica puertos al host (solo red `backend`), y el compose de AEGIS tiene su propia red. Para integrarlos hace falta una red compartida o publicar `127.0.0.1:7687`/`7474` en un archivo de desarrollo, como ya hace AEGIS con Qdrant y Redis.
- **Sin pruebas ni README** en el repositorio; el script de carga es idempotente (`MERGE`), lo cual es una buena práctica.

## 6. Propuesta de reparto (a validar con Esteban)
1. **Esteban:** (a) agregar `DetectionRule` desde Sigma (tenemos las reglas locales en `data/raw/sigma-src`, ya sin B/C), (b) decidir qué hacer con grupo→software, (c) exponer las tres consultas de §4 como funciones o endpoints, (d) publicar el puerto en desarrollo.
2. **Miguel (yo ayudo):** el buscador devuelve `candidatas` y `entidades` en el formato de §3, y una función `buscar(consulta)` reutilizable.
3. **Juntos:** definir quién escribe la API de integración y qué framework (a decidir), y las pruebas: casos de ejemplo con respuesta esperada del grafo.

## 7. Preguntas abiertas para Esteban
1. ¿Qué piensa agregar después de ATT&CK (Sigma, D3FEND, CVE)? ¿Con qué fuentes y licencias?
2. ¿Prefiere exponer funciones Python, un servicio HTTP o consultas Cypher directas?
3. ¿Hay límites de memoria? (Hoy Neo4j corre con 512 MB de heap y 256 MB de page cache; alcanza para ATT&CK, no sé si para CVE completo.)
