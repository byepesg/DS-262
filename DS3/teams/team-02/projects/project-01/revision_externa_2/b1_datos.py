"""Carga comun + conteos de entrenamiento por tecnica + estructura de los examenes."""
import json, glob, collections
import numpy as np
R='./'
ents=json.load(open(R+'colab/bundle_q/ents.json')); ix={e:i for i,e in enumerate(ents)}
OP=json.load(open(R+'tests/espanol/consultas_operador.json')); AL=json.load(open(R+'tests/espanol/alertas_deepseek.json'))
Q=np.load(R+'data/ft/q-4b-enr/Q_examen.npy'); D=np.load(R+'data/ft/q-4b-enr/E_enr.npy')
docs=json.load(open(R+'colab/bundle_q/docs_enr.json'))
lab_op=[a['tecnica'] for a in OP]; lab_al=[a['tecnica'] for a in AL]
def fam(e): return e.split('.')[0]
if __name__=='__main__':
    print(len(OP),len(AL),len(set(lab_op)),len(set(lab_al)),len(set(lab_op)&set(lab_al)))
    c_en=collections.Counter(); c_mix=collections.Counter()
    for l in open(R+'data/ft/train.jsonl'): c_en[json.loads(l)['tecnica']]+=1
    n=0
    for l in open(R+'data/ft/train_op10.jsonl'): c_mix[json.loads(l)['tecnica']]+=1;n+=1
    print('train.jsonl',sum(c_en.values()),'train_op10',n)
    c_op=collections.Counter()
    for f in sorted(glob.glob(R+'tests/espanol/entrenamiento/lote_*.json')):
        for a in json.load(open(f)): c_op[a['tecnica']]+=1
    print('operador lotes',sum(c_op.values()),len(c_op))
    ex=set(lab_op)|set(lab_al)
    print('tecnicas examen union',len(ex),'con EN>0:',sum(c_en[e]>0 for e in ex),'con op>0:',sum(c_op[e]>0 for e in ex))
    # hermanos del examen en entrenamiento
    print('distrib EN por tecnica (706):',np.percentile([c_en[e] for e in ents],[0,25,50,75,100]))
    print('distrib OP por tecnica (706):',np.percentile([c_op[e] for e in ents],[0,25,50,75,100]), 'ceros',sum(c_op[e]==0 for e in ents))
    print('tecnicas del examen operador por tipo (padre/sub):',sum('.' not in e for e in set(lab_op)),sum('.' in e for e in set(lab_op)))
