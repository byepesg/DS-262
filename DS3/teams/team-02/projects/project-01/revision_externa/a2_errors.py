import json,pickle
from pathlib import Path
R=Path('.')
ch=[json.loads(l) for l in open(R/'data/chunks_attack.jsonl')]
nom={c['entity_id']:c['nombre'] for c in ch if c['tipo']=='Technique'}
OP=json.load(open(R/'tests/espanol/consultas_operador.json'))
out=pickle.load(open(R/'revision_externa/ranks_op.pkl','rb'))
fam=lambda e:e.split('.')[0]
import sys
modo=sys.argv[1]
for i,(a,(r,s)) in enumerate(zip(OP,out)):
    p=r.index(a['tecnica'])+1 if a['tecnica'] in r else None
    ok = (p is not None and p>10) or p is None if modo=='miss' else (p is not None and 1<p<=10)
    if not ok: continue
    print(f"[{i}] {a['tipo']} gold={a['tecnica']} {nom[a['tecnica']]} rank={p} famtop10={any(fam(e)==fam(a['tecnica']) for e in r[:10])}")
    print("   Q:",a['consulta'])
    print("   top:", "; ".join(f"{e} {nom[e]}" for e in r[:5]))
