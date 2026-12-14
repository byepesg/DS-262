#!/usr/bin/env python3
"""Control de calidad de una traduccion EN->ES (campo anchor_en / anchor). Automatico: relacion de longitud, copia sin traducir, repeticiones, y CONSERVACION de terminos tecnicos
(.exe, rutas, CamelCase, SIGLAS, numeros, comandos entre comillas). Deja solo las filas que pasan y muestra una muestra al azar para lectura humana.
Uso: revisar_traduccion.py entrada.jsonl salida_ok.jsonl"""
import json, random, re, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
proteg = re.compile(r"(\b[\w.-]+\.(?:exe|dll|ps1|bat|sys|msi|vbs|js|lnk)\b|[A-Za-z]:\\[\w\\. -]+|\b[A-Z][a-z]+[A-Z]\w*\b|\b[A-Z]{2,}\d*\b|\b\w*\d+\w*\b)")
def pal(t): return len(t.split())
motivos = {"vacia": 0, "relacion_longitud": 0, "copia_ingles": 0, "repeticion": 0, "terminos_perdidos": 0}; ok = []; perdidos_ej = []
for r in rows:
    en, es = r["anchor_en"], r["anchor"]
    if not es.strip(): motivos["vacia"] += 1; continue
    ratio = pal(es) / max(1, pal(en))
    if ratio < 0.55 or ratio > 2.2: motivos["relacion_longitud"] += 1; continue
    if es.strip().lower() == en.strip().lower() and pal(en) > 3: motivos["copia_ingles"] += 1; continue
    if re.search(r"\b(\w+)(\s+\1){2,}", es.lower()): motivos["repeticion"] += 1; continue
    P = {m.group(0) for m in proteg.finditer(en) if len(m.group(0)) > 2}
    if P:
        falt = [p for p in P if p.lower() not in es.lower()]
        if len(falt) / len(P) > 0.34: motivos["terminos_perdidos"] += 1; perdidos_ej.append((en, es, falt)); continue
    ok.append(r)
print(f"filas: {len(rows)} | pasan: {len(ok)} ({len(ok)/len(rows)*100:.1f}%) | descartadas por motivo: {motivos}")
with open(sys.argv[2], "w") as f:
    for r in ok: f.write(json.dumps(r, ensure_ascii=False) + "\n")
random.Random(3).shuffle(ok)
print("\n--- 18 pares al azar de los que PASAN (para lectura humana) ---")
for r in ok[:18]: print(f"EN: {r['anchor_en'][:130]}\nES: {r['anchor'][:130]}\n")
print("--- 5 ejemplos DESCARTADOS por perder terminos tecnicos ---")
for en, es, falt in perdidos_ej[:5]: print(f"EN: {en[:120]}\nES: {es[:120]}\n   perdidos: {falt[:5]}\n")
