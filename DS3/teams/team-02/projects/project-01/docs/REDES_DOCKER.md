# Redes de Docker

Principio: **cada base de datos vive sola en su propia red interna y la API es el único puente.** Si una base se compromete, no tiene ruta hacia las otras, ni hacia internet, ni hacia el host.

```
                    internet
                       │  (solo la API sale)
                ┌──────┴──────┐
                │  egreso      │ 172.30.9.0/24   ← Modal, API del LLM
                └──────┬──────┘
 red_qdrant ─ qdrant ──┤
 red_mongo  ─ mongo  ──┤        ┌─────────┐
 red_redis  ─ redis  ──┼────────│   API   │──── red_wazuh ──── wazuh.indexer (Wazuh)
 red_neo4j  ─ neo4j ───┤        └─────────┘     (interna, 172.30.5.0/24, nombre fijo aegis_wazuh)
              └ graph-loader (solo ve a Neo4j)
```

| Red | Subred | Interna | Quién está |
|---|---|---|---|
| `red_qdrant` | 172.30.1.0/24 | sí | qdrant, api |
| `red_mongo` | 172.30.2.0/24 | sí | mongo, api |
| `red_redis` | 172.30.3.0/24 | sí | redis, api |
| `red_neo4j` | 172.30.4.0/24 | sí | neo4j, api, graph-loader |
| `red_wazuh` (`aegis_wazuh`) | 172.30.5.0/24 | sí | api, wazuh.indexer |
| `egreso` | 172.30.9.0/24 | **no** | solo api |
| `dev` | 172.30.10.0/24 | no | solo con `compose.dev.yml`: publica puertos en `127.0.0.1` |

- Las subredes son fijas y fuera de `docker0` (172.17), de los puentes que ya usa la máquina (172.18 a 172.20) y de la LAN, para que no choquen. Cada puente tiene nombre propio (`br-ae-qdrant`, `br-ae-mongo`…), útil para reglas del cortafuegos del host.
- **Qué NO puede hacer una base:** hablar con otra (qdrant no ve a mongo, etc.), salir a internet, ni ser alcanzada desde fuera. En producción (`compose.yml` sin `compose.dev.yml`) no se publica ningún puerto.
- **Lo que sí ve la API:** todas las bases (necesita cada una), Wazuh en solo lectura y la salida a internet para Modal y el LLM. Por eso la API es la pieza más delicada: usuario sin privilegios, sistema de archivos de solo lectura y capacidades quitadas (ya está en el compose).
- **Wazuh:** su indexer se une a `aegis_wazuh` desde `integraciones/wazuh-docker/docker-compose.override.yml`. Con la API en contenedor, `AEGIS_WAZUH_INDEXER_URL=https://wazuh.indexer:9200` verifica el certificado con su nombre real (no hace falta `AEGIS_WAZUH_VERIFICAR_HOST=0`, que solo se usa cuando la API corre en el host).
- **Orden de arranque:** AEGIS primero (crea `aegis_wazuh`) y luego Wazuh; o a mano: `docker network create --internal --subnet 172.30.5.0/24 aegis_wazuh`.

## Cómo comprobarlo
```bash
docker compose -f compose.yml config -q                                  # el archivo es válido (no necesita el demonio)
docker network ls --filter label=com.aegis.zona                          # las redes de AEGIS, con su zona
docker exec aegis-qdrant-1 sh -c 'getent hosts mongo || echo "qdrant no ve a mongo (correcto)"'
docker exec aegis-mongo-1 sh -c 'timeout 3 wget -qO- http://example.com || echo "mongo no sale a internet (correcto)"'
```
**Estado de la verificación:** la estructura (qué servicio está en qué red, y que las internas son internas) se validó con `docker compose config` en el compose de AEGIS y en el de Wazuh. **Los dos últimos comandos (aislamiento real en ejecución) no se han corrido**: el usuario que hizo estos cambios no tenía acceso al demonio de Docker. Corrélos al levantar el stack.

## Lo que falta (y por qué no está)
- **Filtro de salida de la API:** hoy la API puede llegar a cualquier destino de internet. Lo estricto sería un proxy con lista de destinos permitidos (Modal, el proveedor del LLM). Es el siguiente paso si esto se despliega fuera del laboratorio.
- **TLS entre contenedores:** el tráfico dentro de cada red interna va sin cifrar. Aceptable en un host único; no si las redes cruzaran máquinas.
