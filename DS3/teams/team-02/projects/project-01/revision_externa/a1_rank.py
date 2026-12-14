import json, sys, numpy as np, torch, pickle
from pathlib import Path
R=Path('.')
from sentence_transformers import SentenceTransformer
INS="Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
ch=[json.loads(l) for l in open(R/'data/chunks_attack.jsonl')]
tec=[c for c in ch if c['tipo']=='Technique']
D=np.load(R/'data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy'); print(D.shape)
OP=json.load(open(R/'tests/espanol/consultas_operador.json'))
m=SentenceTransformer(str(R/'data/ft/q-qwen3-op10/ep3'),device='cuda',model_kwargs={'torch_dtype':torch.float16}); m.max_seq_length=160
Q=m.encode([INS+a['consulta'] for a in OP],batch_size=8,normalize_embeddings=True)
np.save(R/'revision_externa/Q_op10.npy',Q)
S=Q@D.T
out=[]
for i,a in enumerate(OP):
    o=np.argsort(-S[i]); seen=[];sc=[]
    for j in o:
        e=tec[j]['entity_id']
        if e not in seen: seen.append(e); sc.append(float(S[i,j]))
        if len(seen)>=40: break
    out.append((seen,sc))
pickle.dump(out,open(R/'revision_externa/ranks_op.pkl','wb'))
pos=[ (o[0].index(a['tecnica'])+1 if a['tecnica'] in o[0] else None) for o,a in zip(out,OP)]
print('top1',sum(p==1 for p in pos),'top3',sum(bool(p) and p<=3 for p in pos),'top10',sum(bool(p) and p<=10 for p in pos),'MRR',sum(1/p for p in pos if p)/len(pos), 'fuera40',sum(p is None for p in pos))
