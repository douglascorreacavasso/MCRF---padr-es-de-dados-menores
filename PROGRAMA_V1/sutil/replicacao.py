"""R04 · ordenação de hipóteses F6 em tabelas pequenas; nunca recalcula p/q."""
import contextlib
import hashlib
import json
import math
import sqlite3
import numpy as np
def _rank(a):
    _,inv,count=np.unique(a,return_inverse=True,return_counts=True)
    return (np.cumsum(count)-(count+1)/2)[inv]


def _corr(a,b):
    a=a-a.mean();b=b-b.mean()
    d=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.dot(a,b)/d) if d else 0.


MIN_ROWS, MAX_ROWS, MAX_COLUMNS = 24, 95, 9
PRIOR = (4., 4.)


def check_table(tab):
    if not MIN_ROWS<=tab.n<=MAX_ROWS or not 2<=len(tab.numericas())<=MAX_COLUMNS or len(tab.colunas)>MAX_COLUMNS:
        raise ValueError('Bancada piloto: 24–95 linhas; 2–9 variáveis numéricas; até 9 colunas.')


def candidates(result):
    return [r for r in result['passaram']+result['quase'] if r['familia']=='F6']


def _summary(tab, c):
    cols={r['nome']:r['valores'] for r in tab.numericas()}
    x,y=[np.asarray(cols[n],float) for n in c['colunas']]
    ok=np.isfinite(x)&np.isfinite(y);x=x[ok];y=y[ok]
    r=float(c['extra']['r']); ne=float(c['extra'].get('n_efetivo',len(x)))
    # Four folds, deterministic and context free; drop lines instead of treating
    # a repeated bootstrap observation as independent.
    robust=[]
    for j in range(4):
        keep=np.floor(np.arange(len(x))*4/len(x)).astype(int)!=j
        a,b=x[keep],y[keep]
        z=float(_corr(_rank(a),_rank(b))) if len(a)>=8 and np.ptp(a)>0 and np.ptp(b)>0 else 0.
        robust.append(max(0.,math.copysign(1.,r)*z))
    # Fisher transform used only as a ranking margin; not used as a significance interval.
    margin=max(0.,math.atanh(min(.999999,abs(r)))-1.28/math.sqrt(max(1.,ne-3)))
    stability=min(robust)
    key=f'n{int(ne>=40)}-e{int(abs(r)>=.6)}-s{int(stability>=.45)}'
    return margin,stability,key


@contextlib.contextmanager
def _connect(path):
    with contextlib.closing(sqlite3.connect(path,timeout=5)) as c,c:
        c.execute('CREATE TABLE IF NOT EXISTS edges (bucket TEXT NOT NULL, proof TEXT NOT NULL, replicated INTEGER NOT NULL CHECK(replicated IN (0,1)), PRIMARY KEY(bucket,proof))')
        yield c


def stats(path):
    from pathlib import Path
    if not Path(path).is_file():return {}
    with _connect(path) as c:
        return {b:(n,k) for b,n,k in c.execute('SELECT bucket,COUNT(*),SUM(replicated) FROM edges GROUP BY bucket')}


def ranking(tab,result,path,*,policy='bounded'):
    check_table(tab)
    if policy not in ('native','margin','bounded','learned'):
        raise ValueError('Política inválida.')
    history=stats(path) if policy=='learned' else {}
    cs=[]
    for c in candidates(result):
        margin,stability,bucket=_summary(tab,c); n,k=history.get(bucket,(0,0))
        lift=(k+PRIOR[0])/(n+sum(PRIOR))-.5
        # Small explicitly bounded adjustment; sparse history abstains.
        delta=max(-.08,min(.08,lift*.25)) if n>=12 else 0.
        if policy=='native':key=(-float(c['peso_aprendido']),float(c['q']),c['id'])
        elif policy=='margin':key=(-margin,float(c['q']),c['id'])
        else:key=(-(margin*.55+stability*.45+(delta if policy=='learned' else 0.)),float(c['q']),c['id'])
        cs.append((key,{**c,'triagem':{'margem':margin,'estabilidade':stability,'grupo':bucket,
                        'observacoes':n,'ajuste':delta,'confirmacao':False}}))
    return [c for _,c in sorted(cs,key=lambda z:z[0])]


def _rows(tab):
    cols=sorted(tab.numericas(),key=lambda c:c['nome'])
    return {tuple(None if not np.isfinite(v) else float(v) for v in row)
            for row in zip(*(c['valores'] for c in cols))}


def validate(tab,result,external,*,rounds,adjust):
    from .analise import analisar, impressao  # external native core; not replaced by this pilot
    check_table(tab);check_table(external)
    if sorted(c['nome'] for c in tab.numericas())!=sorted(c['nome'] for c in external.numericas()):
        raise ValueError('Replicação requer as mesmas colunas numéricas, em outro lote.')
    if _rows(tab)&_rows(external):raise ValueError('Há linhas numéricas iguais nos dois lotes.')
    external_result=analisar(external,rounds,semente=127,ajuste=adjust)
    rep={c['id']:c for c in candidates(external_result)}
    tested=[]
    for c in candidates(result):
        _,_,bucket=_summary(tab,c); other=rep.get(c['id'])
        ok=bool(other and other['estado']=='passou' and float(other['extra']['r'])*float(c['extra']['r'])>0.)
        code=hashlib.sha256(json.dumps([impressao(tab),impressao(external),c['id']],ensure_ascii=False).encode()).hexdigest()
        tested.append({'id':c['id'],'grupo':bucket,'proof':code,'replicou':ok,
                       'q_reserva':other['q'] if other else None,'q_origem':c['q']})
    return tested


def store_feedback(path,records):
    new=[]
    with _connect(path) as c:
        for r in records:
            if c.execute('INSERT OR IGNORE INTO edges VALUES (?,?,?)',(r['grupo'],r['proof'],int(r['replicou']))).rowcount:
                new.append(r)
    return new
