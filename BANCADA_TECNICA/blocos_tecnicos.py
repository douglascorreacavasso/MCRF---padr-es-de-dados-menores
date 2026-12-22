"""V2: unidade experimental = bloco, nunca a linha dependente dentro dele."""
from collections import OrderedDict
from copy import deepcopy
from itertools import permutations
import hashlib
import math
import re
import threading
import numpy as np
from motor_tecnico import canonical, COLUMNS, HYPOTHESES, DOMINIO, OPAQUE, internal_rank, adjust

METHOD="blocos-spearman-exato-mc-v2"
MIN_BLOCKS=6
EXACT_UP_TO=7
MAX_BLOCKS=32
MAX_ROWS=24
MC=4095
BOOT=399
MIN_EFFECT=.45
MIN_STABILITY=.8
DRIFT_LIMIT=2.5
_FINGERPRINT=re.compile(r"^[0-9a-f]{64}$")
_RELEASE=re.compile(r"^[a-zA-Z0-9.-]{1,32}$")
_perm_cache={}
_perm_lock=threading.Lock()

def normalize_macro(hint):
    if hint is None:return None
    if not isinstance(hint,dict) or set(hint)!={"schema","dominio","hipotese","origem_fingerprint","versao_emissor"}:
        raise ValueError("Ponte macro aceita apenas hipótese técnica minimizada, sem dados ou comandos.")
    if hint["schema"]!="mrc.hipotese.tecnica.v1" or hint["dominio"]!=DOMINIO or not isinstance(hint["hipotese"],str) or hint["hipotese"] not in HYPOTHESES:
        raise ValueError("Hipótese macro ou domínio fora do contrato.")
    if not isinstance(hint["origem_fingerprint"],str) or not _FINGERPRINT.fullmatch(hint["origem_fingerprint"]):
        raise ValueError("Fingerprint macro inválido.")
    if not isinstance(hint["versao_emissor"],str) or not _RELEASE.fullmatch(hint["versao_emissor"]):
        raise ValueError("Versão macro inválida.")
    return dict(hint)

def validate(d):
    if not isinstance(d,dict) or set(d)!={"dominio","independencia_blocos","correcao","descoberta","confirmacao"}:
        raise ValueError("Contrato V2 exige dois lotes de blocos independentes.")
    if d["dominio"]!=DOMINIO or d["independencia_blocos"] is not True or d["correcao"] not in ("BY","Holm","BH"):
        raise ValueError("Domínio, correção ou independência dos blocos fora do contrato.")
    keys=set()
    normalized=[]
    blocks=[]
    sizes=[]
    for label in ["descoberta","confirmacao"]:
        group=d[label]
        if not isinstance(group,list) or not 1<=len(group)<=MAX_BLOCKS:raise ValueError("Aceita de 1 a 32 blocos por lote.")
        canon=[]; reduced=[];count=0
        for block in group:
            if not isinstance(block,dict) or set(block)!={"bloco","linhas"}:
                raise ValueError("Cada bloco exige chave opaca e linhas numéricas.")
            key=block["bloco"];rows=block["linhas"]
            if not isinstance(key,str) or not OPAQUE.fullmatch(key) or key in keys:
                raise ValueError("Identificador de bloco inválido ou repetido entre lotes.")
            keys.add(key)
            if not isinstance(rows,list) or not 3<=len(rows)<=MAX_ROWS:
                raise ValueError("Cada bloco precisa ter de 3 a 24 leituras.")
            rr=[]
            for r in rows:
                if not isinstance(r,dict) or set(r)!=set(COLUMNS):raise ValueError("Coluna não técnica ou formato inválido.")
                for c,m in COLUMNS.items():
                    v=r[c]
                    if type(v) not in (int,float) or not 0<=v<=m:raise ValueError("Valores fora do contrato.")
                if int(r["fila"])!=r["fila"] or r["falha"] not in (0,1):raise ValueError("Fila inteira e falha binária são obrigatórias.")
                rr.append(tuple(float(r[c]) for c in COLUMNS))
            rr.sort()
            x=np.asarray(rr)
            # Mediana para métricas numéricas; média de falhas, que é proporção por bloco.
            summary=np.median(x,axis=0); summary[-1]=x[:,-1].mean()
            reduced.append((key,summary));canon.append((key,rr));count+=len(rr)
        a=np.stack([v for _,v in sorted(reduced)])
        blocks.append(dict(zip(COLUMNS,a.T)));normalized.append(sorted(canon));sizes.append(count)
    identity=hashlib.sha256(canonical([METHOD,d["correcao"],normalized])).hexdigest()
    return blocks,sizes,identity

