import json,glob,collections,re
from pathlib import Path
R=Path('.')
ch=[json.loads(l) for l in open(R/'data/chunks_attack.jsonl')]
nom={c['entity_id']:c['nombre'] for c in ch if c['tipo']=='Technique'}
ents=json.load(open(R/'colab/bundle_q/ents.json')); print('ents',len(ents),len(set(ents)),set(ents)==set(nom))
OP=json.load(open(R/'tests/espanol/consultas_operador.json')); AL=json.load(open(R/'tests/espanol/alertas_deepseek.json'))
ex={a['tecnica'] for a in OP}; exal={a['tecnica'] for a in AL}
print('exam op tecnicas',len(ex),'alertas',len(exal),'solape op-alertas',len(ex&exal))
print('gold no en ents',[e for e in ex|exal if e not in nom])
tr=[json.loads(l) for l in open(R/'data/ft/train_op10.jsonl')]
print('train_op10',len(tr),tr[0].keys())
tt=collections.Counter(r['tecnica'] for r in tr)
print('exam tecnicas en train_op10:',len(ex&set(tt)), 'alertas techs en train',len(exal&set(tt)))
fam=lambda e:e.split('.')[0]
trf={fam(t) for t in tt}
print('exam tecnicas con hermanos/padre en train:',sum(fam(e) in trf for e in ex),'/',len(ex))
# lotes
lot=[]
for f in sorted(glob.glob(str(R/'tests/espanol/entrenamiento/lote_*.json'))): lot+=json.load(open(f))
print('lotes',len(lot),'tecnicas',len({l['tecnica'] for l in lot}),'solape examen',len({l['tecnica'] for l in lot}&ex))
# solape textual: exam consulta vs. train consultas (trigramas)
def ng(s,n=3):
    w=re.findall(r'\w+',s.lower()); return {tuple(w[i:i+n]) for i in range(len(w)-n+1)}
trg=[ng(l['consulta']) for l in lot]
mx=[]
for a in OP:
    g=ng(a['consulta']); best=max((len(g&t)/max(1,len(g)),i) for i,t in enumerate(trg)); mx.append(best[0])
import statistics
print('max trigram overlap exam->train: mean %.3f max %.3f; >0.3: %d'%(statistics.mean(mx),max(mx),sum(m>0.3 for m in mx)))
# frases iniciales
c=collections.Counter(' '.join(l['consulta'].split()[:3]).lower() for l in lot); print(c.most_common(8))
c=collections.Counter(' '.join(a['consulta'].split()[:3]).lower() for a in OP); print(c.most_common(8))
# tecnicas sin entrenamiento: cuantas ents sin ejemplos
en=[json.loads(l) for l in open(R/'data/ft/train.jsonl')]
te=collections.Counter(r['tecnica'] for r in en); print('train.jsonl',len(en),'techs',len(te),'exam en',len(ex&set(te)))
alltr=set(te)|set(tt); print('ents sin ningun ejemplo',len(set(ents)-alltr),'de',len(ents),'; exam ents en train total',len(ex&alltr))
# estadisticas largo
import numpy as np
print('len palabras train consultas',np.percentile([len(l['consulta'].split()) for l in lot],[50,90,100]),'exam',np.percentile([len(a['consulta'].split()) for a in OP],[50,90,100]))
# etiqueta duplicada/ revocada
print('hojas/padres en exam', sum('.' in e for e in ex), 'sub;', sum('.' not in e for e in ex),'padres')
# padres con hijos
hij=collections.defaultdict(list)
for e in nom: hij[fam(e)].append(e)
print('exam padres con hijos:',[e for e in ex if '.' not in e and len(hij[e])>1])
print('train padres:', sum('.' not in t for t in tt), 'de', len(tt))
