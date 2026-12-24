"""One independent synthetic geometry experiment; no arbitrary real inputs."""
import os,sys,pathlib,math,time,json,hashlib,tempfile
os.environ["OPENBLAS_NUM_THREADS"]="1";os.environ["OMP_NUM_THREADS"]="1";os.environ["MKL_NUM_THREADS"]="1"
import numpy as np
P=pathlib.Path(__file__).resolve().parent;ROOT=P.parents[1]
sys.path.insert(0,str(P.parent))
from micro_series import parametric_curvature
from robust_curvature import estimate
SEEDS=range(110000,110080);REGIMES=("clean","noisy","impulse","missing","degenerate")
OUT=ROOT/".r7-checkpoint"
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def fh(p):return sha(p.read_bytes())
def atomic(p,b):
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".tmp-")
    try:
        with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def generate(seed):
    r=np.random.default_rng(seed); t=np.cumsum(np.r_[0.,r.uniform(.035,.075,40)]);t=t-t[20]+r.uniform(-.5,.5)
    if seed%2==0:
        a,b=r.uniform(.6,2.2,2);x=a*np.cos(t);y=b*np.sin(t)
        L=math.sqrt(a*b);k=a*b/(a*a*math.sin(t[20])**2+b*b*math.cos(t[20])**2)**1.5
        shape="ellipse"
    else:
        a=r.uniform(.6,2.2);b=r.uniform(.1,.45);rad=a*np.exp(b*t);x=rad*np.cos(t);y=rad*np.sin(t)
        L=float(rad[20]);k=1/(L*math.sqrt(1+b*b));shape="spiral"
    t=t.tolist();clean=np.column_stack((x,y));noisy=clean+r.normal(0,r.uniform(.002,.006)*L,(41,2))
    impulse=noisy.copy();i=20+int(r.integers(-3,4));phi=r.uniform(0,2*math.pi);amp=r.uniform(.08,.18)*L
    impulse[i]+=amp*np.array([math.cos(phi),math.sin(phi)])
    missing=noisy.tolist();missing[22]=[None,None]
    return t,shape,float(L),float(k),dict(clean=clean.tolist(),noisy=noisy.tolist(),impulse=impulse.tolist(),missing=missing,degenerate=[[2.,3.]]*41)
def evaluate(seed):
    t,shape,L,k,fixtures=generate(seed);rows=[]
    for regime in REGIMES:
        xy=fixtures[regime];x,y=map(list,zip(*xy))
        a=next((p["k"] for p in parametric_curvature(t,x,y) if p["i"]==20),None)
        b=estimate(t,x,y,20,False);c=estimate(t,x,y,20,True)
        results={}
        for name,v in zip("ABC",(a,b,c)):
            error=abs(v-k)*L if v is not None and regime!="degenerate" else None
            results[name]={"accepted":v is not None,"normalized_error":error,"useful":error is not None and error<=.1}
        invariant=None
        if regime=="clean" and c is not None:
            scale=1e-3 if seed%2==0 else 1e3
            z=estimate([3*q+2 for q in t],[q*scale for q in x],[q*scale for q in y],20,True)
            invariant=z is not None and abs(z*scale-c)<=1e-7*max(1,abs(c))
        rows.append({"id":f"micro-r7-{seed}-{regime}","seed":seed,"shape":shape,"regime":regime,
                     "partition":"geometry_holdout","input_sha256":sha(canon([t,xy])),"methods":results,"scale_invariance":invariant})
    return rows
