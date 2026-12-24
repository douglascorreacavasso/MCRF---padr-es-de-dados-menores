"""Independent closed synthetic AR prefix audit; no external inputs."""
import hashlib,json,math,os,pathlib,sys,tempfile,time
import numpy as np
P=pathlib.Path(__file__).resolve().parent;ROOT=P.parents[1]
OUT=ROOT/".r5-checkpoint"
TRAIN=range(94000,94128); CAL=range(95000,95256); HOLD=range(96000,96100)
REG=("null","level","variance","trend","ood_high","ood_negative","missing","constant","unstable","surprise")
METHODS=("A","B","C")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def fh(x):return sha(x.read_bytes())
def atomic(path,data):
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".r5-")
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        fd=os.open(path.parent,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def generate(seed,reg):
    rng=np.random.default_rng(seed);rho={"ood_high":.97,"ood_negative":-.65,"unstable":1.02}.get(reg,.65)
    innov=rng.standard_t(6,193)*math.sqrt(4/6)*math.sqrt(max(.01,1-rho*rho))
    x=np.empty(193);x[0]=innov[0]
    for i in range(1,len(x)):x[i]=rho*x[i-1]+innov[i]
    v=x[64:].copy();assert len(v)==129
    if reg=="level":v[96:]+=3
    if reg=="variance":v[96:]*=3
    if reg=="trend":v[96:]+=np.linspace(0,5,33)
    if reg=="constant":v[:]=2
    if reg=="surprise":v[-1]+=5
    prefix=v[:-1].copy();target=float(v[-1])
    if reg=="missing":prefix[40]=np.nan;prefix[-1]=np.nan
    return prefix,target
def fit(y):
    if len(y)!=128 or not np.all(np.isfinite(y)):return None,"invalid_prefix"
    a=y[:-1];b=y[1:];ac=a-a.mean();den=float(ac@ac)
    if float(y.std())<1e-8 or den<1e-10:return None,"no_variance"
    phi=float(ac@(b-b.mean())/den)
    if abs(phi)>=.995:return None,"unstable_fit"
    intercept=float(b.mean()-phi*a.mean());res=b-(intercept+phi*a)
    sigma=float(np.sqrt(np.mean(res*res)))
    if not math.isfinite(sigma) or sigma<1e-8:return None,"no_residual_scale"
    return {"prediction":intercept+phi*float(y[-1]),"scale":sigma,"phi":phi},"ok"
def lag(x):
    a=x[:-1]-np.mean(x[:-1]);b=x[1:]-np.mean(x[1:]);den=float(np.sqrt((a@a)*(b@b)))
    return float(a@b/den) if den>1e-10 else 0.
def features(y):
    a,b=y[:96],y[96:];s1=float(np.std(a));s2=float(np.std(b))
    if min(s1,s2)<1e-8:return None
    return [abs(float(b.mean()-a.mean()))/s1,abs(math.log(s2/s1)),abs(lag(b)-lag(a))]
def policy(y,thresholds):
    finite=y[np.isfinite(y)]
    norm=max(float(finite.std()) if len(finite)>1 else 0,1e-8)
    A={"prediction":float(y[-1]),"scale":norm} if len(finite)>1 and np.isfinite(y[-1]) and norm>1e-8 else None
    B,reason=fit(y)
    fv=features(y) if B is not None else None
    pass_guard=B is not None and .2<=B["phi"]<=.88 and fv is not None and all(v<=t for v,t in zip(fv,thresholds))
    return {"A":A,"B":B,"C":B if pass_guard else None},"ok" if pass_guard else ("support_or_drift" if B is not None else reason),norm,fv
def quant(x,p):
    a=sorted(float(v) for v in x);assert len(a)>=20
    return a[min(len(a)-1,math.ceil((len(a)+1)*p)-1)]
def checkpoint(path,pin,make):
    if path.exists():
        x=json.loads(path.read_bytes());assert x["pin"]==pin and sha(canon(x["record"]))==x["sha256"]
        return x["record"],False
    r=make();atomic(path,canon({"pin":pin,"record":r,"sha256":sha(canon(r))}))
    x=json.loads(path.read_bytes());assert x["pin"]==pin and sha(canon(x["record"]))==x["sha256"]
    return x["record"],True
def train():
    fs=[]
    for s in TRAIN:
        y,_=generate(s,"null");fs.append(features(y))
    assert all(f is not None for f in fs)
    return {"n":len(fs),"thresholds":[quant([f[i] for f in fs],.975) for i in range(3)],"partition":[TRAIN.start,TRAIN.stop-1]}
def calibrate(t):
    scores={k:[] for k in METHODS}
    for s in CAL:
        y,target=generate(s,"null");pol,_,_,_=policy(y,t)
        for k,o in pol.items():
            if o is not None:scores[k].append(abs(o["prediction"]-target)/o["scale"])
    return {"partition":[CAL.start,CAL.stop-1],"accepted":{k:len(v) for k,v in scores.items()},"multipliers":{k:quant(v,.9) for k,v in scores.items()}}
def evaluate(s,r,t,cal):
    y,target=generate(s,r);pol,why,norm,f=policy(y,t)
    inp=sha(canon([float(v) if np.isfinite(v) else None for v in y]))
    out={}
    for k,o in pol.items():
        if o is None:out[k]={"accept":False}
        else:
            err=abs(o["prediction"]-target);radius=cal["multipliers"][k]*o["scale"]
            out[k]={"accept":True,"normalized_error":err/norm,"covered":err<=radius,"normalized_radius":radius/norm,"useful":err<=norm}
    return {"id":f"micro-r5-{s}-{r}","seed":s,"regime":r,"partition":"holdout","prefix_sha256":inp,"guard_reason":why,"drift_features":f,"methods":out}
def metric(rows,k):
    acc=[r["methods"][k] for r in rows if r["methods"][k]["accept"]];n=len(acc);total=len(rows)
    return {"n":total,"accepted":n,"acceptance":n/total,"abstention":1-n/total,"coverage":sum(z["covered"] for z in acc)/n if n else None,"mae_norm":float(np.mean([z["normalized_error"] for z in acc])) if n else None,"radius_norm":float(np.mean([z["normalized_radius"] for z in acc])) if n else None,"useful":sum(z["useful"] for z in acc)/total}
def aggregate(rows):
    result={}
    for r in REG:
        sub=[z for z in rows if z["regime"]==r];c=[z for z in sub if z["methods"]["C"]["accept"] and z["methods"]["A"]["accept"]]
        a=float(np.mean([z["methods"]["A"]["normalized_error"] for z in c])) if c else None
        b=float(np.mean([z["methods"]["C"]["normalized_error"] for z in c])) if c else None
        result[r]={**{k:metric(sub,k) for k in METHODS},"common_AC":len(c),"common_A_mae":a,"common_C_mae":b,"gain":1-b/a if a and b is not None else None}
    return result
def gate(r):
    s=r["null"];c=s["C"]
    g={"stable_accept":c["acceptance"]>=.8,"stable_coverage":c["coverage"] is not None and c["coverage"]>=.85,"same_subset_mae_gain":s["gain"] is not None and s["gain"]>=.05,"useful_loss_vs_B":s["B"]["useful"]-c["useful"]<=.15+1e-12}
    for k,v in {"ood_high":.8,"ood_negative":.8,"unstable":.95,"level":.7,"variance":.7,"trend":.7,"missing":1.,"constant":1.}.items():g[k+"_reject"]=r[k]["C"]["abstention"]>=v-1e-12
    return {"checks":g,"passed":all(g.values())}
def run():
    if len(sys.argv)!=1:raise SystemExit("fixed synthetic scope")
    start=time.monotonic();OUT.mkdir(exist_ok=True)
    spec={"schema":"mrcf-r5-checkpoint/1","source":fh(pathlib.Path(__file__)),"prereg":fh(P/"PREREG.md"),"train":[TRAIN.start,TRAIN.stop-1],"cal":[CAL.start,CAL.stop-1],"hold":[HOLD.start,HOLD.stop-1],"regimes":REG}
    pin=sha(canon(spec))
    tr,newtr=checkpoint(OUT/"train.json",pin,train);t=tr["thresholds"]
    cal,newcal=checkpoint(OUT/"cal.json",pin,lambda:calibrate(t))
    holdpin=sha(canon([pin,tr,cal]));rows=[];new=0;existing=0
    for s in HOLD:
        rec,fresh=checkpoint(OUT/f"seed-{s}.json",holdpin,lambda:[evaluate(s,r,t,cal) for r in REG])
        assert [z["id"] for z in rec]==[f"micro-r5-{s}-{r}" for r in REG]
        assert rec[0]["prefix_sha256"]==rec[-1]["prefix_sha256"]
        assert rec[0]["guard_reason"]==rec[-1]["guard_reason"]
        rows.extend(rec);new+=fresh;existing+=not fresh
        if s%10==9:print(f"durable holdout cases {len(rows)} fresh_seeds {new} reused {existing}",flush=True)
    assert len(rows)==1000 and len({r["id"] for r in rows})==1000
    result=aggregate(rows);g=gate(result)
    summary={"schema":"mrcf-r5-synthetic/1","spec":spec,"pin":pin,"holdpin":holdpin,"train":tr,"calibration":cal,"holdout":result,"gate":g,"counts":{"train":128,"calibration":256,"holdout":1000},"checkpoints":{"fresh":new,"reused":existing},"no_prior_reexecution":True,"new_train":newtr,"new_cal":newcal,"elapsed_seconds":time.monotonic()-start,"runtime_llm_calls":0,"limits":"single synthetic 1-channel law; not validated on real sensors, no general operational claim"}
    atomic(OUT/"summary.json",canon(summary));atomic(OUT/"experience.jsonl",b"".join(canon({"record":r,"digest":sha(canon(r))})+b"\n" for r in rows));atomic(OUT/"calibration.json",canon({"train":tr,"cal":cal,"pin":pin,"holdpin":holdpin}))
    print(json.dumps({"gate":g,"null":result["null"],"elapsed":summary["elapsed_seconds"]},indent=2),flush=True)
if __name__=="__main__":run()
