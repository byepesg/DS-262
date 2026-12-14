"""Analisis de errores del 4B (docs enriquecidos, sin correccion) contra covariables. CPU, solo numpy."""
import sys, json, glob, collections
sys.path.insert(0,'./revision_externa_2')
from b1_datos import *
from scipy.stats import spearmanr, fisher_exact
c_en=collections.Counter(json.loads(l)['tecnica'] for l in open(R+'data/ft/train.jsonl'))
hijos=collections.defaultdict(list)
for e in ents:
    if '.' in e: hijos[fam(e)].append(e)
def pos_de(Qm,lab):
    S=Qm@D.T; o=np.argsort(-S,axis=1)
    return np.array([[ents[i] for i in oo].index(l)+1 for oo,l in zip(o,lab)]), S, o
conj={'OPERADOR':(Q[:120],lab_op,OP,'tipo'),'ALERTAS':(Q[120:],lab_al,AL,'tipo')}
palabras=lambda t: len(t.split())
for nom,(Qm,lab,meta,kt) in conj.items():
    pos,S,o=pos_de(Qm,lab); n=len(lab)
    print(f'\n##### {nom} n={n}  top1 {np.mean(pos==1):.3f} top10 {np.mean(pos<=10):.3f}')
    tipo=np.array([m[kt] for m in meta]); cons=[m.get('consulta',m.get('alerta')) for m in meta]
    nw=np.array([palabras(c) for c in cons])
    for t in sorted(set(tipo)):
        m=tipo==t; print(f'  tipo {t:9s} n={m.sum()} top1 {np.mean(pos[m]==1):.3f} top10 {np.mean(pos[m]<=10):.3f}')
    # longitud de consulta
    print('  Spearman(longitud consulta, rango) rho=%.3f p=%.3f'%spearmanr(nw,pos))
    # padre vs sub
    padre=np.array(['.' not in l for l in lab])
    for etq,m in (('padre',padre),('subtecnica',~padre)):
        print(f'  {etq:10s} n={m.sum()} top1 {np.mean(pos[m]==1):.3f} top10 {np.mean(pos[m]<=10):.3f}')
    # nº de hermanos / hijos
    nsib=np.array([len(hijos[fam(l)])-(0 if '.' not in l else 1) if '.' in l else len(hijos[l]) for l in lab])
    print('  Spearman(n hermanos|hijos, rango) rho=%.3f p=%.3f'%spearmanr(nsib,pos))
    for lo,hi in ((0,0),(1,3),(4,99)):
        m=(nsib>=lo)&(nsib<=hi); print(f'   hermanos/hijos {lo}-{hi}: n={m.sum()} top1 {np.mean(pos[m]==1):.3f} top10 {np.mean(pos[m]<=10):.3f}')
    # ejemplos EN de entrenamiento por tecnica
    en=np.array([c_en[l] for l in lab])
    print('  Spearman(ejemplos EN de la tecnica, rango) rho=%.3f p=%.3f'%spearmanr(en,pos))
    for lo,hi in ((0,0),(1,3),(4,9),(10,999)):
        m=(en>=lo)&(en<=hi); 
        if m.sum(): print(f'   EN {lo}-{hi}: n={m.sum()} top1 {np.mean(pos[m]==1):.3f} top10 {np.mean(pos[m]<=10):.3f}')
    # EN de la familia
    enf=np.array([sum(c_en[e] for e in ents if fam(e)==fam(l)) for l in lab])
    print('  Spearman(ejemplos EN de la familia, rango) rho=%.3f p=%.3f'%spearmanr(enf,pos))
    # longitud del documento enriquecido y de la descripcion
    dl=np.array([palabras(docs[l]) for l in lab]); 
    print('  Spearman(palabras del doc enriquecido, rango) rho=%.3f p=%.3f'%spearmanr(dl,pos))
    desc=np.array([palabras(docs[l].split(' Platforms:')[0]) for l in lab])
    print('  Spearman(palabras de la descripcion, rango) rho=%.3f p=%.3f'%spearmanr(desc,pos))
    nproc=np.array([docs[l].count('Procedure examples')>0 and docs[l].split('Procedure examples:')[1].count(' | ')+1 if 'Procedure examples:' in docs[l] else 0 for l in lab])
    print('  Spearman(n ejemplos de procedimiento en el doc, rango) rho=%.3f p=%.3f'%spearmanr(nproc,pos))
    for k in (0,1,2,3,4,5):
        m=nproc==k
        if m.sum(): print(f'   proc={k}: n={m.sum()} top1 {np.mean(pos[m]==1):.3f} top10 {np.mean(pos[m]<=10):.3f}')
    # similitud doc-vecino mas cercano (confundibilidad intrinseca del documento)
    DD=D@D.T; np.fill_diagonal(DD,-1)
    nn=np.array([DD[ix[l]].max() for l in lab]); 
    print('  Spearman(coseno del vecino mas cercano del doc, rango) rho=%.3f p=%.3f'%spearmanr(nn,pos))
    # hubness: quien gana mal en top-1 y cuanto aparece en top10
    wrong1=collections.Counter(ents[oo[0]] for oo,p in zip(o,pos) if p!=1)
    t10=collections.Counter(ents[i] for oo in o for i in oo[:10])
    print('  top-1 equivocado, mas frecuentes:',wrong1.most_common(8))
    print('  apariciones en top-10 (de %d): '%n,t10.most_common(8), ' | docs distintos en algun top10:',len(t10))
    cnt=np.array([t10[e] for e in ents]); s=np.sort(cnt)[::-1]; print('  fraccion de los %d huecos de top-10 que ocupan los 10 docs mas frecuentes: %.3f'%(10*n,s[:10].sum()/(10*n)))
    # k-skewness (hubness de N10)
    from scipy.stats import skew; print('  asimetria de N10 (706 docs): %.2f'%skew(cnt))
    # familia del top-1 equivocado
    fallo1=pos!=1
    same=np.array([fam(ents[oo[0]])==fam(l) for oo,l in zip(o,lab)])
    print(f'  fallos top-1: {fallo1.sum()}; de ellos top-1 en misma familia: {(same&fallo1).sum()}; top-1 es hijo/padre exacto de la etiqueta: {sum((ents[oo[0]] in {l,fam(l)}|set(hijos[l if "." not in l else "x"])) and p!=1 for oo,p,l in zip(o,pos,lab))}')
    print('  fallos top-10 (n=%d): '%(pos>10).sum())
    for i in np.where(pos>10)[0]:
        print(f'    idx{i} {lab[i]} ({tipo[i]}) rango {pos[i]} top1={ents[o[i][0]]} famTop10={any(fam(ents[j])==fam(lab[i]) for j in o[i][:10])} | {cons[i][:110]}')
