# Integración con Wazuh

## ¿No es tonto, si Wazuh ya trae una técnica MITRE?
No, pero tampoco hay que venderlo como magia. Lo que pasa realmente:

- **Si la alerta trae `rule.mitre.id` válido, AEGIS usa ESA técnica y no busca nada** (`tecnica_origen: "wazuh"`). No se compite con Wazuh ni se gasta una consulta al modelo.
- Lo que AEGIS aporta **encima** de ese ID: contexto del grafo (grupos y software que la usan, mitigaciones, ruta a mitigación), **priorización** por urgencia (nivel de la regla, CVSS si hay CVE), y una cola ordenada para el analista.
- **Cuando la alerta NO trae técnica** (muchas reglas, sobre todo las propias o de decodificadores genéricos, no tienen `mitre`), AEGIS la **busca por semántica** a partir de la descripción y el log (`tecnica_origen: "aegis-semantico"`). Esto es una *sugerencia* con la precisión medida del buscador (≈64 % top-10 a nivel de oración en datos externos independientes; ver `BUSQUEDA_EXPERIMENTOS.md`), **no un veredicto**.
- Los IDs de Wazuh que no existen en ATT&CK 20.1 (mapeos viejos o mal escritos) se **descartan y se guardan aparte** (`tecnicas_descartadas`) en vez de contaminar el grafo.
- **Lo que NO hay todavía:** KEV y EPSS (solo se usa el CVSS que traiga la alerta), CVE enriquecidos desde NVD y reglas Sigma/D3FEND en el grafo. Dependen de la ingesta pendiente.

## Esquema real de Wazuh 5.0 (verificado)
Sacado de 8 findings reales del laboratorio (`tests/findings_wazuh5_reales.json`, índice `wazuh-findings-v5-*`). **Esto corrige lo que se asumía antes (formato 4.x):**
- Las alertas de 4.x ahora son **findings** en `wazuh-findings-v5-<categoría>`; los eventos están en `wazuh-events-v5-<categoría>`. En 5.0 **no hay `alerts.json`**, así que la vía `archivo` solo sirve para copias exportadas; la vía principal es el `indexer`.
- `wazuh.rule.level` es una **etiqueta** (`informational|low|medium|high|critical`), no un número. Se mapea a la escala 0-15 (2, 4, 7, 11, 14).
- Técnica y táctica: `wazuh.rule.mitre.technique.id` y `wazuh.rule.mitre.tactic.id` (listas). Además `wazuh.rule.id` (UUID), `wazuh.rule.title`, `wazuh.integration.name`, `source.ip`, `user.name`, `event.action`, `event.start` (cuándo pasó) y `@timestamp` (cuándo se procesó).
- Sin verificar todavía: `wazuh.agent.name` (lo usa tu `risk_score.py` del laboratorio pero no aparece en esos 8 findings), `event.outcome` y `user.target.name`.

## Tres formas de conectarlo (a cualquier Wazuh: Docker o servidor)
| Vía | Cuándo usarla | Configuración |
|---|---|---|
| `indexer` | Tienes acceso HTTPS al Wazuh indexer (OpenSearch) | `AEGIS_WAZUH_FUENTE=indexer`, `AEGIS_WAZUH_INDEXER_URL`, usuario+contraseña (`AEGIS_WAZUH_INDEXER_USUARIO` y `secrets/wazuh_indexer_password.txt`) **o** token (`AEGIS_WAZUH_INDEXER_TOKEN`), `AEGIS_WAZUH_CA` (certificado de la CA; `AEGIS_WAZUH_VERIFICAR_TLS=0` solo para pruebas) |
| `archivo` | AEGIS corre en el mismo servidor o monta el volumen de Docker | `AEGIS_WAZUH_FUENTE=archivo`, `AEGIS_WAZUH_ARCHIVO=/var/ossec/logs/alerts/alerts.json` |
| `webhook` | Wazuh empuja cada alerta (sin que AEGIS entre a Wazuh) | Instalar `integraciones/wazuh/custom-aegis*` en el manager y pegar `ossec-integracion.xml`; crear `secrets/wazuh_webhook_secret.txt` con el mismo secreto que `<api_key>` |

