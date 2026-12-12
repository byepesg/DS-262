"""Prueba de sesgo de CSLS con los vectores 4B: pool = el OTRO examen. Variante 'plana' (como E34/E36) vs 'sin objetivo propio' (r_d de cada doc excluye las consultas del pool etiquetadas con ese doc).
En E34/E36 el pool eran 1172 consultas de entrenamiento de 586 tecnicas (2 por tecnica); los docs de las 120 tecnicas de examen NO son objetivo de ninguna consulta del pool.
Si el pool contiene consultas que apuntan a un doc, ese doc tiene r_d mas alto (la consulta propia esta en su top-k) y CSLS lo penaliza; los docs que no son objetivo salen favorecidos."""
import sys; sys.path.insert(0,'./revision_externa_2')
from b1_datos import *
def met(S,lab):
    o=np.argsort(-S,axis=1); p=np.array([[ents[i] for i in oo].index(l)+1 for oo,l in zip(o,lab)]); return (p==1).mean(),(p<=10).mean(),np.mean(1/p*(p<=10))
def rd(P,plab,k,excluir):
    M=D@P.T                                  # 706 x npool
    if excluir:
        for j,l in enumerate(plab): M[ix[l],j]=-9   # excluye las consultas propias de ese doc (solo su fila)
    return np.sort(M,axis=1)[:,-k:].mean(axis=1)
for nom,(Qe,le),(P,pl) in (('operador, pool=alertas',(Q[:120],lab_op),(Q[120:],lab_al)),('alertas, pool=operador',(Q[120:],lab_al),(Q[:120],lab_op))):
    print('\n###',nom,' sin correccion: top1 %.3f top10 %.3f MRR %.3f'%met(Qe@D.T,le))
    for k in (2,5):
        for a in (0.5,0.75,1.0):
            r=[met(Qe@D.T-a*rd(P,pl,k,ex)[None],le) for ex in (False,True)]
            print(f'  k={k} a={a}: plana top1 {r[0][0]:.3f} top10 {r[0][1]:.3f} MRR {r[0][2]:.3f} | sin objetivo propio top1 {r[1][0]:.3f} top10 {r[1][1]:.3f} MRR {r[1][2]:.3f}')
    r_t=rd(P,pl,5,False); tg=np.array([ix[l] for l in set(pl)]); m=np.ones(706,bool); m[tg]=False
    print('  r_d medio (k=5) docs objetivo del pool: %.3f ; no objetivo: %.3f'%(r_t[tg].mean(),r_t[m].mean()))
