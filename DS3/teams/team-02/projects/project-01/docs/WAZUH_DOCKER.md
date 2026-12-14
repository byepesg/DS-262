# Wazuh 5.0 en Docker para AEGIS

Cómo se levantó un Wazuh 5.0 real (single-node, Docker) para alimentar a AEGIS, qué se verificó con datos reales y las trampas que se encontraron. Todo se hizo el **2026-11-27** con la versión **`5.0.0-rc2`** (la última publicada; **no hay versión final todavía**, así que campos y retenciones pueden cambiar).

## Reproducirlo
```bash
bash integraciones/wazuh-docker/desplegar.sh          # clona wazuh-docker v5.0.0-rc2, genera certificados y credenciales, levanta indexer + manager + dashboard
bash integraciones/wazuh-docker/crear_usuario_aegis.sh   # usuario de SOLO LECTURA del indexer para AEGIS (rol aegis_lectura) + la CA en secrets/
bash integraciones/wazuh-docker/agente_y_eventos.sh      # agente en Docker + 28 líneas de auth.log realistas (12 fallos SSH, acceso, sudo, usuario nuevo)
bash integraciones/wazuh-docker/ingerir_en_aegis.sh      # AEGIS lee los hallazgos una vez
```
Requisitos: Docker, ~20 GB libres (la guía oficial pide 50), `vm.max_map_count >= 262144` (en Arch ya viene en 1048576). Los datos y el repo de Wazuh van a `~/sdd/wazuh-aegis` (variable `WAZUH_DIR`) para no llenar `/`. Los scripts reproducen lo que se hizo a mano y se verificó **paso por paso**; el script `desplegar.sh` completo no se volvió a ejecutar de principio a fin.

## Qué se verificó con Wazuh real
- **La canalización completa funciona:** 28 líneas de `/var/log/auth.log` del agente → 28 eventos normalizados (integración `system-auth`) → **27 hallazgos** generados por las reglas Sigma reales de Wazuh → AEGIS los leyó y formó **un incidente** (riesgo 77, etapas Acceso inicial → Acceso a credenciales → Escalada de privilegios, con el bono de «muchos fallos y luego acceso»).
- **Cada línea es un hallazgo suelto**, sin conteo ni correlación (24 «Failed authentication attempt», 1 «Successful user authentication», 1 «Sudo command executed», 1 «New user account labtest created»). Es la limitación de Wazuh 5.0 que AEGIS cubre.
- **`event.index` + `event.doc_id` resuelven al evento original** con `_mget` (5 de 5 encontrados): proceso, usuario, IP. Antes estaba sin verificar.
- **`wazuh.agent.name` existe** en hallazgos y eventos (`aegis-lab-agent`), junto con `wazuh.agent.host.hostname` y `wazuh.agent.id`. Antes estaba sin verificar.
- **El hallazgo ya trae `event.original`** (la línea de log tal cual) y `event.start` (cuándo pasó) distinto de `@timestamp` (cuándo se procesó).
- **Sin `source.ip` en los hallazgos posteriores al acceso** (sudo, usuario nuevo): igual que en el laboratorio de la prueba técnica. Por eso AEGIS une también por cuenta.
- **El inicio de sesión correcto es `informational`.** Con el nivel mínimo por defecto de AEGIS (3) se descarta y se pierde la señal clave de la cadena; para estas pruebas se usa `AEGIS_WAZUH_NIVEL_MIN=0`.
- **Usuario de solo lectura:** el rol `aegis_lectura` lee hallazgos y eventos; el indexer le **niega** escribir y listar índices (comprobado). El certificado se verifica contra la CA de Wazuh.

## Trampas que aparecieron (y cómo se resolvieron)
| Trampa | Qué pasó | Solución |
|---|---|---|
| Herramienta de certificados exige root | `This script must be run as root` | Se corre **dentro de un contenedor** del propio Wazuh (root de contenedor, sin `sudo` en tu máquina) |
| Credenciales ilegibles para Compose | `credentials-conf.sh` las deja `root:root 600`; Compose (tu usuario) no puede verlas | `chown 1000:101` y modo `640` (grupo 101, como los certificados) |
| **El manager llenó el disco** | Descarga el catálogo de vulnerabilidades: `queue/vd/feed` = **9,9 GB** en un volumen de `/` | AEGIS no lo usa: se desactiva `<vulnerability-detection>` en `wazuh-manager.conf` y se borra el feed. `/` pasó de 96 % a 84 % |
| Certificado del indexer sin IP | Está emitido para `wazuh.indexer`, no para `127.0.0.1` | La cadena se verifica contra la CA; solo se relaja el nombre, y únicamente hacia la propia máquina (`AEGIS_WAZUH_VERIFICAR_HOST=0`) |
| Puertos abiertos a todas las interfaces | El compose oficial publica 1514, 1515, 1517, 55000 y 443 en `0.0.0.0` | `docker-compose.override.yml` los deja en `127.0.0.1` y expone el 9200 solo ahí |
| Imagen del agente sin `hostname` | Las líneas de log salían sin nombre de equipo | El generador de eventos escribe el nombre a mano |
| `docker compose exec` se come el script | Lee la entrada estándar | `</dev/null` en cada `exec` |

## Lo que dice la documentación (y no verificamos)
- Eventos `wazuh-events-v5-*`: borrado tras **1 hora** de edad mínima, y solo cuando el flujo da la vuelta (20 GB o 200 millones de documentos); los hallazgos duran **90 días** ([Wazuh indices, 5.0-rc](https://documentation.wazuh.com/5.0-rc/user-manual/wazuh-indexer/wazuh-indexer-indices.html)). En un laboratorio pequeño los eventos no se borran; en producción sí. **Consecuencia de diseño:** el contexto del evento hay que capturarlo **al llegar el hallazgo**, no semanas después. Esto aún **no está implementado** en AEGIS (hoy solo se verificó que el `mget` funciona).
- Esa página no documenta `event.doc_id` ni `event.index` en los hallazgos (solo en `wazuh-active-responses`); los verificamos con datos reales, no con la documentación.
- Despliegue: [Wazuh Docker deployment, 5.0-rc](https://documentation.wazuh.com/5.0-rc/deployment-options/docker/wazuh-container.html) y el repo [wazuh/wazuh-docker](https://github.com/wazuh/wazuh-docker) (etiqueta `v5.0.0-rc2`).