Las dos primeras las ejecuta el proceso `app/ingesta.py` (`... ingesta.main()`, `--una-vez` para probar); el webhook lo recibe la API (`POST /wazuh/webhook`). Ajustes: `AEGIS_WAZUH_NIVEL_MIN` (3), `AEGIS_WAZUH_CADA` (30 s), `AEGIS_WAZUH_LOTE` (200), `AEGIS_WAZUH_SEMANTICO` (1; 0 = no buscar por semántica), `AEGIS_WAZUH_ESTADO` (punto de lectura).

## Cómo funciona por dentro
1. **Fuente** → alerta cruda. El indexer pagina con `search_after` y recuerda la última marca de tiempo **y los IDs ya vistos** (no pierde eventos con la misma marca). El archivo recuerda el desplazamiento y el inodo (detecta rotación) y deja intactas las líneas a medio escribir.
2. **Normalizar** → hallazgo: nivel, técnicas válidas, CVE, CVSS, agente, huella estable si no hay ID.
3. **Cola** (aegis.ds `Queue`, orden de llegada) → **heap** (`PriorityQueue`, urgencia): lo más urgente se procesa primero aunque llegue después; lo que no cabe en el lote vuelve a la cola sin perderse.
4. **Resolver técnica** (Wazuh o semántica; tope por ciclo para no gastar la cuota de Modal) → **guardar** en MongoDB `alerts` (el índice único de `wazuh_finding_id` impide procesar dos veces).
5. `GET /alertas` las lista por puntaje.

## Seguridad
- El webhook **exige firma HMAC-SHA256** (comparación en tiempo constante) y está **deshabilitado (503) si no hay secreto**; tope de 256 KB; las firmas inválidas se registran en `audit_logs`.
- Los errores de las fuentes **no incluyen credenciales** (hay pruebas que lo verifican).
- El script de Wazuh solo acepta `https` (o `http` a localhost).
- **Falta:** el webhook va por HTTP simple hasta que se ponga el proxy Nginx con TLS; no lo expongas fuera de una red de confianza hasta entonces. La firma protege la autenticidad, no la confidencialidad.

## Lo que está probado y lo que NO
- **Probado (20 + 6 pruebas automáticas, 109 en total con las estructuras de datos; `wazuh.py` con 95 % de cobertura):** normalización con alertas sintéticas en formato 4.x, técnicas inválidas, paginación del indexer contra un servidor simulado, rotación de archivos, errores sin filtrar secretos, firma, prioridad y duplicados, y el script real de Wazuh contra un servidor local.
- **NO probado contra un Wazuh vivo.** No había ninguno ni un `alerts.json` real en esta máquina. Las alertas de prueba las escribí yo a partir del formato documentado de Wazuh 4.x; puede haber campos que difieran en tu versión.
- **Wazuh 5.x / WCS:** los nombres alternativos de campos (estilo ECS: `event.severity`, `threat.technique.id`, `host.name`…) son un **mejor esfuerzo sin verificar**. Se pueden cambiar sin tocar código (`campos=` en `normalizar`), pero hay que mirar una alerta real de tu versión primero.
- La vía `indexer` usa `POST /<índice>/_search`; el índice por defecto `wazuh-alerts-*` y el campo de tiempo `timestamp` pueden ser distintos en 5.x (`AEGIS_WAZUH_INDICE`, `AEGIS_WAZUH_CAMPO_TIEMPO`).
- **Primer paso recomendado:** con tu Wazuh del laboratorio, `AEGIS_WAZUH_FUENTE=archivo` apuntando a una copia de `alerts.json` y `ingesta.main()` con `--una-vez`; revisa `/alertas` y los contadores impresos.
