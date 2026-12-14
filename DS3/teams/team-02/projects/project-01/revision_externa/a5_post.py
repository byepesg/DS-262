import json,pickle,collections,numpy as np
from pathlib import Path
R=Path('.')
ch=[json.loads(l) for l in open(R/'data/chunks_attack.jsonl')]
tec=[c for c in ch if c['tipo']=='Technique']
ids=np.array([c['entity_id'] for c in tec])
D=np.load(R/'data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy')
OP=json.load(open(R/'tests/espanol/consultas_operador.json')); AL=json.load(open(R/'tests/espanol/alertas_deepseek.json'))
heldo={a['tecnica'] for a in OP}; helda={a['tecnica'] for a in AL}; held=heldo|helda
res=pickle.load(open(R/'revision_externa/embs.pkl','rb'))
fam=lambda e:e.split('.')[0]
def ranks(S):
    out=[]
    for s in S:
        o=np.argsort(-s)[:300]; seen=[]
        for j in o:
            e=ids[j]
            if e not in seen: seen.append(e)
            if len(seen)>=40: break
        out.append(seen)
    return out
def met(rk,gold,f=False):
    p=[]
    for r,g in zip(rk,gold):
        r10=r[:10]; ok=[i+1 for i,e in enumerate(r10) if (fam(e)==fam(g) if f else e==g)]; p.append(min(ok) if ok else None)
    n=len(p); return f"top1 {sum(x==1 for x in p)} top3 {sum(bool(x) and x<=3 for x in p)} top10 {sum(bool(x) for x in p)} MRR {sum(1/x for x in p if x)/n:.3f}"
go=[a['tecnica'] for a in OP]; ga=[a['tecnica'] for a in AL]
for nom in ['base','tuned']:
    qo,qa,qt=res[nom]
    r=ranks(qo@D.T); ra=ranks(qa@D.T)
    print(nom,'OP exacto',met(r,go),'| fam',met(r,go,True),'| ALERTAS',met(ra,ga))
    t1=[x[0] for x in r]; print('  top1 pred en held-out (17 por ciento base): {:.2f} ; top10 frac held-out {:.2f}'.format(np.mean([e in held for e in t1]),np.mean([e in held for x in r for e in x[:10]])))
# hubness: frecuencia de aparicion en top10 sobre 1172 consultas de entrenamiento + 120 examen (tuned)
qo,qa,qt=res['tuned']
rt=ranks(qt@D.T)
cnt=collections.Counter(e for x in rt for e in x[:10]); print('hubs top10 (train queries, tuned):',cnt.most_common(8))
ent=sorted(set(ids)); print('tecnicas que NUNCA aparecen en top10 de las 1172 consultas:',len(set(ent)-set(cnt)))
cnt2=collections.Counter(e for x in ranks(qo@D.T) for e in x[:10]); print('hubs top10 examen op:',cnt2.most_common(6))
# CSLS: sesgo por documento = media de top-k sim sobre pool de consultas
def csls(Q,pool,k,a):
    Sp=pool@D.T; b=np.sort(Sp,axis=0)[-k:].mean(0); return Q@D.T-a*b
for k in (10,50):
  for a in (0.0,0.25,0.5,1.0):
    S=csls(qo,qt,k,a); Sa=csls(qa,qt,k,a)
    print(f"CSLS pool=train k={k} a={a}: OP {met(ranks(S),go)} | ALERT {met(ranks(Sa),ga)}")
# diagnostico: recuperacion con sesgo por clase "visto vs held-out": que pasa si se resta el log-prior (frecuencia de entrenamiento)
tr=[json.loads(l) for l in open(R/'data/ft/train_op10.jsonl')]
fr=collections.Counter(r['tecnica'] for r in tr)
pr=np.array([fr.get(e,0) for e in ids],float)
for a in (-0.02,-0.01,-0.005,0.0,0.005):
    S=qo@D.T+a*np.log1p(pr)  # prior positivo para tecnicas con datos? (solo diagnostico)
    print('prior a=',a,met(ranks(S),go))