def rho(a,b):
    ar=internal_rank(a); br=internal_rank(b)
    ar=ar-ar.mean();br=br-br.mean()
    den=np.linalg.norm(ar)*np.linalg.norm(br)
    return float(np.clip(ar@br/den,-1,1)) if den else None

def permutations_index(n):
    with _perm_lock:
        if n not in _perm_cache:_perm_cache[n]=np.asarray(list(permutations(range(n))),dtype=np.int16)
        return _perm_cache[n]

def infer(a,b,s):
    n=len(a);r=rho(a,b) if n>=MIN_BLOCKS else None
    if r is None:return dict(rho=None,p=1.,N=n,perm="abster",perm_n=0,estabilidade=None,intervalo=None,bootstrap_validos=0)
    ar=internal_rank(a); br=internal_rank(b); ar=ar-ar.mean();br=br-br.mean()
    den=float(np.linalg.norm(ar)*np.linalg.norm(br))
    if n<=EXACT_UP_TO:
        ix=permutations_index(n); stats=np.sum(br[ix]*ar,axis=1)/den
        p=float(np.sum(stats>=r-1e-12))/len(ix);modo="exata";pn=len(ix)
    else:
        rng=np.random.default_rng(s)
        ix=np.asarray([rng.permutation(n) for _ in range(MC)])
        stats=np.sum(br[ix]*ar,axis=1)/den
        p=float(1+np.sum(stats>=r-1e-12))/(1+MC);modo="monte-carlo";pn=MC
    # Deixar cada bloco de fora, mantendo os outros emparelhamentos.
    loo=[]
    for i in range(n):
        keep=np.arange(n)!=i
        loo.append(rho(a[keep],b[keep]))
    stable=sum(v is not None and v>=MIN_EFFECT for v in loo)/n
    interval=None;valid=0
    if n>=8:
        rng=np.random.default_rng(s+80801)
        values=[]
        for ix in rng.integers(0,n,size=(BOOT,n)):
            v=rho(a[ix],b[ix])
            if v is not None:values.append(v)
        valid=len(values)
        if valid>=.8*BOOT:interval=[float(x) for x in np.quantile(values,[.025,.975])]
    return dict(rho=r,p=p,N=n,perm=modo,perm_n=pn,estabilidade=stable,intervalo=interval,bootstrap_validos=valid)

def multiple(p,method):
    if method in ("BY","BH"):return adjust(p,arbitrary=method=="BY")
    order=np.argsort(p,kind="stable");a=np.asarray(p);n=len(p)
    out=np.empty(n);out[order]=np.minimum(1.,np.maximum.accumulate(a[order]*(n-np.arange(n))))
    return out

def shift(a,b):
    med_a=float(np.median(a));med_b=float(np.median(b))
    # Within-lot spread, never pooled across shifted means.
    s=.7413*(float(np.quantile(a,.75)-np.quantile(a,.25))+float(np.quantile(b,.75)-np.quantile(b,.25)))/2
    if s<=1e-9:return 0. if abs(med_a-med_b)<=1e-9 else None
    return abs(med_a-med_b)/s

