#!/usr/bin/env bash
# Crea en el indexer de Wazuh un usuario de SOLO LECTURA para AEGIS (rol aegis_lectura: hallazgos y eventos, nada mas) y deja su clave y la CA en secrets/.
# Verifica el certificado de verdad (--cacert + --resolve): no usa curl -k. Uso (desde la raiz del repo):  bash integraciones/wazuh-docker/crear_usuario_aegis.sh
set -euo pipefail
DEST="${WAZUH_DIR:-$HOME/sdd/wazuh-aegis}"; SN="$DEST/wazuh-docker/single-node"; RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"; mkdir -p "$RAIZ/secrets"
docker exec single-node-wazuh.manager cat /etc/wazuh-manager/certs/root-ca.pem > "$RAIZ/secrets/wazuh_ca.pem"; chmod 644 "$RAIZ/secrets/wazuh_ca.pem"
ADMIN=$(grep '^WAZUH_INDEXER_ADMIN_PASSWORD=' "$SN/config/credentials/indexer.env" | cut -d= -f2-); NUEVA=$(openssl rand -hex 24)
umask 077; printf '%s' "$NUEVA" > "$RAIZ/secrets/wazuh_indexer_password.txt"
C=(curl -s --cacert "$RAIZ/secrets/wazuh_ca.pem" --resolve wazuh.indexer:9200:127.0.0.1 -H 'Content-Type: application/json'); U=https://wazuh.indexer:9200/_plugins/_security/api
"${C[@]}" -u "admin:$ADMIN" -X PUT $U/roles/aegis_lectura -d '{"cluster_permissions":["cluster_composite_ops_ro"],"index_permissions":[{"index_patterns":["wazuh-findings-v5*",".ds-wazuh-findings-v5*","wazuh-events-v5*",".ds-wazuh-events-v5*"],"allowed_actions":["read","indices:data/read/*"]}]}'; echo
"${C[@]}" -u "admin:$ADMIN" -X PUT $U/internalusers/aegis -d "{\"password\":\"$NUEVA\",\"description\":\"AEGIS: solo lectura de hallazgos y eventos\"}"; echo
"${C[@]}" -u "admin:$ADMIN" -X PUT $U/rolesmapping/aegis_lectura -d '{"users":["aegis"]}'; echo
echo "Prueba (debe contar hallazgos y NEGAR escribir):"
"${C[@]}" -u "aegis:$NUEVA" "https://wazuh.indexer:9200/wazuh-findings-v5-*/_count"; echo
"${C[@]}" -u "aegis:$NUEVA" -X POST "https://wazuh.indexer:9200/wazuh-findings-v5-security/_doc" -d '{"x":1}' | head -c 120; echo
