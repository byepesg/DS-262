#!/bin/bash
# Sincroniza el repositorio del grafo (Neo4j, de Esteban) con ~/aegis/grafo: clona la primera vez y despues hace pull.
# SOLO LECTURA: el repositorio (emoritax/aegis) es PRIVADO; funciona mientras `gh` tenga sesion iniciada (git usa su credencial por HTTPS). El script nunca hace commit ni push. Alternativa de minimo privilegio: URL SSH + llave de despliegue ~/.ssh/aegis_grafo_ro (la agrega un admin del repo). 'pull --ff-only' no pisa cambios locales ni mezcla historias.
# Uso:  REPO=git@github.com:DUENO/REPO.git bash scripts/sincronizar_grafo.sh      (o guarda REPO en ~/aegis/grafo.repo y corre sin variables)
set -euo pipefail
DEST="$HOME/aegis/grafo"; LLAVE="$HOME/.ssh/aegis_grafo_ro"; ARCH="$HOME/aegis/grafo.repo"
REPO="${REPO:-$( [ -f "$ARCH" ] && cat "$ARCH" || echo https://github.com/emoritax/aegis.git )}"
[ -n "$REPO" ] || { echo "Falta la URL SSH del repositorio: REPO=git@github.com:dueno/repo.git bash $0"; exit 1; }
echo "$REPO" > "$ARCH"
case "$REPO" in git@*|ssh://*) [ -f "$LLAVE" ] || { echo "URL SSH pero no existe la llave $LLAVE"; exit 1; }; export GIT_SSH_COMMAND="ssh -i $LLAVE -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new";; esac
if [ -d "$DEST/.git" ]; then
  echo "Actualizando $DEST"; git -C "$DEST" fetch --prune origin; git -C "$DEST" pull --ff-only
else
  echo "Clonando en $DEST"; git clone "$REPO" "$DEST"
fi
echo "Listo. Ultimo commit:"; git -C "$DEST" log -1 --format='%h %ad %an  %s' --date=short
