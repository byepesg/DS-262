#!/usr/bin/env bash
# Despliega un Wazuh 5.0 (single-node, Docker) listo para AEGIS. Reproduce, paso a paso, lo que se hizo a mano y se verificó el 2026-11-27.
# NO necesita sudo: lo que exige root (generar certificados, dar permisos) corre DENTRO de un contenedor del propio Wazuh.
# Uso:  bash integraciones/wazuh-docker/desplegar.sh        (variable opcional WAZUH_DIR, por defecto ~/sdd/wazuh-aegis)
# Nota honesta: cada comando se ejecutó y verificó por separado; este script, completo, no se volvió a correr de principio a fin.
set -euo pipefail
TAG="${WAZUH_TAG:-v5.0.0-rc2}"; IMG="${TAG#v}"                 # 5.0.0-rc2 es la ultima version publicada (candidata, no final)
DEST="${WAZUH_DIR:-$HOME/sdd/wazuh-aegis}"; AQUI="$(cd "$(dirname "$0")" && pwd)"
LIBRE_GB=$(df -BG --output=avail "$(dirname "$DEST")" | tail -1 | tr -dc 0-9)
[ "$LIBRE_GB" -ge 20 ] || { echo "Faltan GB libres en $(dirname "$DEST") (hay $LIBRE_GB, se piden 20; la guia oficial pide 50)"; exit 1; }
[ "$(cat /proc/sys/vm/max_map_count)" -ge 262144 ] || { echo "vm.max_map_count < 262144: ejecuta  sudo sysctl -w vm.max_map_count=262144"; exit 1; }
mkdir -p "$DEST/data/indexer" && chmod 777 "$DEST/data/indexer"; cd "$DEST"
[ -d wazuh-docker ] || git clone --depth 1 --branch "$TAG" https://github.com/wazuh/wazuh-docker.git
cd wazuh-docker/single-node
[ -f wazuh-certs-tool.sh ] || { curl -fsS -o wazuh-certs-tool.sh "https://packages-staging.xdrsiem.wazuh.info/pre-release/5.x/installation-assistant/wazuh-certs-tool-${IMG}.sh"; chmod +x wazuh-certs-tool.sh; }
cat > config.yml <<'YML'
nodes:
  indexer:
    - name: wazuh.indexer
      dns: "wazuh.indexer"
  manager:
    - name: wazuh.manager
      ip: "127.0.0.1"
      dns:
        - "wazuh.manager"
  dashboard:
    - name: wazuh.dashboard
      dns: "wazuh.dashboard"
YML
docker pull -q "wazuh/wazuh-manager:$IMG" >/dev/null
RAIZ="$(cd .. && pwd)"
en_root() { docker run --rm --user 0 --entrypoint bash -v "$RAIZ":/r -w /r/single-node "wazuh/wazuh-manager:$IMG" -c "$1"; }   # root de CONTENEDOR, no de tu maquina
[ -d config/root-ca ] || en_root 'bash ../tools/utils/deployment/certificates-conf.sh --cert --copy --priv --agent-san 127.0.0.1 --api-san 127.0.0.1'
[ -d config/credentials ] || en_root 'bash ../tools/utils/deployment/credentials-conf.sh'
# Compose corre como tu usuario: necesita poder ver las credenciales (grupo 101, como los certificados)
en_root 'chown -R 1000:101 config/credentials && chmod 750 config/credentials && chmod 640 config/credentials/*.env'
cp "$AQUI/docker-compose.override.yml" ./docker-compose.override.yml
sed -i "s#/home/maracuyaa/sdd/wazuh-aegis#$DEST#" docker-compose.override.yml
docker compose up -d
echo "Esperando a que el manager este sano..."; until [ "$(docker inspect -f '{{.State.Health.Status}}' single-node-wazuh.manager 2>/dev/null)" = healthy ]; do sleep 5; done
# El manager descarga por defecto el catalogo de vulnerabilidades (~10 GB en el volumen de cola). AEGIS no lo usa: se desactiva y se borra el feed.
docker exec single-node-wazuh.manager sh -c 'cp -n /etc/wazuh-manager/wazuh-manager.conf /etc/wazuh-manager/wazuh-manager.conf.original; sed -i "/<vulnerability-detection>/,/<\/vulnerability-detection>/ s#<enabled>yes</enabled>#<enabled>no</enabled>#" /etc/wazuh-manager/wazuh-manager.conf'
docker restart single-node-wazuh.manager >/dev/null; sleep 40
docker exec single-node-wazuh.manager sh -c 'rm -rf /var/wazuh-manager/queue/vd/feed/*' || true
echo "Listo. Dashboard: https://127.0.0.1  (usuario admin; clave:  grep ^WAZUH_INDEXER_ADMIN_PASSWORD= $DEST/wazuh-docker/single-node/config/credentials/indexer.env )"
echo "Siguiente: bash integraciones/wazuh-docker/crear_usuario_aegis.sh   y luego   bash integraciones/wazuh-docker/agente_y_eventos.sh"
