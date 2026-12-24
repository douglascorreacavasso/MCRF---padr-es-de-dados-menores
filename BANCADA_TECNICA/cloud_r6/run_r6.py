"""One independent audit of R5 frozen synthetic policy; no arbitrary input."""
import pathlib,sys,json,time,math
import numpy as np
P=pathlib.Path(__file__).resolve().parent;ROOT=P.parents[1]
sys.path.insert(0,str(P.parent/"cloud_r5"))
import run_r5 as r5
OUT=ROOT/".r6-checkpoint"
SEEDS=range(98000,98200)
FAMILIES=("stationary","heteroskedastic","interior_missing","surprise")
SRC=P.parent/"cloud_r5"/"run_r5.py"; CAL=P.parent/"cloud_r5"/"calibration.json"
SRC_SHA="3f10ea7aa444c2a924f0faf8cf6d9caa7350f82eca50433c15bff9d8df16da21"
CAL_SHA="da0ead8415346b05557fd341f08c54c485c137e1b9c19c2926774378f9b43fcd"
def generate(seed,family):
    stratum=(seed-SEEDS.start)//40; rng=np.random.default_rng(seed)
    rho=float(rng.uniform(.35+.1*stratum,.45+.1*stratum))
    e=rng.standard_t(6,193)*math.sqrt(4/6)*math.sqrt(1-rho*rho)
    if family=="heteroskedastic":e*=np.where(((np.arange(193)//16)+(seed%2))%2==0,.4,2.)
    x=np.empty(193); x[0]=e[0]
    for i in range(1,len(x)):x[i]=rho*x[i-1]+e[i]
    y=x[64:-1].copy(); target=float(x[-1]); assert len(y)==128
    if family=="interior_missing":y[27]=np.nan;y[91]=np.nan
    if family=="surprise":target+=5
    return y,target,rho,stratum
def evaluate(seed,family,cal):
    y,target,rho,stratum=generate(seed,family)
    pol,why,norm,f=r5.policy(y,cal["train"]["thresholds"])
    inp=r5.sha(r5.canon([float(x) if np.isfinite(x) else None for x in y]))
    methods={}
    for k,o in pol.items():
        if o is None:methods[k]={"accept":False}
        else:
            err=abs(o["prediction"]-target);radius=cal["cal"]["multipliers"][k]*o["scale"]
            methods[k]={"accept":True,"normalized_error":err/norm,"covered":err<=radius,"normalized_radius":radius/norm,"useful":err<=norm}
    return {"id":f"micro-r6-{seed}-{family}","seed":seed,"stratum":stratum,"rho":rho,"regime":family,"partition":"generalization_holdout","prefix_sha256":inp,"guard_reason":why,"drift_features":f,"methods":methods}
def wilson(k,n):
    if not n:return None
    p=k/n;z=1.96;d=1+z*z/n;mid=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0,mid-h),min(1,mid+h)]
def metrics(rows):
    result={}
    for k in r5.METHODS:
        m=r5.metric(rows,k);acc=[z["methods"][k] for z in rows if z["methods"][k]["accept"]]
        m["decision_wilson95"]=wilson(len(acc),len(rows));m["coverage_wilson95"]=wilson(sum(z["covered"] for z in acc),len(acc));result[k]=m
    common=[z for z in rows if z["methods"]["A"]["accept"] and z["methods"]["C"]["accept"]]
    ma=float(np.mean([z["methods"]["A"]["normalized_error"] for z in common])) if common else None
    mc=float(np.mean([z["methods"]["C"]["normalized_error"] for z in common])) if common else None
    result.update(common_AC=len(common),common_A_mae=ma,common_C_mae=mc,common_gain=1-mc/ma if ma and mc is not None else None)
    return result
def gate(groups):
    checks={}
    for i in range(5):
        g=groups["stationary"][str(i)];c=g["C"];a=g["A"]
        checks[f"stratum_{i}_accept"]=c["acceptance"]>=.75
        checks[f"stratum_{i}_coverage"]=c["coverage"] is not None and c["coverage"]>=.8
        checks[f"stratum_{i}_mae_noninferior"]=g["common_gain"] is not None and g["common_gain"]>=0
        checks[f"stratum_{i}_useful_loss"]=a["useful"]-c["useful"]<=.15+1e-12
    checks["missing_fail_closed"]=groups["interior_missing"]["all"]["C"]["accepted"]==0
    return {"passed":all(checks.values()),"checks":checks}
def run():
    if len(sys.argv)!=1:raise SystemExit("fixed scope")
    start=time.monotonic()
    assert r5.fh(SRC)==SRC_SHA and r5.fh(CAL)==CAL_SHA
    cal=json.loads(CAL.read_bytes());OUT.mkdir(exist_ok=True)
    spec={"schema":"mrcf-r6-generalization/1","source_sha256":r5.fh(pathlib.Path(__file__)),"prereg_sha256":r5.fh(P/"PREREG.md"),"frozen_parent":"422f01932e1e42438d315f4c5228dceafb7f5940","frozen_source_sha256":SRC_SHA,"frozen_calibration_sha256":CAL_SHA,"seeds":[SEEDS.start,SEEDS.stop-1],"families":list(FAMILIES)}
    pin=r5.sha(r5.canon(spec));rows=[];new=0;reused=0
    for s in SEEDS:
        rec,fresh=r5.checkpoint(OUT/f"seed-{s}.json",pin,lambda:[evaluate(s,f,cal) for f in FAMILIES])
        assert [z["id"] for z in rec]==[f"micro-r6-{s}-{f}" for f in FAMILIES]
        assert rec[0]["prefix_sha256"]==rec[-1]["prefix_sha256"]
        assert all(rec[0]["methods"][k]["accept"]==rec[-1]["methods"][k]["accept"] for k in r5.METHODS)
        rows.extend(rec);new+=fresh;reused+=not fresh
        if s%25==24:print(f"durable {len(rows)} cases",flush=True)
    assert len(rows)==800 and len({z["id"] for z in rows})==800
    groups={}
    for f in FAMILIES:
        sub=[r for r in rows if r["regime"]==f];groups[f]={"all":metrics(sub)}
        for i in range(5):
            rr=[r for r in sub if r["stratum"]==i];assert len(rr)==40;groups[f][str(i)]=metrics(rr)
    g=gate(groups)
    summary={"schema":"mrcf-r6-generalization/1","spec":spec,"pin":pin,"counts":{"new_holdout":800,"new_seeds":200,"train":0,"calibration":0},"checkpoint":{"new":new,"reused":reused},"results":groups,"gate":g,"prior_reexecution":0,"threshold_retuning":False,"runtime_llm_calls":0,"elapsed_seconds":time.monotonic()-start,"limits":"one synthetic family generalization audit; no real/operational inference; final MRCF round"}
    r5.atomic(OUT/"summary.json",r5.canon(summary));r5.atomic(OUT/"calibration.json",r5.canon({"frozen_calibration_sha256":CAL_SHA,"values":cal,"recalibrated":False}))
    r5.atomic(OUT/"experience.jsonl",b"".join(r5.canon({"record":r,"digest":r5.sha(r5.canon(r))})+b"\n" for r in rows))
    print(json.dumps({"gate":g,"aggregate":{f:groups[f]["all"] for f in FAMILIES},"elapsed":summary["elapsed_seconds"]},indent=2),flush=True)
if __name__=="__main__":run()
