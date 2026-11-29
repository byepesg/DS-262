# Contrato de ids y nombres de campos — AEGIS

Este documento es el acuerdo entre quien hace Neo4j, Qdrant, MongoDB y Redis.
Si algo cambia, se cambia aquí primero.

## Regla única

Cada entidad se identifica por **el id oficial de su fuente**, en mayúsculas y sin espacios.
La llave entre bases es el par `(tipo, entity_id)`. No se inventan ids propios.

| tipo | Formato | Ejemplo | Fuente |
|---|---|---|---|
| `Tactic` | `TA####` | `TA0008` | ATT&CK |
| `Technique` | `T####` o `T####.###` | `T1021.002` | ATT&CK |
| `Group` | `G####` | `G0016` | ATT&CK |
| `Software` | `S####` | `S0029` | ATT&CK |
| `Mitigation` | `M####` (ATT&CK) o `D3-XXXX` (D3FEND) | `M1049`, `D3-FAPA` | ATT&CK / D3FEND |
| `CVE` | `CVE-AAAA-NNNN` | `CVE-2024-3400` | NVD |
| `CWE` | `CWE-N` | `CWE-79` | MITRE |
| `DetectionRule` | UUID del campo `id` de la regla | (UUID de Sigma) | Sigma |
| `Product` | `vendor:producto` en minúsculas | `paloaltonetworks:pan-os` | CPE |

El id de STIX (`attack-pattern--uuid`) NO es la llave. Se puede guardar como `stix_id`.

## Cómo se aplica en cada base

- **Neo4j:** cada nodo tiene la propiedad `id` con el valor de la tabla. Constraint de unicidad por etiqueta.
- **Qdrant:** el payload lleva `entity_id` y `tipo`. El id del punto debe ser UUID (Qdrant no acepta `T1566`):
  `uuid5(NAMESPACE_AEGIS, f"{entity_id}#{n_fragmento}")`. Es determinista: reingestar actualiza, no duplica.
- **MongoDB:** `_id` normal (ObjectId). Las referencias a entidades usan los mismos valores
  (`technique_id`, `cve_ids`). En `alerts`, `wazuh_finding_id` lleva índice único.
- **Redis:** `cache:{sha256(alerta normalizada)}`, `session:{id}`, `ratelimit:{usuario}`.

## Nombres de campos

Español, minúsculas, guion bajo. Igual en todas las bases.

`entity_id`, `tipo`, `nombre`, `descripcion`, `cvss`, `epss`, `en_kev`, `fecha`, `fuente`, `stix_id`.

## Reglas de ingesta

1. **Versión de ATT&CK fija:** **Enterprise ATT&CK 20.1** (publicada 2026-11-05, verificada en `mitre-attack/attack-stix-data`).
   Solo el dominio Enterprise (no ICS ni Mobile). Todos cargan exactamente esta versión.
   Si alguien quiere subir de versión, se avisa y se recarga todo.
2. **Excluir técnicas revocadas o deprecadas** (`revoked: true` o `x_mitre_deprecated: true` en STIX).
   Si entran, el grafo y Qdrant quedan con entidades que ya no existen.
3. Normalizar antes de guardar: `strip()` y mayúsculas (salvo `Product` y `DetectionRule`, que van en minúsculas).
   Implementación de referencia: `vector/ids.py` (`normalizar_id`, `punto_id`), con tests en `tests/test_ids.py`.
4. La ingesta debe ser idempotente: correrla dos veces deja el mismo estado.
