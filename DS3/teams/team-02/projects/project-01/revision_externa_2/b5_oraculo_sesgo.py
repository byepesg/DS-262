"""Simulacion de sesgo: una penalizacion CONSTANTE delta a los 586 docs que tuvieron consultas de entrenamiento (no a las 120 de examen) -- un oraculo que 'sabe' cuales tecnicas estan en el examen.
Si esto reproduce gran parte de la mejora de CSLS (top-1 57.5 -> 71.7), la mejora medida en E36 es compatible con sesgo estructural (pool = consultas de entrenamiento)."""
import sys; sys.path.insert(0,'./revision_externa_2')
from b1_datos import *
ex=set(lab_op)|set(lab_al); pen=np.array([0. if e in ex else 1. for e in ents])
def met(S,lab):
    o=np.argsort(-S,axis=1); p=np.array([[ents[i] for i in oo].index(l)+1 for oo,l in zip(o,lab)]); return (p==1).mean(),(p<=10).mean(),np.mean(1/p*(p<=10))
print('delta | operador top1 top10 MRR | alertas top1 top10 MRR')
for d in (0,0.01,0.02,0.03,0.04,0.05,0.06,0.08,0.10):
    a=met(Q[:120]@D.T-d*pen[None],lab_op); b=met(Q[120:]@D.T-d*pen[None],lab_al)
    print(f'{d:5.2f} | {a[0]:.3f} {a[1]:.3f} {a[2]:.3f} | {b[0]:.3f} {b[1]:.3f} {b[2]:.3f}')
S=Q[:120]@D.T; top=np.sort(S,axis=1)[:,::-1]; print('\nmargen medio top1-top2 (operador): %.3f ; mediana %.3f'%((top[:,0]-top[:,1]).mean(),np.median(top[:,0]-top[:,1])))
