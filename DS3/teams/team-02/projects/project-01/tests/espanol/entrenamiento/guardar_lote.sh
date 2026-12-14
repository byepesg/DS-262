#!/bin/bash
# Guarda la respuesta de DeepSeek (que tienes copiada) como lote N, si es JSON valido y de las tecnicas pedidas:  bash guardar_lote.sh 3
d="$(dirname "$0")"; n=$(printf '%02d' "$1"); tmp=$(mktemp)
wl-paste --no-newline > "$tmp"
python3 - "$tmp" "$d/tecnicas_lote_$n.json" "$d/lote_$n.json" <<'P'
import json, sys, collections
try: a = json.load(open(sys.argv[1]))
except Exception as e: sys.exit(f"No es JSON valido: {str(e)[:90]}. Copia solo el arreglo [...] completo.")
pedidas = {t['id'] for t in json.load(open(sys.argv[2]))}
bad = [x for x in a if x.get('tecnica') not in pedidas or x.get('tipo') not in ('breve','detallada') or not x.get('consulta')]
c = collections.Counter(x['tecnica'] for x in a); faltan = [t for t in pedidas if c[t] < 2]
print(f"{len(a)} consultas, {len(c)}/{len(pedidas)} tecnicas | invalidas: {len(bad)} | con menos de 2: {len(faltan)}")
if bad: sys.exit("Hay elementos fuera de la lista o mal formados; no se guarda.")
json.dump(a, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1); print("Guardado:", sys.argv[3])
if faltan: print("OJO: faltan consultas para", faltan[:8], "(se puede completar despues)")
P
rm -f "$tmp"
