"""Optional uncertainty guard for authored synthetic one-step series, no future labels."""
import math
import numpy as np
from micro_series import validate,forecast,_predict

def _q(xs):return float(np.quantile(xs,.90,method="higher"))

def guard_forecast(x,y,p):
    old=forecast(x,y,p)
    def stop(reason,**meta):return {"status":"abster","reason":reason,"previous":old,**meta}
    if old["status"]!="previsto":return stop("baseline_abstained")
    prefixx=x[:-1];prefixy=y[:-1]
    valid=[a for a,b in zip(prefixx[-16:],prefixy[-16:]) if b is not None]
    if len(valid)<3 or x[-1]-valid[-1]>.5*(valid[-1]-valid[0]):return stop("horizonte_acima_suporte")
    errors=[]
    for j in range(max(10,len(prefixx)-24),len(prefixx)):
        if prefixy[j] is None:continue
        pred=_predict(prefixx[:j],prefixy[:j],prefixx[j],old["degree"])
        if pred is not None:errors.append(abs(pred-prefixy[j]))
    recent=errors[-8:];prior=errors[:-8]
    if len(recent)<6 or len(prior)<8:return stop("calibracao_recente_insuficiente")
    scale=old["scale"];qrecent=_q(recent);qprior=_q(prior)
    meta={"q_recent":qrecent,"q_prior":qprior,"recent_n":len(recent),"prior_n":len(prior),"tolerance":old["tolerance"],"scale":scale}
    if max(recent)>max(4*old["radius"],.06*scale) or qrecent>3*max(qprior,.002*scale) and qrecent>.03*scale:
        return stop("ruptura_observada_ou_extremo",**meta)
    radius=max(old["radius"],qrecent,.005*scale)
    if radius>old["tolerance"]:return stop("raio_recente_acima_tolerancia",radius=radius,**meta)
    pred=old["prediction"]
    if not all(math.isfinite(v) for v in (pred-radius,pred+radius)):return stop("intervalo_nao_finito",**meta)
    return {"status":"previsto","prediction":pred,"lower":pred-radius,"upper":pred+radius,"radius":radius,"previous":old,**meta}

def analisar_incerteza(d,*,synthetic=False):
    if synthetic is not True:raise ValueError("Somente series sinteticas declaradas")
    results=[]
    for row,x,y,p in validate(d):
        if y[-1] is not None:raise ValueError("Alvo final deve ser null; sem acesso a valor futuro")
        results.append({"id":row["id"],"group":row["group"],"precision":p,"split":row["split"],"forecast":guard_forecast(x,y,p)})
    return {"schema":"mrcf.micro.uncertainty-result/v1","series":results,"scope":"prequential recent empirical uncertainty under synthetic history; no guarantee under temporal dependence"}
