"""MRCF micro: deterministic local numerical series; no training on future observations."""
import math
import hashlib
import json
import numpy as np
from motor_tecnico import canonical
SCHEMA="series-experience/v1"
PRECISION={"alta":.02,"baixa":.15}
MAX_SERIES=64
MAX_SAMPLES=1024

def _number(v):
    if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e100:
        raise ValueError("numero finito, magnitude <= 1e100")
    return float(v)

def _label(v):
    if not isinstance(v,str) or not 1<=len(v)<=64 or any(not (c.isalnum() or c in "_-.") for c in v):
        raise ValueError("identificador invalido")
    return v

def validate(d):
    if not isinstance(d,dict) or set(d)!={"schema","series"} or d["schema"]!=SCHEMA:
        raise ValueError("contrato de series invalido")
    rows=d["series"]; ids=set(); groups={}; out=[]
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_SERIES: raise ValueError("limite de series")
    for row in rows:
        required={"id","group","unit_x","unit_y","samples","split"}
        if not isinstance(row,dict) or not required<=set(row) or set(row)-required-{"precision"}:
            raise ValueError("campos de serie invalidos; familia e rotulo proibidos")
        i,g=_label(row["id"]),_label(row["group"])
        for u in ("unit_x","unit_y"): _label(row[u])
        s=row["split"]; p=row.get("precision","alta")
        if i in ids or s not in ("train","holdout") or groups.get(g,s)!=s or p not in PRECISION: raise ValueError("ID, split ou precisao invalida")
        ids.add(i); groups[g]=s
        if not isinstance(row["samples"],list) or not 3<=len(row["samples"])<=MAX_SAMPLES: raise ValueError("limite de amostras")
        x=[]; y=[]
        for a in row["samples"]:
            if not isinstance(a,dict) or set(a)!={"x","y"}: raise ValueError("amostra invalida")
            x.append(_number(a["x"])); y.append(None if a["y"] is None else _number(a["y"]))
        if any(b<=a for a,b in zip(x,x[1:])): raise ValueError("x deve crescer estritamente")
        out.append((row,x,y,p))
    return out

def geometry(x,y):
    """3-point local interpolation on irregular x. No bridging missing samples."""
    obs=[v for v in y if v is not None]
    if len(obs)<3: return {"status":"abster","points":[],"peaks":[],"sign_changes":[]}
    points=[]; peaks=[]; signs=[]
    spacing=float(np.median(np.diff(x)))
    for i in range(1,len(x)-1):
        if any(v is None for v in y[i-1:i+2]): continue
        h0=x[i]-x[i-1]; h1=x[i+1]-x[i]
        if min(h0,h1)<spacing*1e-8 or max(h0,h1)>spacing*8: continue
        a=(y[i]-y[i-1])/h0; b=(y[i+1]-y[i])/h1
        d2=2*(b-a)/(h0+h1); d1=(h1*a+h0*b)/(h0+h1)
        # signed graph curvature, meaningful only when x and y units comparable
        k=d2/math.hypot(1,d1)/math.hypot(1,d1)/math.hypot(1,d1)
        if not all(math.isfinite(v) for v in (d1,d2,k)): continue
        points.append({"i":i,"x":x[i],"d1":d1,"d2":d2,"curvatura":k})
        if a>0>b or a<0<b: peaks.append({"i":i,"type":"max" if a>0 else "min","prominencia_local":min(abs(y[i]-y[i-1]),abs(y[i]-y[i+1]))})
    # Detect signs across an exact/near-zero run, never across missing index gaps.
    eps=max((abs(p["d2"]) for p in points),default=0)*1e-10
    last_sign=0; last_i=None
    for point in points:
        i=point["i"]
        if last_i is not None and i!=last_i+1:last_sign=0
        sign=1 if point["d2"]>eps else -1 if point["d2"]<-eps else 0
        if sign and last_sign and sign!=last_sign:signs.append(i)
        if sign:last_sign=sign
        last_i=i
    return {"status":"medido" if points else "abster","points":points,"peaks":peaks,"sign_changes":signs,
            "limite":"diferenças locais sem suavização; ruído/quantização podem gerar extremos espúrios"}

