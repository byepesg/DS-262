"""IC al 95% de las cifras de cabecera (4B LoRA, sin correccion): Wilson (consultas independientes) y bootstrap por BLOQUES de tecnica (cada tecnica aporta 2 consultas)."""
import sys; sys.path.insert(0,'./revision_externa_2')
from b1_datos import *
from math import sqrt
def wilson(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/d; return c-h,c+h
rng=np.random.default_rng(11)
def ranks(Qm,lab):
    o=np.argsort(-(Qm@D.T),axis=1); return np.array([[ents[i] for i in oo].index(l)+1 for oo,l in zip(o,lab)])
def boot_blocks(ind,lab,B=10000):
    techs=sorted(set(lab)); idx={t:[i for i,l in enumerate(lab) if l==t] for t in techs}
    vals=[]
    for _ in range(B):
        ch=rng.integers(0,len(techs),len(techs)); sel=np.concatenate([idx[techs[c]] for c in ch]); vals.append(ind[sel].mean())
    return np.percentile(vals,[2.5,97.5])
out={}
for nom,Qm,lab in (('operador',Q[:120],lab_op),('alertas',Q[120:],lab_al)):
    p=ranks(Qm,lab); out[nom]=p
    for etq,ind in (('top-1',p==1),('top-3',p<=3),('top-10',p<=10)):
        k=int(ind.sum()); w=wilson(k,120); b=boot_blocks(ind.astype(float),lab)
        print(f'{nom:9s} {etq:7s} {k}/120 = {k/120*100:5.1f}%  Wilson [{w[0]*100:4.1f}-{w[1]*100:4.1f}]  bloques-por-tecnica [{b[0]*100:4.1f}-{b[1]*100:4.1f}]')
    mrr=np.where(p<=10,1/p,0.); ##MRR@10
    print(f'{nom:9s} MRR@10 {mrr.mean():.3f}')
# precision con margen: umbral elegido a posteriori (35% cobertura) y IC
S=Q[:120]@D.T; top=np.sort(S,axis=1)[:,::-1]; marg=top[:,0]-top[:,1]; o=np.argsort(-marg)
for cob in (0.5,0.35,0.25):
    k=int(round(cob*120)); sel=o[:k]; c=int((out['operador'][sel]==1).sum()); w=wilson(c,k); print(f'operador margen cobertura {cob:.0%} ({k}): top-1 {c}/{k}={c/k*100:.1f}% Wilson [{w[0]*100:.1f}-{w[1]*100:.1f}]')
# validacion cruzada del umbral: umbral elegido con un examen para cobertura 35%, aplicado al otro
def margen(Qm): t=np.sort(Qm@D.T,axis=1)[:,::-1]; return t[:,0]-t[:,1]
mo,ma=margen(Q[:120]),margen(Q[120:])
for nom,m_fit,m_ap,p_ap in (('umbral de operador -> alertas',mo,ma,out['alertas']),('umbral de alertas -> operador',ma,mo,out['operador'])):
    for cob in (0.35,0.5):
        th=np.sort(m_fit)[::-1][int(round(cob*120))-1]; sel=m_ap>=th; k=int(sel.sum()); c=int((p_ap[sel]==1).sum())
        print(f'{nom}: umbral al {cob:.0%} cobertura -> cobertura real {k/120:.0%}, top-1 {c}/{k}' + (f'={c/k*100:.1f}% Wilson [{wilson(c,k)[0]*100:.1f}-{wilson(c,k)[1]*100:.1f}]' if k else ''))
# diferencia en top-1 sin/con padre-hijo equivalente
print('operador top-1 equivalente padre/hijo: ',end='')
o2=np.argsort(-(Q[:120]@D.T),axis=1)
def acep(l): return {l,fam(l)}|{e for e in ents if e.startswith(l+'.')}
c=sum(ents[oo[0]] in acep(l) for oo,l in zip(o2,lab_op)); print(c,'/120',f'{c/120*100:.1f}%', 'Wilson',[round(100*x,1) for x in wilson(c,120)])
