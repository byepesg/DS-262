"""Comparacion pareada 0.6B enriquecido (full FT, vectores q06.npz) vs 4B LoRA (mismos docs enriquecidos, mismas consultas). McNemar exacto + bootstrap por bloques de tecnica."""
import sys; sys.path.insert(0,'./revision_externa_2')
from b1_datos import *
from scipy.stats import binomtest
z=np.load('./revision_externa_2/q06.npz'); D6=np.load(R+'data/ft/q-qwen3-enr/E_enr.npy')
def ranks(Qm,Dm,lab):
    o=np.argsort(-(Qm@Dm.T),axis=1); return np.array([[ents[i] for i in oo].index(l)+1 for oo,l in zip(o,lab)])
rng=np.random.default_rng(5)
for nom,q4,q6,lab in (('operador',Q[:120],z['Qo'],lab_op),('alertas',Q[120:],z['Qa'],lab_al)):
    p4=ranks(q4,D,lab); p6=ranks(q6,D6,lab)
    print('##',nom)
    for etq,k in (('top-1',1),('top-10',10)):
        a=p4<=k; b=p6<=k; n10=int((a&~b).sum()); n01=int((~a&b).sum())
        t=sorted(set(lab)); idx={x:[i for i,l in enumerate(lab) if l==x] for x in t}; d=[]
        for _ in range(5000):
            s=np.concatenate([idx[t[c]] for c in rng.integers(0,len(t),len(t))]); d.append(a[s].mean()-b[s].mean())
        print(f'  {etq}: 4B {a.sum()}/120, 0.6B {b.sum()}/120 | solo 4B acierta {n10}, solo 0.6B acierta {n01} | McNemar exacto p={binomtest(n10,n10+n01,0.5).pvalue:.3f} | dif {100*(a.mean()-b.mean()):+.1f} pts IC95 bloques [{100*np.percentile(d,2.5):+.1f},{100*np.percentile(d,97.5):+.1f}]')
    # fallos del 4B que el 0.6B tambien falla en top-10
    print('  fallos top-10 del 4B:',int((p4>10).sum()),'; de ellos tambien falla el 0.6B:',int(((p4>10)&(p6>10)).sum()))
    print('  MRR@10 4B %.3f 0.6B %.3f'%(np.mean(np.where(p4<=10,1/p4,0)),np.mean(np.where(p6<=10,1/p6,0))))
    np.save(f'./revision_externa_2/p6_{nom}.npy',p6)
