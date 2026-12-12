#!/bin/bash
# Guarda la respuesta copiada como alertas_normalizadas.json si es JSON valido con 120 elementos en orden.
d="$(dirname "$0")"; tmp=$(mktemp); wl-paste --no-newline > "$tmp"
python3 - "$tmp" "$d/alertas_normalizadas.json" <<'P'
import json, sys
try: a = json.load(open(sys.argv[1]))
except Exception as e: sys.exit(f"No es JSON valido: {str(e)[:90]}")
ok = len(a) == 120 and [x.get('i') for x in a] == list(range(120)) and all(x.get('consulta') for x in a)
print(f"{len(a)} elementos | orden e indices correctos: {ok}")
if not ok: sys.exit("No se guarda: deben ser 120 elementos con i = 0..119 y consulta no vacia.")
json.dump(a, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1); print("Guardado:", sys.argv[2])
P
rm -f "$tmp"
