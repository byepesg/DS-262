# AEGIS — grafo de conocimiento (Neo4j)

> **Nota de ubicación.** Esta carpeta es una copia del repositorio
> [`emoritax/aegis`](https://github.com/emoritax/aegis) (el repo activo, con
> historial propio, vive ahí), incluida aquí para que el documento técnico y
> la sustentación de esta materia puedan mostrar el sistema AEGIS completo,
> no solo el módulo de estructuras de datos. **No es lo que se evalúa para
> Estructuras de Datos** — eso es `../src/aegis_ds/` (ver el README del
> proyecto, un nivel arriba). Esta parte (Neo4j, Docker, la carga de
> MITRE ATT&CK) corresponde a la asignatura de Bases de Datos del mismo
> proyecto; se incluye aquí solo como contexto. No se copiaron `secrets/`
> (contraseñas reales) ni `data/raw/` (el JSON de ATT&CK, 53 MB,
> reproducible con `scripts/download_attack.sh`).

Esta parte del repo carga MITRE ATT&CK Enterprise en Neo4j: tácticas, técnicas,
grupos, software y mitigaciones, conectados por `BELONGS_TO`, `USES`,
`MITIGATED_BY` y `SUBTECHNIQUE_OF`. El contrato de IDs compartido con la base
vectorial está en [docs/CONTRATO_IDS.md](docs/CONTRATO_IDS.md) — léelo antes de
tocar el loader.

## Primera vez

```bash
# 1. Descargar el bundle STIX (no se versiona, pesa ~55 MB)
./scripts/download_attack.sh

# 2. Generar la contraseña de Neo4j (no se versiona)
openssl rand -base64 24 | tr -d '/+=' | head -c 24 > secrets/neo4j_password.txt
echo >> secrets/neo4j_password.txt

# 3. Crear la red compartida con el resto de AEGIS (una sola vez por máquina)
docker network create aegis_backend

# 4. Levantar Neo4j
docker compose up -d neo4j

# 5. Cargar los datos (se puede correr cuantas veces se quiera, usa MERGE)
docker compose --profile tools run --rm graph-loader
```

## Por qué la red es `external`

`compose.yml` declara `backend` como red `external: true` con nombre fijo
`aegis_backend`, en vez de dejar que Compose la cree con el nombre por
defecto (`<carpeta>_backend`). Así, cuando el resto del equipo tenga su
propio `compose.yml` (api, qdrant, mongo, redis), basta con que declaren la
misma red externa `aegis_backend` para que todos los contenedores se vean
entre sí por nombre de servicio, aunque hoy vivan en archivos `compose.yml`
distintos. El objetivo final es un solo `compose.yml` con los 8 servicios;
esto es el puente mientras cada pieza se integra.

`docker network create aegis_backend` solo hace falta una vez por máquina —
si la red ya existe, `docker compose up` simplemente la usa.

## Acceso local (desarrollo)

`compose.override.yml` publica `7474` (Neo4j Browser, http://localhost:7474)
y `7687` (bolt) en el host. Compose lo lee automáticamente junto a
`compose.yml`, sin flags adicionales. No está pensado para producción — ahí
Neo4j se queda solo en la red interna, como en el resto de las bases del
proyecto.

## Pruebas

La lógica de parseo del STIX (extracción de IDs oficiales, exclusión de
`revoked`/`deprecated`, inversión de `mitigates`) tiene pruebas unitarias
que no requieren Neo4j ni Docker:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest tests/ -v
```

## Verificar la carga

```bash
docker compose exec neo4j cypher-shell -u neo4j -p "$(cat secrets/neo4j_password.txt)" \
  "MATCH (t:Technique {id: 'T1021.002'})
   OPTIONAL MATCH (t)-[:BELONGS_TO]->(ta:Tactic)
   OPTIONAL MATCH (g)-[:USES]->(t)
   OPTIONAL MATCH (t)-[:MITIGATED_BY]->(m:Mitigation)
   RETURN t.nombre, collect(DISTINCT ta.nombre) AS tacticas,
          count(DISTINCT g) AS actores, collect(DISTINCT m.nombre) AS mitigaciones;"
```

Correr `graph-loader` una segunda vez no debe cambiar los conteos de nodos.

## Pendiente (fuera de esta carga base)

CVE, CWE, Product, DetectionRule (Sigma), D3FEND y la relación `EXPLOITS`
(grupo/software → CVE) — ver la sección "Pendiente" de
[docs/CONTRATO_IDS.md](docs/CONTRATO_IDS.md).
