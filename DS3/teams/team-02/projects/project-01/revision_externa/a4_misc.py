import json,pickle,collections,numpy as np,torch
from pathlib import Path
R=Path('.')
from sentence_transformers import SentenceTransformer
INS="Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
ch=[json.loads(l) for l in open(R/'data/chunks_attack.jsonl')]
tec=[c for c in ch if c['tipo']=='Technique']
ids=[c['entity_id'] for c in tec]
D=np.load(R/'data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy')
OP=json.load(open(R/'tests/espanol/consultas_operador.json')); AL=json.load(open(R/'tests/espanol/alertas_deepseek.json'))
held={a['tecnica'] for a in OP}|{a['tecnica'] for a in AL}
# tokens
tok=SentenceTransformer(str(R/'data/ft/q-qwen3-op10/ep3'),device='cpu').tokenizer
L=[len(tok(c['texto'])['input_ids']) for c in tec]
print('tokens doc: mediana',np.median(L),'p90',np.percentile(L,90),'max',max(L),'>384:',sum(l>384 for l in L),'de',len(L))
# emb del examen con modelo tuned y con base
def enc(path,T):
    m=SentenceTransformer(path,device='cuda',model_kwargs={'torch_dtype':torch.float16}); m.max_seq_length=160
    q=m.encode([INS+t for t in T],batch_size=8,normalize_embeddings=True); del m; torch.cuda.empty_cache(); return q
Top=[a['consulta'] for a in OP]; Tal=[a['alerta'] for a in AL]
lot=[]
import glob
for f in sorted(glob.glob(str(R/'tests/espanol/entrenamiento/lote_*.json'))): lot+=json.load(open(f))
Ttr=[l['consulta'] for l in lot]
res={}
for nom,p in [('tuned',str(R/'data/ft/q-qwen3-op10/ep3')),('base','Qwen/Qwen3-Embedding-0.6B')]:
    res[nom]=(enc(p,Top),enc(p,Tal),enc(p,Ttr))
pickle.dump(res,open(R/'revision_externa/embs.pkl','wb'))
