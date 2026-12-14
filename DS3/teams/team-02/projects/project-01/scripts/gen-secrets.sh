#!/usr/bin/env bash
# Genera los secretos locales si no existen (nunca sobrescribe).
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p secrets
for nombre in qdrant_api_key mongo_root_password mongo_app_password redis_password neo4j_password; do
  f="secrets/${nombre}.txt"
  if [ -e "$f" ]; then
    echo "ya existe: $f"
  else
    # hex: sin caracteres que rompan URLs ni shells
    openssl rand -hex 32 | tr -d '\n' > "$f"
    # 644: el contenedor corre con otro uid y debe poder leer el bind mount.
    # La carpeta secrets/ queda 700, asi que solo tu usuario entra al host.
    chmod 644 "$f"
    echo "creado:   $f"
  fi
done
chmod 700 secrets
