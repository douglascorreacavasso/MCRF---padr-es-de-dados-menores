"""Quatro hipóteses fixas para benchmarks de software civil. Sem dados brutos persistidos."""
import hashlib
import json
import math
import re
import numpy as np

VERSION="1.1.0"
METHOD="spearman-permutacao-by-confirmacao-v1"
DOMINIO="benchmark-tecnico-civil"
HYPOTHESES={
 "cpu-latencia":("cpu_pct","latencia_ms"),"fila-latencia":("fila","latencia_ms"),
 "fila-memoria":("fila","memoria_mb"),"fila-falha":("fila","falha"),
}
COLUMNS={"cpu_pct":100,"latencia_ms":3_600_000,"fila":100000,"memoria_mb":1000000,"falha":1}
N_MIN=16
N_MAX=128
PERM=1999
ALPHA=.05
MIN_RHO=.45
OPAQUE=re.compile(r"^[a-f0-9]{16}$")


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()


def validate(doc):
    if not isinstance(doc,dict) or set(doc)!={"dominio","independencia","descoberta","confirmacao"} or doc["dominio"]!=DOMINIO or doc["independencia"] is not True:
        raise ValueError("Informe somente o esquema de benchmark civil com dois lotes de ensaios independentes.")
    ids=set()
    vectors=[]
    compact=[]
    for label in ("descoberta","confirmacao"):
        seq=doc[label]
        if not isinstance(seq,list) or not 1<=len(seq)<=N_MAX:raise ValueError("Cada lote aceita de 1 a 128 linhas.")
        numeric=[]
        for r in seq:
            if not isinstance(r,dict) or set(r)!=set(COLUMNS)|{"caso"}:raise ValueError("Colunas fora do contrato técnico.")
            id=r["caso"]
            if not isinstance(id,str) or not OPAQUE.fullmatch(id) or id in ids:raise ValueError("Chave de ensaio inválida ou repetida entre lotes.")
            ids.add(id)
            for c,maxval in COLUMNS.items():
                v=r[c]
                if type(v) not in (int,float) or not 0<=v<=maxval:
                    raise ValueError("Métrica inválida ou fora da faixa: "+c)
            if r["falha"] not in (0,1) or int(r["fila"])!=r["fila"]:raise ValueError("Falha binária e fila inteira são obrigatórias.")
            numeric.append([float(r[c]) for c in COLUMNS])
        # Stable sort by the public-schema opaque fixture ID, used only in memory.
        sorted_rows=sorted(zip(seq,numeric),key=lambda a:a[0]["caso"])
        vectors.append(dict(zip(COLUMNS,np.asarray([v for _,v in sorted_rows]).T)))
        compact.append([r for r,_ in sorted_rows])
    return vectors,hashlib.sha256(canonical(compact)).hexdigest()


def internal_rank(x):
    _,inv,counts=np.unique(x,return_inverse=True,return_counts=True)
    return (np.cumsum(counts)-(counts+1)/2)[inv]


def adjust(p,arbitrary=False):
    p=np.asarray(p,dtype=float)
    order=np.argsort(p,kind="stable")
    n=len(p); correction=sum(1/i for i in range(1,n+1)) if arbitrary else 1
    out=np.empty(n)
    out[order]=np.minimum(1,np.minimum.accumulate((p[order]*correction*n/np.arange(1,n+1))[::-1])[::-1])
    return out


def statistic(a,b,rng,rank=internal_rank):
    n=len(a)
    if n<N_MIN or np.ptp(a)==0 or np.ptp(b)==0:return None,1.
    ar=rank(a); br=rank(b)
    ar=ar-ar.mean();br=br-br.mean()
    den=np.linalg.norm(ar)*np.linalg.norm(br)
    rho=float(np.clip(ar@br/den,-1,1))
    count=sum(float(ar@br[rng.permutation(n)]/den)>=rho-1e-12 for _ in range(PERM))
    return rho,(1+count)/(1+PERM)


def analisar(doc,rank=internal_rank,bh=adjust):
    vectors,batch=validate(doc)
    by_lot=[]
    for i,v in enumerate(vectors):
        stats=[statistic(v[a],v[b],np.random.default_rng(9107+123*i+j),rank) for j,(a,b) in enumerate(HYPOTHESES.values())]
        p=[x[1] for x in stats]
        primary=adjust(p,arbitrary=True)
        raw=bh(p)
        by_lot.append([(r,p,float(q),float(qb)) for (r,p),q,qb in zip(stats,primary,raw)])
    nd,nc=(len(x["fila"]) for x in vectors)
    reports=[]
    for (id,(r0,p0,q0,bh0),(r1,p1,q1,bh1)) in zip(HYPOTHESES,*by_lot):
        if r0 is None or r1 is None:status="abster"
        elif r0>=MIN_RHO and r1>=MIN_RHO and max(q0,q1)<=ALPHA:status="replicado"
        else:status="nao-replicado"
        reports.append(dict(id=id,n_descoberta=nd,n_confirmacao=nc,rho_descoberta=r0,rho_confirmacao=r1,
             p_descoberta=p0,q_descoberta=q0,p_confirmacao=p1,q_confirmacao=q1,estado=status))
    event=hashlib.sha256(canonical([METHOD,batch])).hexdigest()
    return dict(schema="mrcf.resultado.tecnico.v1",event_id=event,dominio=DOMINIO,metodo=METHOD,achados=reports)


def demo(kind="positivo",n=40,seed=147):
    import random
    rng=random.Random(seed)
    if kind not in {"positivo","nulo","invertido","descoberta","constante"}:raise ValueError("Fixture desconhecida")
    d=dict(dominio=DOMINIO,independencia=True)
    for group,key in enumerate(("descoberta","confirmacao")):
        samples=[]
        for i in range(n):
            fila=rng.randint(0,30); cpu=rng.uniform(10,90); latent=130
            if kind in ("positivo","invertido","descoberta"):
                if kind=="descoberta" and group:latent=120+rng.gauss(0,22)
                elif kind=="invertido" and group:latent=210-1.8*cpu+rng.gauss(0,2)
                else:latent=24+1.6*cpu+rng.gauss(0,2)
            else:latent+=rng.gauss(0,24)
            case=hashlib.sha256(f"sintetico:{kind}:{seed}:{group}:{i}".encode()).hexdigest()[:16]
            samples.append(dict(caso=case,cpu_pct=cpu,latencia_ms=latent,fila=fila,memoria_mb=rng.uniform(300,800),
                                falha=0 if kind=="constante" else int(rng.random()>.8)))
        d[key]=samples
    return d
