# Contrato de IDs entre Neo4j y Qdrant

Regla única: **el identificador de una entidad es siempre el ID oficial de su fuente, tal cual lo publica esa fuente** — nunca un ID generado por nosotros (ni UUID, ni autoincremental, ni el `id` interno de STIX).

Esto es lo que permite que el grafo (Neo4j) y la base vectorial (Qdrant) se encuentren sin tabla de traducción: si Qdrant devuelve `entity_id = "T1021.002"`, en Neo4j existe exactamente un nodo con `id = "T1021.002"`.

## Formato por tipo de entidad

| Entidad | Fuente oficial | Formato del ID | Ejemplo |
| --- | --- | --- | --- |
| Tactic | MITRE ATT&CK | `TAxxxx` | `TA0008` |
| Technique / Sub-technique | MITRE ATT&CK | `Txxxx` o `Txxxx.xxx` | `T1021.002` |
| Group | MITRE ATT&CK | `Gxxxx` | `G0016` |
| Software (malware o tool) | MITRE ATT&CK | `Sxxxx` | `S0029` |
| Mitigation (ATT&CK) | MITRE ATT&CK | `Mxxxx` | `M1026` |
| Mitigation (D3FEND) | MITRE D3FEND | `D3-XXXX` | `D3-MFA` |
| CVE | NVD / CVE.org | `CVE-YYYY-NNNNN` | `CVE-2024-3400` |
| CWE | MITRE CWE | `CWE-N` | `CWE-78` |
| DetectionRule (Sigma) | SigmaHQ | `id` (UUID) del YAML de la regla | `6f3e2987-db1d-4bf3-8a3f-c2a3b1b5e4d1` |
| Product | NVD CPE | string CPE 2.3 completo | `cpe:2.3:a:paloaltonetworks:pan-os` |

Para ATT&CK, el ID oficial **no** es el `id` STIX (`attack-pattern--0042a9f5-...`, un UUID interno). Está en `external_references`, en la entrada cuyo `source_name == "mitre-attack"`, campo `external_id`. Cualquier script que cargue ATT&CK debe leer de ahí, nunca del `id` STIX.

## Dónde vive el ID en cada base

- **Neo4j:** propiedad `id` en cada nodo. Constraint de unicidad por tipo de nodo (ver `scripts/load_attack.py`).
- **Qdrant:** campo `entity_id` en el payload de cada punto, más `tipo` (`"technique"`, `"group"`, `"cve"`, etc.) para desambiguar si algún día dos fuentes reusan el mismo string.

## Reglas de exclusión (aplican en toda carga desde STIX)

Un objeto STIX se excluye por completo — no se crea el nodo, ni ninguna relación donde participe — si:

- `revoked == true` (el objeto fue remplazado por otro; usar el reemplazo, no este).
- `x_mitre_deprecated == true` (ya no existe en la versión vigente de ATT&CK).

Si una relación referencia un nodo excluido (origen o destino), la relación también se descarta.

## Idempotencia

Cualquier script de carga debe poder correrse N veces sin duplicar nada: `MERGE` sobre `id` para nodos, `MERGE` sobre el patrón `(a)-[:REL]->(b)` para relaciones. Nunca `CREATE` a secas.

## Pendiente (fuera del alcance de la carga base de ATT&CK)

ATT&CK no declara qué CVE explota cada grupo. Esa relación (`EXPLOITS`, Group/Software → CVE) se construye después con una fuente aparte — candidatos: CVEs mencionados en las descripciones de ATT&CK, o cruce con el catálogo CISA KEV. No se resuelve en la carga inicial.
