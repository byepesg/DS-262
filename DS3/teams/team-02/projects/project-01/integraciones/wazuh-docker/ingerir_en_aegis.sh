#!/usr/bin/env bash
# Hace que AEGIS lea los hallazgos del Wazuh en Docker UNA vez (usa el usuario de solo lectura y verifica la CA). Uso (desde la raiz del repo, con la API en marcha para ver el incidente):
#   bash integraciones/wazuh-docker/ingerir_en_aegis.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
AEGIS_WAZUH_FUENTE=indexer AEGIS_WAZUH_INDEXER_URL=https://127.0.0.1:9200 AEGIS_WAZUH_INDEXER_USUARIO=aegis AEGIS_WAZUH_CA="$PWD/secrets/wazuh_ca.pem" \
AEGIS_WAZUH_VERIFICAR_HOST=0 AEGIS_WAZUH_NIVEL_MIN=0 AEGIS_WAZUH_ESTADO="$PWD/data/wazuh_estado_lab.json" \
.venv/bin/python -I -c "import sys; sys.path.insert(0,'.'); from app import ingesta; ingesta.main()" --una-vez
# VERIFICAR_HOST=0: el certificado del indexer nombra a wazuh.indexer, no a 127.0.0.1; la cadena SI se verifica contra la CA (y solo se permite hacia la propia maquina).
# NIVEL_MIN=0: el inicio de sesion correcto es "informational"; sin el, AEGIS no veria el acceso tras los fallos (la señal clave de la cadena).
