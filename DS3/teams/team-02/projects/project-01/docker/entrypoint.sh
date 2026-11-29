#!/bin/sh
# Lee las credenciales de Modal de los secretos montados (no van en variables del compose ni en la imagen) y arranca la API.
[ -r /app/secrets/modal_token_id.txt ] && export MODAL_TOKEN_ID="$(cat /app/secrets/modal_token_id.txt)"
[ -r /app/secrets/modal_token_secret.txt ] && export MODAL_TOKEN_SECRET="$(cat /app/secrets/modal_token_secret.txt)"
exec python -I -c "import sys; sys.path.insert(0,'/app'); import uvicorn; uvicorn.run('app.api:app', host='0.0.0.0', port=8000, proxy_headers=False)"
