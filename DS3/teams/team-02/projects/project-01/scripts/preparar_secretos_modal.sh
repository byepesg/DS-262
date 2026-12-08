#!/bin/sh
# Copia el token de Modal de ~/.modal.toml a secrets/ (modo 600) para que la API en Docker pueda llamar a Modal. NO imprime el token.
# Uso (desde ~/aegis):  sh scripts/preparar_secretos_modal.sh
set -e
cd "$(dirname "$0")/.."
python3 - <<'PY'
import tomllib, os, pathlib
d = tomllib.loads((pathlib.Path.home() / ".modal.toml").read_text())
perfil = next((v for v in d.values() if isinstance(v, dict) and v.get("active")), None) or next(v for v in d.values() if isinstance(v, dict))
for nombre, clave in (("modal_token_id.txt", "token_id"), ("modal_token_secret.txt", "token_secret")):
    p = pathlib.Path("secrets") / nombre
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600); os.write(fd, perfil[clave].encode()); os.close(fd)
print("listo: secrets/modal_token_id.txt y secrets/modal_token_secret.txt (modo 600)")
PY
