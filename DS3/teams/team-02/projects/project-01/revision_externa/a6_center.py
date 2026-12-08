import sys; sys.argv=['x']
exec(open('./revision_externa/a5_post.py').read().split("for nom in ['base','tuned']")[0])
qo,qa,qt=res['tuned']
mu=D.mean(0)
for b in (0,0.5,1.0):
    Dc=D-b*mu; Dc/=np.linalg.norm(Dc,axis=1,keepdims=True)
    print('doc centering',b,'OP',met(ranks(qo@Dc.T),go),'| AL',met(ranks(qa@Dc.T),ga))
# centering de consulta
mq=qt.mean(0)
for b in (0.5,1.0):
    q=qo-b*mq; q/=np.linalg.norm(q,axis=1,keepdims=True); q2=qa-b*mq; q2/=np.linalg.norm(q2,axis=1,keepdims=True)
    print('query centering',b,'OP',met(ranks(q@D.T),go),'| AL',met(ranks(q2@D.T),ga))
# softmax-normalised column (Sinkhorn-lite): restar logsumexp por documento sobre pool
from scipy.special import logsumexp
for T in (0.05,0.1):
    Sp=qt@D.T/T; lse=logsumexp(Sp,axis=0)-np.log(len(qt))
    for a in (0.5,1.0):
        print('inv-softmax T',T,'a',a,'OP',met(ranks((qo@D.T)/T-a*lse),go),'| AL',met(ranks((qa@D.T)/T-a*lse),ga))
