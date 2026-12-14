#!/usr/bin/env python3
"""Integracion personalizada de Wazuh -> AEGIS. Wazuh la invoca como:  custom-aegis <archivo_alerta> <api_key> <hook_url> [...]
  api_key  = secreto compartido: con el se firma el cuerpo (HMAC-SHA256, cabecera X-AEGIS-Firma). Debe ser igual a secrets/wazuh_webhook_secret.txt de AEGIS.
  hook_url = https://<aegis>/wazuh/webhook
Solo biblioteca estandar (corre dentro de Wazuh sin instalar nada). Nunca imprime el secreto. Sale con codigo != 0 si falla, y Wazuh lo registra en integrations.log."""
import hashlib, hmac, json, ssl, sys, urllib.error, urllib.request

def main(argv):
    if len(argv) < 4:
        print("uso: custom-aegis <archivo_alerta> <api_key> <hook_url>", file=sys.stderr); return 2
    archivo, secreto, url = argv[1], argv[2], argv[3]
    if not url.startswith(("https://", "http://127.0.0.1", "http://localhost")):
        print("hook_url debe ser https (http solo para localhost)", file=sys.stderr); return 2
    with open(archivo, "rb") as f:
        cuerpo = f.read()
    json.loads(cuerpo)                                                     # falla temprano si no es JSON
    firma = "sha256=" + hmac.new(secreto.encode(), cuerpo, hashlib.sha256).hexdigest()
    req = urllib.request.Request(url, data=cuerpo, method="POST", headers={"Content-Type": "application/json", "X-AEGIS-Firma": firma})
    try:
        with urllib.request.urlopen(req, timeout=20, context=ssl.create_default_context()) as r:
            print(f"AEGIS respondio HTTP {r.status}"); return 0
    except urllib.error.HTTPError as e:
        print(f"AEGIS rechazo la alerta: HTTP {e.code}", file=sys.stderr); return 1
    except Exception as e:
        print(f"no se pudo contactar a AEGIS ({type(e).__name__})", file=sys.stderr); return 1

if __name__ == "__main__":
    sys.exit(main(sys.argv))
