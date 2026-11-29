#!/usr/bin/env bash
# Descarga el bundle oficial STIX de MITRE ATT&CK Enterprise.
# El JSON no se versiona en git (pesa ~55 MB): este script lo reproduce.
set -euo pipefail

VERSION="${1:-20.1}"
OUT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/data/raw"
OUT_FILE="${OUT_DIR}/enterprise-attack-${VERSION}.json"
URL="https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack-${VERSION}.json"

mkdir -p "${OUT_DIR}"
echo "Descargando ATT&CK Enterprise ${VERSION}..."
curl -fsS -o "${OUT_FILE}" "${URL}"
echo "Guardado en ${OUT_FILE}"
