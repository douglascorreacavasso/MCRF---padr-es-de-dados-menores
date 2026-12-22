"""Benchmark the actual ranker with explicit SciPy candidate fixtures, not the missing MCR core."""
import hashlib,json,tempfile
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.stats import spearmanr,false_discovery_control
from sutil.replicacao import ranking,stats,store_feedback

TRAIN=('linear_mixed','curved_mixed','piecewise')
TEST=('reversed','log_mixed','sigmoidal','null')
PAIRS={(0,1),(2,3)}

class Tab:
    def __init__(self,a):
        self.n=len(a);self.colunas=[{'nome':f'X{i}','valores':a[:,i]} for i in range(a.shape[1])]
    def numericas(self):return self.colunas

def fixtures(kind,seed):
    g=np.random.default_rng(seed); n=int(g.integers(27,77)); a=g.normal(size=(n,8))
    if kind!='null':
        for i,j in PAIRS:
            x=a[:,i]
            fn={'linear_mixed':lambda v:v, 'curved_mixed':lambda v:v**3*.28,'piecewise':lambda v:np.where(v>0,v*1.5,v*.3),
                'reversed':lambda v:-v,'log_mixed':lambda v:np.sign(v)*np.log1p(np.abs(v)),
                'sigmoidal':lambda v:np.tanh(v)}[kind]
            a[:,j]=fn(x)+g.normal(0,g.uniform(.70,1.15),n)
        # First-chunk correlations can resemble stable relationships in a tiny discovery table.
        k=n//3; zd=g.normal(0,10,k)
        a[:k,4]=zd+g.normal(0,.12,k);a[:k,5]=zd+g.normal(0,.12,k)
        if seed%2==0: a[:k,6]=zd+g.normal(0,.2,k);a[:k,7]=zd+g.normal(0,.2,k)
    return a

def report(tab):
    a=[c['valores'] for c in tab.numericas()]; vals=[]
    rho,probs=spearmanr(np.column_stack(a),axis=0)
    for i in range(len(a)):
        for j in range(i+1,len(a)):
            r,p=rho[i,j],probs[i,j]; vals.append({'familia':'F6','id':f'{i}-{j}','p':float(p),'n':tab.n,
            'colunas':[f'X{i}',f'X{j}'],'extra':{'r':float(r),'n_efetivo':tab.n},'peso_aprendido':1.})
    q=false_discovery_control([v['p'] for v in vals])
    for r,v in zip(vals,q):r['q']=float(v)
    return {'passaram':[x for x in vals if x['q']<=.05],'quase':[x for x in vals if x['p']<=.05<x['q']]}

def score():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'graph.sqlite'
        for g,kind in enumerate(TRAIN):
            for k in range(24):
                id=10000+100*g+k; t=Tab(fixtures(kind,id)); nr=report(t)
                # Simulated labels stand in for independent ground truth (known generating graph).
                for c in ranking(t,nr,p,policy='bounded'):
                    ij=tuple(map(int,c['id'].split('-')))
                    store_feedback(p,[{'grupo':c['triagem']['grupo'],'proof':hashlib.sha256(f'{id}:{ij}'.encode()).hexdigest(),'replicou':ij in PAIRS}])
        before=stats(p)
        for g,kind in enumerate(TEST):
            for k in range(30):
                id=30000+100*g+k; t=Tab(fixtures(kind,id)); nr=report(t)
                for method in ('native','margin','bounded','learned'):
                    rr=ranking(t,nr,p,policy=method); q0={x['id']:(x['p'],x['q']) for x in nr['passaram']+nr['quase']}
                    assert all(q0[c['id']]==(c['p'],c['q']) for c in rr) and len(rr)==len(q0)
                    rows.append({'family':kind,'seed':id,'policy':method,'top2':[
                        c['id'] for c in rr[:2]],'correct':sum(tuple(map(int,c['id'].split('-'))) in PAIRS and kind!='null' for c in rr[:2]),
                        'q05_count':len(nr['passaram'])})
        assert before==stats(p)
    return {'origin':'synthetic - SciPy Spearman/BH fixtures only','train':TRAIN,'holdout':TEST,'feedback_graph':before,
            'scores':{method:{'hits':sum(z['correct'] for z in rows if z['policy']==method),'budget':180,
                              'null_q05_any':sum(z['q05_count']>0 for z in rows if z['policy']==method and z['family']=='null')}
                      for method in ('native','margin','bounded','learned')},'rows':rows}
if __name__=='__main__':print(json.dumps(score(),indent=2))