def parametric_curvature(t,x,y):
    """Signed planar curvature from sampled parameter; units of x and y must match."""
    if not (len(t)==len(x)==len(y)) or len(t)<3:raise ValueError("curva parametrica invalida")
    t=[_number(v) for v in t];x=[None if v is None else _number(v) for v in x];y=[None if v is None else _number(v) for v in y]
    if any(b<=a for a,b in zip(t,t[1:])):raise ValueError("parametro nao crescente")
    dx={p["i"]:p for p in geometry(t,x)["points"]};dy={p["i"]:p for p in geometry(t,y)["points"]}
    out=[]
    for i in sorted(dx.keys() & dy.keys()):
        a,b=dx[i],dy[i]; speed=math.hypot(a["d1"],b["d1"])
        if speed<=0 or not math.isfinite(speed):continue
        k=(a["d1"]/speed*b["d2"]-b["d1"]/speed*a["d2"])/speed/speed
        if math.isfinite(k):out.append({"i":i,"k":k})
    return out

def _predict(x,y,target,degree):
    valid=[(a,b) for a,b in zip(x[-16:],y[-16:]) if b is not None]
    if not valid: return None
    if degree==0: return valid[-1][1]
    if len(valid)<degree+4:return None
    t=np.array([a for a,b in valid]); z=np.array([b for a,b in valid])
    scale=float(t[-1]-t[0]); base=float(t[-1]); sy=max(float(np.max(abs(z-z[-1]))),1e-100)
    if scale<=0 or target-base>scale*.5: return None
    u=(t-base)/scale; v=(z-z[-1])/sy
    try:
        mat=np.vander(u,degree+1,increasing=True)
        if np.linalg.cond(mat)>1e8:return None
        coef=np.linalg.lstsq(mat,v,rcond=None)[0]
        result=float(z[-1]+sy*np.polynomial.polynomial.polyval((target-base)/scale,coef))
        return result if math.isfinite(result) else None
    except np.linalg.LinAlgError:return None

def forecast(x,y,p):
    """Forecast last timestamp from prefix only. Calibration entirely earlier than target."""
    if len(x)<30 or y[-2] is None:return {"status":"abster","reason":"historico_insuficiente"}
    prefixx=x[:-1]; prefixy=y[:-1]; obs=[v for v in prefixy if v is not None]
    if len(obs)<24:return {"status":"abster","reason":"observacoes_insuficientes"}
    # robust scale based on observed prefix only; near constant is measured explicitly.
    scale=max(float(np.quantile(obs,.95)-np.quantile(obs,.05)),max(abs(v) for v in obs)*1e-12,1e-100)
    # train model choice from first 60% prefix, calibrate on later disjoint prefix.
    cut=max(15,int(len(prefixx)*.6))
    errors={}
    for degree in (0,1,2):
        es=[]
        for j in range(10,cut):
            if prefixy[j] is None:continue
            pred=_predict(prefixx[:j],prefixy[:j],prefixx[j],degree)
            if pred is not None:es.append(abs(pred-prefixy[j])/scale)
        if len(es)>=5:errors[degree]=float(np.mean(es))
    if not errors:return {"status":"abster","reason":"escolha_sem_dados"}
    chosen=min(errors,key=lambda k:(errors[k],k)); residual=[]
    for j in range(cut,len(prefixx)):
        if prefixy[j] is None:continue
        pred=_predict(prefixx[:j],prefixy[:j],prefixx[j],chosen)
        if pred is not None:residual.append(abs(pred-prefixy[j]))
    pred=_predict(prefixx,prefixy,x[-1],chosen); baseline=_predict(prefixx,prefixy,x[-1],0)
    if len(residual)<9 or pred is None:return {"status":"abster","reason":"calibracao_insuficiente","baseline":baseline}
    # empirical rolling residual band, not guaranteed conformal coverage on dependent data
    rank=min(len(residual)-1,max(0,math.ceil(.9*(len(residual)+1))-1))
    radius=sorted(residual)[rank]
    tol=PRECISION[p]*scale
    if radius>tol:
        return {"status":"abster","reason":"incerteza_acima_tolerancia","baseline":baseline,"scale":scale,"radius":radius,"tolerance":tol,"degree":chosen}
    return {"status":"previsto","prediction":pred,"lower":pred-radius,"upper":pred+radius,"baseline":baseline,"scale":scale,"radius":radius,"tolerance":tol,"degree":chosen,"calibration_n":len(residual)}

def analisar_micro(d):
    results=[]
    for row,x,y,p in validate(d):
        results.append({"id":row["id"],"group":row["group"],"split":row["split"],"precision":p,
                        "unit_x":row["unit_x"],"unit_y":row["unit_y"],
                        "geometry":geometry(x,y),"forecast":forecast(x,y,p)})
    return {"schema":"mrcf.resultado.micro.v1","event_id":hashlib.sha256(canonical(d)).hexdigest(),"series":results,
            "intervalo":"faixa empirica de residuos prequenciais, sem garantia de cobertura temporal"}


