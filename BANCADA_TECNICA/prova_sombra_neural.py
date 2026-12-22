"""MLP em sombra: rank de revisão técnica, nunca altera o resultado do motor.

Treino e teste são geradores sintéticos, famílias disjuntas, nenhum dado externo.
"""
import json, math
import numpy as np
from motor_tecnico import COLUMNS,HYPOTHESES,DOMINIO,analisar,internal_rank

FAMS_TRAIN=("linear","cubic","hill","plateau")
FAMS_HOLD=("log","sigmoid","cross","piece")
KEYS=list(HYPOTHESES)

def make(family,seed):
    g=np.random.default_rng(seed); n=18+int(g.integers(0,48))
    mode=["stable","stable","shift","mixed","null"][seed%5]
    x={"dominio":DOMINIO,"independencia":True}
    fs=dict(linear=lambda x:x,cubic=lambda x:x**3,hill=lambda x:x/(.5+x),plateau=lambda x:np.minimum(x,.65),
      log=lambda x:np.log1p(5*x),sigmoid=lambda x:1/(1+np.exp(-8*(x-.44))),
      cross=lambda x:np.sqrt(x)*.78+.06*np.sin(7*x),piece=lambda x:np.where(x<.38,.4*x,x-.25))
    s=fs[family]
    ca,qa,ma=g.uniform(10,45,3);noise=g.uniform(4,24)
    for i,k in enumerate(["descoberta","confirmacao"]):
        a=g.uniform(0,1,n); q=g.uniform(0,1,n); e=g.normal(0,noise,n)
        if mode=="null":
            l=150+e; m=440+g.normal(0,27,n)
        else:
            caa=ca if not (mode=="shift" and i) else -ca
            qaa=qa if (not i or mode!="mixed") else 0.
            l=160+caa*s(a)+qaa*s(q)+e
            m=440+ma*s(q)+g.normal(0,(38 if i and mode=="shift" else 17),n)
        failure=(g.uniform(0,1,n)<(.12+.40*q if mode=="stable" else .22)).astype(int)
        x[k]=[dict(caso=f"{seed:08x}{(i*n+j):08x}",cpu_pct=float(100*a[j]),fila=int(101*q[j]),
                  latencia_ms=float(l[j]),memoria_mb=float(m[j]),falha=int(failure[j])) for j in range(n)]
    return x,mode

def rankcorr(a,b):
    a=internal_rank(a);b=internal_rank(b);a-=a.mean();b-=b.mean()
    den=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.clip(a@b/den,-1,1)) if den else 0.

def row(doc):
    r=analisar(doc)
    d=doc["descoberta"]; size=len(d)
    xx=[];yy=[]
    for i,(name,(a,b)) in enumerate(HYPOTHESES.items()):
        q=r["achados"][i]; ro=q["rho_descoberta"]
        e=[float(x[a]) for x in d]; v=[float(x[b]) for x in d]
        c1=rankcorr(np.array(e[::2]),np.array(v[::2]))
        c2=rankcorr(np.array(e[1::2]),np.array(v[1::2]))
        xx.append([size/128,ro if ro is not None else 0.,-math.log10(q["q_descoberta"]),min(c1,c2),abs(c1-c2)])
        yy.append(q["estado"]=="replicado")
    return xx,yy

def collect(fams,start,per):
    out=[]
    for f,typ in enumerate(fams):
        for i in range(per):
            d,m=make(typ,start+f*300+i)
            x,y=row(d);out.append((typ,m,x,y))
    return out

def train(x,y):
    rng=np.random.default_rng(701)
    mu=x.mean(axis=0); sd=np.maximum(x.std(axis=0),.08);z=(x-mu)/sd
    w=rng.normal(0,.2,(5,8)); b=np.zeros(8);v=rng.normal(0,.2,8);c=0.
    losses=[]
    for i in range(501):
        h=np.tanh(z@w+b);logits=h@v+c;p=1/(1+np.exp(-np.clip(logits,-30,30)))
        if i in (0,500):losses.append(float(np.mean(np.logaddexp(0,logits)-y*logits)))
        d=(p-y)/len(y);dh=d[:,None]*v*(1-h*h)
        w-=.08*(z.T@dh+.002*w);b-=.08*dh.sum(axis=0);v-=.08*(h.T@d+.002*v);c-=.08*d.sum()
    assert losses[1]<losses[0]
    return (mu,sd,w,b,v,c),losses

def main():
    tr=collect(FAMS_TRAIN,10000,16); ho=collect(FAMS_HOLD,20000,16)
    fit=np.array([a for _,_,xs,_ in tr for a in xs]); labels=np.array([y for _,_,_,ys in tr for y in ys],dtype=float)
    (mu,sd,w,b,v,c),loss=train(fit,labels)
    base_hit=nn_hit=abstain=eligible=0
    groups={}
    for f,mode,x,y in ho:
        x=np.array(x);norm=(x-mu)/sd
        logits=np.tanh(norm@w+b)@v+c;score=1/(1+np.exp(-np.clip(logits,-35,35)))
        base=int(np.argmax(np.maximum(0,x[:,1])*np.maximum(.03,x[:,2])*(.6+.4*np.maximum(0,x[:,3]))))
        order=np.argsort(score)
        reject=score[order[-1]]<.62 or score[order[-1]]-score[order[-2]]<.07 or float(np.max(np.abs(norm[order[-1]])))>4.5
        guess=base if reject else int(order[-1])
        eligible+=int(any(y)); abstain+=int(reject);base_hit+=int(y[base]);nn_hit+=int(y[guess])
        a=groups.setdefault(f,[0,0,0]);a[0]+=1;a[1]+=int(y[base]);a[2]+=int(y[guess])
    r={"modo":"sombra: não incluido no instalador, sem alteracao de p/q/estado","treino_tabelas":len(tr),"treino_candidatos":len(labels),
       "reserva_tabelas":len(ho),"reserva_candidatos":len(ho)*4,"familias_treino":FAMS_TRAIN,"familias_reserva":FAMS_HOLD,
       "perdas":loss,"budget1_baseline_q_efeito_estabilidade":base_hit,"budget1_mlp_com_fallback":nn_hit,
       "tabelas_com_replica":eligible,"tabelas_nulas_incluidas":sum(m=="null" for _,m,_,_ in ho),
       "abstencoes":abstain,"por_familia_tabelas_baseline_mlp":groups,"promover":False}
    print(json.dumps(r,indent=2))
if __name__=="__main__":main()
