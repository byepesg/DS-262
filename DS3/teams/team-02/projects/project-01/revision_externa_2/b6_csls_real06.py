"""Replica en CPU de CSLS con el 0.6B enriquecido (data/ft/q-qwen3-enr/ep3), pool = 1172 consultas de entrenamiento (como E34/E35). Mide r_d de docs entrenados vs de examen,
y compara CSLS real con (a) CSLS 'sin objetivo propio' (r_d de cada doc excluye las consultas del pool etiquetadas con ese doc) y (b) oraculo delta."""
import sys, glob, json, os
sys.path.insert(0,'./revision_externa_2')
import torch; torch.set_num_threads(6)
from b1_datos import *
from sentence_transformers import SentenceTransformer
INS="Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
pool=[(x['consulta'],x['tecnica']) for f in sorted(glob.glob(R+'tests/espanol/entrenamiento/lote_*.json')) for x in json.load(open(f))]
cache='./revision_externa_2/q06.npz'
D6=np.load(R+'data/ft/q-qwen3-enr/E_enr.npy')
if os.path.exists(cache): z=np.load(cache); Qo,Qa,Qp=z['Qo'],z['Qa'],z['Qp']
else:
    m=SentenceTransformer(R+'data/ft/q-qwen3-enr/ep3',device='cuda',model_kwargs={'torch_dtype':torch.float16}); m.max_seq_length=160
    enc=lambda T:m.encode([INS+t for t in T],batch_size=8,normalize_embeddings=True,show_progress_bar=False).astype(np.float32)
    Qo=enc([a['consulta'] for a in OP]); Qa=enc([a['alerta'] for a in AL]); Qp=enc([p[0] for p in pool]); np.savez(cache,Qo=Qo,Qa=Qa,Qp=Qp)
pl=[p[1] for p in pool]
def met(S,lab):
    o=np.argsort(-S,axis=1); p=np.array([[ents[i] for i in oo].index(l)+1 for oo,l in zip(o,lab)]); return (p==1).mean(),(p<=10).mean(),np.mean(1/p*(p<=10))
M=D6@Qp.T
def rd(k,excl):
    X=M.copy()
    if excl:
        for j,l in enumerate(pl): X[ix[l],j]=-9
    return np.sort(X,axis=1)[:,-k:].mean(axis=1)
ex=set(lab_op)|set(lab_al); tr=np.array([e not in ex for e in ents])
r=rd(5,False); print('r_d(k=5) medio: docs entrenados (586) %.3f ; docs de examen (120) %.3f ; diferencia %.3f'%(r[tr].mean(),r[~tr].mean(),r[tr].mean()-r[~tr].mean()))
r2=rd(5,True); print('con exclusion de objetivo propio: entrenados %.3f ; examen %.3f ; dif %.3f'%(r2[tr].mean(),r2[~tr].mean(),r2[tr].mean()-r2[~tr].mean()))
for nom,Qe,le in (('operador',Qo,lab_op),('alertas',Qa,lab_al)):
    print('\n###',nom,'0.6B enr sin correccion: top1 %.3f top10 %.3f MRR %.3f'%met(Qe@D6.T,le))
    for k in (5,10):
        for a in (0.5,0.75,1.0):
            x=met(Qe@D6.T-a*rd(k,False)[None],le); y=met(Qe@D6.T-a*rd(k,True)[None],le)
            print(f'  CSLS k={k} a={a}: real top1 {x[0]:.3f} top10 {x[1]:.3f} MRR {x[2]:.3f} | sin objetivo propio top1 {y[0]:.3f} top10 {y[1]:.3f} MRR {y[2]:.3f}')
    pen=np.where(tr,1.,0.)
    for d in (0.02,0.05): x=met(Qe@D6.T-d*pen[None],le); print(f'  oraculo delta={d}: top1 {x[0]:.3f} top10 {x[1]:.3f} MRR {x[2]:.3f}')