def aggregate(rows):
    out={}
    for m in "ABC":
        acc=[r["methods"][m] for r in rows if r["methods"][m]["accepted"]]
        es=[a["normalized_error"] for a in acc if a["normalized_error"] is not None]
        out[m]={"accepted":len(acc),"n":len(rows),"coverage":len(acc)/len(rows),"mae":float(np.mean(es)) if es else None,
                "median":float(np.median(es)) if es else None,"p90":float(np.quantile(es,.9)) if es else None,
                "useful":sum(a["useful"] for a in acc)/len(rows)}
    common=[r for r in rows if all(r["methods"][m]["normalized_error"] is not None for m in "BC")]
    mb=float(np.mean([r["methods"]["B"]["normalized_error"] for r in common])) if common else None
    mc=float(np.mean([r["methods"]["C"]["normalized_error"] for r in common])) if common else None
    out.update(common_BC=len(common),common_B_mae=mb,common_C_mae=mc,common_gain=1-mc/mb if mb else None)
    return out
def gate(g,rows):
    checks={}
    for reg in ("clean","noisy","impulse"):
        for shape in ("all","ellipse","spiral"):
            z=g[reg][shape];checks[f"{reg}_{shape}_coverage"]=z["C"]["coverage"]>=.85
            mb,mc=z["common_B_mae"],z["common_C_mae"]
            ratio=(.85 if shape=="all" else 1.) if reg=="impulse" else (1.10 if shape=="all" else 1.25)
            checks[f"{reg}_{shape}_mae"]=mb is not None and mc is not None and mc<=ratio*mb
    checks["missing_abstention"]=g["missing"]["all"]["C"]["accepted"]==0
    checks["degenerate_abstention"]=g["degenerate"]["all"]["C"]["accepted"]==0
    clean=[r for r in rows if r["regime"]=="clean" and r["methods"]["C"]["accepted"]]
    checks["scale_invariance"]=bool(clean) and all(r["scale_invariance"] is True for r in clean)
    return {"passed":all(checks.values()),"checks":checks}
def run():
    assert len(sys.argv)==1
    now=time.monotonic();OUT.mkdir(exist_ok=True)
    native=fh(P.parent/"micro_series.py");assert native=="ea42c5fbef516f955d5e79f46d567c957d6ec8ac741083408d7810d08f1a175a"
    spec={"schema":"mrcf-r7-curvature/v1","native_sha":native,"estimator_sha":fh(P/"robust_curvature.py"),"runner_sha":fh(P/"run_r7.py"),"prereg_sha":fh(P/"PREREG.md"),"seed_min":SEEDS.start,"seed_max":SEEDS.stop-1}
    pin=sha(canon(spec));rows=[];fresh=0;reused=0
    for seed in SEEDS:
        p=OUT/f"seed-{seed}.json"
        if p.exists():
            q=json.loads(p.read_bytes());assert q["pin"]==pin and q["digest"]==sha(canon(q["rows"]));rec=q["rows"];reused+=1
        else:
            rec=evaluate(seed);atomic(p,canon({"pin":pin,"rows":rec,"digest":sha(canon(rec))}));fresh+=1
        assert [r["id"] for r in rec]==[f"micro-r7-{seed}-{reg}" for reg in REGIMES];rows+=rec
    assert len(rows)==400 and len({r["id"] for r in rows})==400
    groups={reg:{shape:aggregate([r for r in rows if r["regime"]==reg and (shape=="all" or r["shape"]==shape)]) for shape in ("all","ellipse","spiral")} for reg in REGIMES}
    result={"schema":spec["schema"],"spec":spec,"pin":pin,"cases":len(rows),"native_A_calls_new":fresh*len(REGIMES),"checkpoint":{"fresh":fresh,"reused":reused},"gate":gate(groups,rows),"results":groups,"train":0,"calibration":0,"prior_replay":0,"runtime_llm_calls":0,"elapsed_seconds":time.monotonic()-now}
    atomic(OUT/"summary.json",canon(result));atomic(OUT/"experience.jsonl",b"".join(canon({"record":r,"digest":sha(canon(r))})+b"\n" for r in rows))
    print(json.dumps({"gate":result["gate"],"groups":{r:groups[r]["all"] for r in REGIMES},"elapsed":result["elapsed_seconds"]},indent=2))
if __name__=="__main__":run()