def engine(blocks,sizes,ident,correcao,hint=None):
    N=(len(blocks[0]["fila"]),len(blocks[1]["fila"]))
    a,b=blocks
    trials=[]
    for lay,block in enumerate(blocks):
        z=[infer(block[x],block[y],7121+lay*9929+j*309) for j,(x,y) in enumerate(HYPOTHESES.values())]
        ps=[q["p"] for q in z]
        qvals=multiple(ps,correcao)
        guard=multiple(ps,"BY" if correcao=="BH" else correcao)
        for item,q,qg in zip(z,qvals,guard):item.update(q=float(q),q_decisao=float(qg))
        trials.append(z)
    report=[]
    for j,(key,(x,y)) in enumerate(HYPOTHESES.items()):
        l,r=trials[0][j],trials[1][j]
        qual={v:shift(a[v],b[v]) for v in (x,y)}
        drift=any(t is None or t>DRIFT_LIMIT for t in qual.values())
        why="confirmacao_pendente"
        if l["rho"] is None or r["rho"] is None:state="abster";why="blocos_insuficientes_ou_constante"
        elif drift:state="abster";why="deriva_marginal_de_bloco"
        elif min(l["rho"],r["rho"])<MIN_EFFECT:state="nao-replicado";why="efeito_ou_direcao"
        elif max(l["q_decisao"],r["q_decisao"])>.05:state="nao-replicado";why="q_acima_do_limite"
        elif min(l["estabilidade"],r["estabilidade"])<MIN_STABILITY:state="abster";why="sensivel_a_um_bloco"
        else:state="replicado";why="criterios_de_replicacao_satisfeitos"
        report.append(dict(id=key,n_descoberta=N[0],n_confirmacao=N[1],estado=state,motivo=why,
           descoberta=l,confirmacao=r,deriva=qual))
    visibility=None
    if hint:
        chosen=next(r for r in report if r["id"]==hint["hipotese"])
        visibility={"schema":"mrcf.feedback.blocos.v2","hipotese":hint["hipotese"],"origem_fingerprint":hint["origem_fingerprint"],
          "versao_emissor":hint["versao_emissor"],"estado":chosen["estado"],"autoexecutado":False,
          "proveniencia":"referência declarada pelo operador; não é assinatura autenticada"}
    eid=hashlib.sha256(canonical([ident,hint])).hexdigest()
    return dict(schema="mrcf.resultado.blocos.v2",event_id=eid,dominio=DOMINIO,metodo=METHOD,correcao=correcao,
        correcao_decisao="BY" if correcao=="BH" else correcao,
        total_linhas=f"{sizes[0]}/{sizes[1]}",total_blocos=f"{N[0]}/{N[1]}",achados=report,feedback_macro=visibility)

class Cache:
    """LRU do relatório mínimo, sem linhas, sem reusar mudança de método/entrada."""
    def __init__(self,limit=64):
        if not 1<=limit<=128:raise ValueError("Cache fora da configuração.")
        self.limit=limit;self.data=OrderedDict();self.lock=threading.Lock()
    def run(self,doc,macro=None):
        hint=normalize_macro(macro)
        blocks,sizes,ident=validate(doc)
        cachekey=(ident,canonical(hint))
        with self.lock:
            if cachekey in self.data:
                self.data.move_to_end(cachekey);return deepcopy(self.data[cachekey]),True
        ans=engine(blocks,sizes,ident,doc["correcao"],hint)
        with self.lock:
            self.data[cachekey]=deepcopy(ans)
            self.data.move_to_end(cachekey)
            if len(self.data)>self.limit:self.data.popitem(last=False)
        return ans,False

def demo(seed=11,n=8,kind="positivo",m=4,correcao="BY"):
    rng=np.random.default_rng(seed)
    doc=dict(dominio=DOMINIO,independencia_blocos=True,correcao=correcao)
    for cohort,k in enumerate(["descoberta","confirmacao"]):
        a=np.linspace(25,75,n)+rng.normal(0,1,n)
        drift=160 if kind=="deriva" and cohort else 0
        if kind=="nulo": lat=90+rng.uniform(2,74,n)
        elif kind=="constante": lat=np.full(n,110.)
        elif kind=="inversao" and cohort: lat=172-1.*a+rng.normal(0,1,n)
        else:lat=44+1.35*a+rng.normal(0,1.9,n)
        fila=np.clip(rng.integers(1,14,n),0,200)
        mem=rng.uniform(200,310,n)
        blocks=[]
        for i in range(n):
            key=hashlib.sha256(f"blocos:{seed}:{cohort}:{i}".encode()).hexdigest()[:16]
            rows=[]
            for j in range(m):
                nc=0. if kind=="constante" else rng.normal(0,.5)
                rows.append(dict(cpu_pct=float(a[i]),latencia_ms=float(lat[i]+nc+drift),memoria_mb=float(mem[i]),fila=int(fila[i]),falha=int((i+j)%7==0)))
            blocks.append(dict(bloco=key,linhas=rows))
        doc[k]=blocks
    return doc
