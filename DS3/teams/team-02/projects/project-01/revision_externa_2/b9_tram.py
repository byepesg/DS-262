"""TRAM2 con el 0.6B enriquecido (NO el 4B: su adaptador no esta en el repo local). Mismo filtro anti-fuga que vector/exp_tram.py. Aporta: distribucion de etiquetas, macro por tecnica, bootstrap por bloques de INFORME (doc_title) y por tecnica."""
import json, re, sys, collections
sys.path.insert(0,'./vector'); sys.path.insert(0,'./revision_externa_2')
import numpy as np, torch
from b1_datos import *
from expansion import _cargar
from sentence_transformers import SentenceTransformer
sl=json.load(open(R+'data/externo/tram_repo/data/tram2-data/single_label.json'))
norm=lambda t: re.sub(r"\s+"," ",t.lower()).strip()
def ngr(t,n=5):
    w=re.findall(r"\w+",t.lower()); return {" ".join(w[i:i+n]) for i in range(len(w)-n+1)}
corpus=[json.loads(l)["anchor"] for l in open(R+"data/ft/train.jsonl")]+[s for l in _cargar()["proc"].values() for s in l]
G=set().union(*(ngr(t) for t in corpus)); vistos=set(); F=[]
for x in sl:
    t=norm(x["text"])
    if t in vistos: continue
    vistos.add(t)
    if x["label"] not in ix: continue
    g=ngr(x["text"])
    if g and len(g&G)/len(g)>=0.5: continue
    F.append(x)
print('frases',len(F))
INS="Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
D6=np.load(R+'data/ft/q-qwen3-enr/E_enr.npy')
m=SentenceTransformer(R+'data/ft/q-qwen3-enr/ep3',device='cuda',model_kwargs={'torch_dtype':torch.float16}); m.max_seq_length=160
Qt=m.encode([INS+x['text'] for x in F],batch_size=16,normalize_embeddings=True,show_progress_bar=False).astype(np.float32)
np.save('./revision_externa_2/q06_tram.npy',Qt)
lab=[x['label'] for x in F]; rep=[x['doc_title'] for x in F]
o=np.argsort(-(Qt@D6.T),axis=1)[:,:10]
r1=np.array([ents[oo[0]]==l for oo,l in zip(o,lab)],float); r10=np.array([l in [ents[i] for i in oo] for oo,l in zip(o,lab)],float)
cnt=collections.Counter(lab); print('tecnicas',len(cnt),'; frases por tecnica: mediana',np.median(list(cnt.values())),'max',max(cnt.values()),cnt.most_common(5),'; 5 mayores = %.0f%% de las frases'%(100*sum(v for _,v in cnt.most_common(5))/len(lab)))
print('informes distintos',len(set(rep)))
print('MICRO top1 %.3f top10 %.3f'%(r1.mean(),r10.mean()))
tl=sorted(cnt); macro=lambda r: np.mean([np.mean([r[i] for i in range(len(lab)) if lab[i]==t]) for t in tl])
print('MACRO por tecnica top1 %.3f top10 %.3f'%(macro(r1),macro(r10)))
rng=np.random.default_rng(3)
for nom,grupos in (('informe',rep),('tecnica',lab)):
    gs=sorted(set(grupos)); idx={g:[i for i,x in enumerate(grupos) if x==g] for g in gs}; v1=[];v10=[]
    for _ in range(2000):
        s=np.concatenate([idx[gs[c]] for c in rng.integers(0,len(gs),len(gs))]); v1.append(r1[s].mean()); v10.append(r10[s].mean())
    print(f'bootstrap por bloques de {nom}: top1 [{100*np.percentile(v1,2.5):.1f}-{100*np.percentile(v1,97.5):.1f}] top10 [{100*np.percentile(v10,2.5):.1f}-{100*np.percentile(v10,97.5):.1f}]')
