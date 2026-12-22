"""MLP em sombra V2. Nunca executa hipótese macro nem muda resultados p/q."""
import hashlib
import json
import math
import numpy as np
from blocos_tecnicos import Cache
from prova_sombra_neural import train

TRAIN=("linear","cubic","hill","plateau")
HOLD=("log","sigmoid","cross","piece")

def generate(family,seed):
    g=np.random.default_rng(seed)
    funcs={"linear":lambda t:t,"cubic":lambda t:t**3,"hill":lambda t:t/(.5+t),"plateau":lambda t:min(t,.65),
      "log":lambda t:math.log1p(5*t),"sigmoid":lambda t:1/(1+math.exp(-8*(t-.44))),
      "cross":lambda t:math.sqrt(t)*.78+.06*math.sin(7*t),"piece":lambda t:.4*t if t<.38 else t-.25}
    t=funcs[family];n=6+int(g.integers(0,7));quality=(seed%6)
    mode=("null" if quality==0 else "mudanca" if quality==1 else "fraco" if quality==2 else "estavel")
    result=dict(dominio="benchmark-tecnico-civil",independencia_blocos=True,correcao="BY")
    scale=g.uniform(24,88);noise=g.uniform(2,18)
    for lot,side in enumerate(["descoberta","confirmacao"]):
        blocks=[]
        for i in range(n):
            a,b=g.uniform(.1,.9,2)
            lat=170;mem=420
            if mode=="estavel":lat+=scale*(t(a)+.8*t(b));mem+=scale*t(b)
            elif mode=="fraco":lat+=.35*scale*t(a);mem+=.3*scale*t(b)
            elif mode=="mudanca":lat+=scale*t(a)*(1 if lot==0 else -1);mem+=.7*scale*t(b)
            lat+=g.normal(0,noise);mem+=g.normal(0,noise)
            rr=[]
            for j in range(4):
                rr.append(dict(cpu_pct=float(a*100),fila=int(b*100),latencia_ms=float(lat+g.normal(0,1)),
                    memoria_mb=float(mem+g.normal(0,1)),falha=int(g.random()<(.08+.55*b if mode=="estavel" else .24))))
            blocks.append(dict(bloco=hashlib.sha256(f"v2:{seed}:{lot}:{i}".encode()).hexdigest()[:16],linhas=rr))
        result[side]=blocks
    return result,mode

def experiment():
    c=Cache()
    def split(fs,start):
        data=[]
        for i,f in enumerate(fs):
            for j in range(12):
                d,mode=generate(f,start+i*100+j)
                result,_=c.run(d)
                x=[]; labels=[]
                for a in result["achados"]:
                    o=a["descoberta"];ci=o["intervalo"]
                    x.append([o["N"]/32,o["rho"] or 0.,-math.log10(o["q_decisao"]),o["estabilidade"] or 0.,
                              (ci[1]-ci[0]) if ci else 1.])
                    labels.append(a["estado"]=="replicado")
                data.append((f,mode,x,labels))
        return data
    trainset=split(TRAIN,11000); val=split(HOLD,22000)
    X=np.array([x for _,_,xx,_ in trainset for x in xx]); y=np.array([v for _,_,_,yy in trainset for v in yy],float)
    (mu,sd,w,b,v,c0),loss=train(X,y)
    base=nn=absn=eligible=0; counts={}
    for f,mode,x,yy in val:
        x=np.asarray(x);z=(x-mu)/sd
        p=1/(1+np.exp(-np.clip(np.tanh(z@w+b)@v+c0,-32,32)))
        rank0=int(np.argmax(np.maximum(0,x[:,1])*np.maximum(.03,x[:,2])*(.55+.45*x[:,3])))
        order=np.argsort(p); i=int(order[-1])
        abst=p[i]<.65 or p[i]-p[order[-2]]<.08 or np.max(np.abs(z[i]))>4.5
        if abst:i=rank0
        absn+=int(abst);eligible+=int(any(yy));base+=int(yy[rank0]);nn+=int(yy[i])
        k=counts.setdefault(f,[0,0,0]);k[0]+=1;k[1]+=int(yy[rank0]);k[2]+=int(yy[i])
    r=dict(treino=len(trainset),reserva=len(val),candidatos_treino=len(y),familias_treino=TRAIN,familias_reserva=HOLD,
        perda=loss,controles_nulos=sum(mode=="null" for _,mode,_,_ in val),
        sinais_fracos=sum(mode=="fraco" for _,mode,_,_ in val),abstencoes=absn,casos_elegiveis=eligible,
        primeira_revisao_baseline=base,primeira_revisao_mlp=nn,por_familia_tabelas_baseline_mlp=counts,
        comum={"modo":"sombra", "p_q_alterados":False,"ativado":False,"pesos_salvos":False})
    print(json.dumps(r,indent=2))
if __name__=="__main__":experiment()
