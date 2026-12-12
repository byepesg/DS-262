"""Pruebas de la senal 'pocos datos' (EN=0, sin ejemplos de procedimiento, descripcion corta) con Fisher y permutacion; ambos examenes."""
import sys, json, collections
sys.path.insert(0,'./revision_externa_2')
from b1_datos import *
from scipy.stats import fisher_exact, spearmanr
c_en=collections.Counter(json.loads(l)['tecnica'] for l in open(R+'data/ft/train.jsonl'))
w=lambda t:len(t.split())
def nproc(l): 
    d=docs[l]; return d.split('Procedure examples:')[1].count(' | ')+1 if 'Procedure examples:' in d else 0
def ranks(Qm,lab):
    o=np.argsort(-(Qm@D.T),axis=1); return np.array([[ents[i] for i in oo].index(l)+1 for oo,l in zip(o,lab)])
rows=[]
for nom,Qm,lab in (('op',Q[:120],lab_op),('al',Q[120:],lab_al)):
    p=ranks(Qm,lab)
    for l,r in zip(lab,p): rows.append((nom,l,r,c_en[l],nproc(l),w(docs[l].split(' Platforms:')[0])))
import numpy as np
A=np.array([(r[2],r[3],r[4],r[5]) for r in rows]); ex=np.array([r[0] for r in rows])
fallo=A[:,0]>10
def tab(mask,nombre,sub=None):
    m=mask if sub is None else mask&sub
    n=m.sum(); a=fallo[m].sum(); b=fallo[~m if sub is None else (~mask&sub)].sum(); nb=(~m if sub is None else (~mask&sub)).sum()
    OR,p=fisher_exact([[a,n-a],[b,nb-b]])
    print(f'  {nombre:34s} fallo top10 {a}/{n} ({a/n:.0%}) vs resto {b}/{nb} ({b/nb:.0%})  Fisher p={p:.3f}')
for etq,sub in (('AMBOS (n=240)',None),('operador',ex=='op'),('alertas',ex=='al')):
    print(etq); s=np.ones(240,bool) if sub is None else sub
    tab(A[:,1]==0,'EN=0 ejemplos',s); tab(A[:,2]==0,'0 procedimientos en el doc',s); tab(A[:,3]<=np.percentile(A[:,3],25),'descripcion en el 25% mas corto',s)
    tab((A[:,1]==0)|(A[:,2]==0),'EN=0 o 0 proc',s)
    print('   Spearman(rango, EN) %.3f p=%.3f | (rango, desc) %.3f p=%.3f'%(*spearmanr(A[s,0],A[s,1]),*spearmanr(A[s,0],A[s,3])))
print('\nSolape EN=0 / proc=0 entre las 120 tecnicas del examen:', collections.Counter((int(r[3]==0),int(r[4]==0)) for r in rows))
print('\nfallos top10 con EN y proc:')
for r in rows:
    if r[2]>10: print('  ',r)
