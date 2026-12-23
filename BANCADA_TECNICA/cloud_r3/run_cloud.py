"""Technical synthetic audit; no production changes or external data."""
import sys, pathlib, hashlib, json, math, importlib.util, time
import numpy as np
P=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(P.parent))
from micro_series import analisar_micro, geometry, PRECISION
from motor_tecnico import canonical
BASE="11a22e5546e295db703a8400938fd9ba28b00967"
MRC_PIN="c47f746faa2b6f5643a550bc9b3b10047ea29aed"
REG=("stable","level","slope","variance","gain","missing_tail","surprise")
PREC=("alta","baixa")
MREG=("null","planted","level","scale","trend","late","ood_rho")
def sha(o): return hashlib.sha256(canonical(o)).hexdigest()
def fh(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def quantile(scores, alpha=.10):
    k=min(len(scores)-1,math.ceil((len(scores)+1)*(1-alpha))-1)
    return float(sorted(scores)[k])
def make(seed, regime):
    rng=np.random.default_rng(seed);x=np.arange(65,dtype=float)/8; x+=rng.uniform(-.02,.02,len(x));t=x-x[0]
    kind=seed%5
    y=(.2*t if kind==0 else .03*t*t if kind==1 else np.sin(t*.25) if kind==2 else np.expm1(t*.10) if kind==3 else np.full(t.shape,.5))
    y=y+rng.normal(0,.007 if kind!=4 else .002,len(x))
    if seed%6==0:y=np.round(y,3)
    if regime=="level":y[-13:]+=1.4
    elif regime=="slope":y[-13:]+=np.linspace(0,1.7,13)
    elif regime=="variance":y[-13:]+=rng.normal(0,.36,13)
    elif regime=="gain":y[-13:]*=2.7
    elif regime=="surprise":y[-1]+=1.4
    a=float(y[-1]);amp=10**rng.uniform(-1.,2.);off=rng.uniform(-2,2)*amp
    y=(y*amp+off).tolist();a=a*amp+off
    if seed%7==0:y[17]=None
    if regime=="missing_tail":y[-2]=None;y[-4]=None;y[-8]=None
    y[-1]=None
    return x.tolist(),y,float(a)
def score(x,y):
    # no target; all values are observed prefix
    if len(y)<30 or y[-1] is None:return None
    points=geometry(x,y)["points"]
    old=[p for p in points if p["i"]<len(y)-13];new=[p for p in points if p["i"]>=len(y)-13]
    if len(old)<15 or len(new)<8:return None
    a=np.asarray([p["d1"] for p in old]); b=np.asarray([p["d1"] for p in new])
    c=np.abs([p["d2"] for p in old]); d=np.abs([p["d2"] for p in new])
    # robust dimensionless difference; machine epsilon scaled by measured values.
    s=max(float(np.quantile(np.abs(a-np.median(a)),.9)),float(np.max(np.abs(a)))*1e-8,1e-100)
    t=max(float(np.quantile(c,.95)),float(np.max(c))*1e-8,1e-100)
    return float(max(abs(float(np.median(b)-np.median(a)))/s,np.max(d)/t))
def microfit(seed,r,p,split):
    x,y,target=make(seed,r);cid=f"micro-r3-{seed}-{r}-{p}"
    row=dict(id=cid,group=f"micro-r3-{seed}",unit_x="s",unit_y="u",split=split,precision=p,samples=[dict(x=a,y=b) for a,b in zip(x,y)])
    d={"schema":"series-experience/v1","series":[row]}
    q=analisar_micro(d);f=q["series"][0]["forecast"]
    result=dict(id=cid,experiment="micro",seed=seed,regime=r,precision=p,split=split,input_sha256=q["event_id"],guard_score=score(x[:-1],y[:-1]),A_status=f["status"],A_reason=f.get("reason"),degree=f.get("degree"))
    if f["status"]=="previsto":
        err=abs(f["prediction"]-target);result.update(error=err/f["scale"],baseline_error=abs(f["baseline"]-target)/f["scale"],covered=f["lower"]<=target<=f["upper"],within=err<=f["tolerance"],normalized_radius=f["radius"]/f["scale"])
    # target invariance in actual API logic on selected unseen seed, no forecast difference.
    if seed==73000:
        row["samples"][-1]["y"]=target+9999
        assert analisar_micro(d)["series"][0]["forecast"]==f
    return result
def apply(record,threshold):
    t=record["guard_score"];return record["A_status"]=="previsto" and t is not None and t<=threshold
def metrics(rows,threshold):
    out={}
    for r in REG:
        for p in PREC:
            g=[a for a in rows if a["regime"]==r and a["precision"]==p]
            if not g:continue
            z={}
            for name in ("A","B"):
                accepted=[a for a in g if a["A_status"]=="previsto" and (name=="A" or apply(a,threshold))]
                n=len(accepted);z[name]=dict(total=len(g),accepted=n,abstention=1-n/len(g),coverage=sum(a["covered"] for a in accepted)/n if n else None,tolerance_accuracy=sum(a["within"] for a in accepted)/n if n else None,mae=float(np.mean([a["error"] for a in accepted])) if n else None,baseline_mae_same_subset=float(np.mean([a["baseline_error"] for a in accepted])) if n else None)
            out[r+"-"+p]=z
    return out
def micro_gate(m):
    checks=[]
    for p in PREC:
        s=m["stable-"+p];b=s["B"];a=s["A"]
        checks.extend([(p+" stable acceptance",1-b["abstention"]>=.50),(p+" stable coverage",b["coverage"] is not None and b["coverage"]>=.80),(p+" stable accuracy",b["tolerance_accuracy"] is not None and b["tolerance_accuracy"]>=.90),(p+" stable acceptance drop",b["abstention"]-a["abstention"]<=.10+1e-12)])
        for r in REG[1:-1]:
            a,b=m[r+"-"+p]["A"],m[r+"-"+p]["B"]
            checks.append((r+"-"+p+" abstention",b["abstention"]>=.70 or b["abstention"]-a["abstention"]>=.10-1e-12))
    return dict(checks=dict(checks),passed=all(x[1] for x in checks))
def mrc_load(path,receipt):
    spec=importlib.util.spec_from_file_location("mrc_r2_pinned",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    r=json.loads(receipt.read_text());assert fh(path)==r["source_sha256"]=="f264b53b0768482ab8f6cf1e463757f02006209591256e78115a34b2b9484d1d"
    return m,np.asarray(r["guard_thresholds_median_logscale_lag1"])
def macro_micro_score(a):
    scores=[score(list(range(65)),v[-65:].tolist()) for v in a]
    return None if any(v is None for v in scores) else max(scores)
def macro_eval(m,old,threshold):
    rows=[];results={}
    for r in MREG:
        g=[]
        for seed in range(76000,76080):
            a=m.generate(seed,r);macro=bool(np.any(m.drift_features(a)>old));s=macro_micro_score(a);micro=s is None or s>threshold
            z=dict(id=f"macro-r3-{seed}-{r}",experiment="macro-micro",seed=seed,regime=r,split="holdout",input_sha256=hashlib.sha256(a.tobytes()).hexdigest(),MRC_abstain=macro,MRCF_abstain=micro,hybrid_abstain=macro or micro,guard_score=s)
            g.append(z);rows.append(z)
        results[r]={key:sum(a[key] for a in g)/len(g) for key in ("MRC_abstain","MRCF_abstain","hybrid_abstain")}
    names=("level","scale","trend","late")
    worst={k:min(results[r][k] for r in names) for k in results["null"]}
    checks=dict(null=results["null"]["hybrid_abstain"]<=.15,each=all(results[r]["hybrid_abstain"]>=.70 for r in names),increment=worst["hybrid_abstain"]>=max(worst["MRC_abstain"],worst["MRCF_abstain"])+.05-1e-12)
    return rows,results,worst,dict(checks=checks,passed=all(checks.values()))
def run(out,mrc_path,receipt):
    start=time.monotonic();out.mkdir(exist_ok=False)
    cal=[score(*make(s,"stable")[:2]) for s in []] # calibration input explicitly prefix-only below
    cal=[]
    for seed in range(71000,71160):
        x,y,_=make(seed,"stable");v=score(x[:-1],y[:-1]);assert v is not None;cal.append(v)
    dev=[microfit(s,r,p,"train") for s in range(72000,72040) for r in REG for p in PREC]
    curve=[]
    for n in (20,40,80,160):
        th=quantile(cal[:n]);me=metrics(dev,th)
        curve.append(dict(calibration_n=n,threshold=th,stable={p:me["stable-"+p]["B"] for p in PREC},mean_observable_rupture_abstention=float(np.mean([me[r+"-"+p]["B"]["abstention"] for r in REG[1:-1] for p in PREC]))))
    threshold=quantile(cal)
    print("micro calibration/curve done",flush=True)
    held=[microfit(s,r,p,"holdout") for s in range(73000,73080) for r in REG for p in PREC]
    me=metrics(held,threshold);gate=micro_gate(me)
    for z in dev+held:z["B_accept"]=apply(z,threshold)
    print("micro heldout done",flush=True)
    m,old=mrc_load(mrc_path,receipt)
    mcal=[macro_micro_score(m.generate(s,"null")) for s in range(75000,75160)];assert all(x is not None for x in mcal)
    mt=quantile(mcal);mrows,mresults,mworst,mgate=macro_eval(m,old,mt)
    print("macro holdout done",flush=True)
    allrows=dev+held+mrows;assert len({x["id"] for x in allrows})==len(allrows)
    result=dict(schema="mrcf.synthetic.cloud-r3/v1",source_pin=BASE,mrc_pin=MRC_PIN,prereg_sha256=fh(P/"PREREG.md"),source_sha256=fh(__file__),engine_sha256=fh(P.parent/"micro_series.py"),mrc_ref_sha256=fh(receipt),mrc_source_sha256=fh(mrc_path),numpy=np.__version__,python=sys.version.split()[0],elapsed_seconds=time.monotonic()-start,case_counts=dict(dev=len(dev),holdout=len(held),macro_holdout=len(mrows)),thresholds=dict(micro=threshold,macro_micro=mt,mrc=old.tolist()),learning_curve=curve,micro_holdout=me,micro_gate=gate,macro_holdout=mresults,macro_worst=mworst,hybrid_gate=mgate,limitations=["synthetic only; no guarantees on real sensors or unseen surprise","micro guard uses empirical calibration, finite and distribution dependent","macro guard assesses marginal shifts, not causation/association/forecast","learning is a calibrated threshold with measured development curve, not neural weights"])
    (out/"summary.json").write_bytes(canonical(result))
    # No raw samples, no predicted or observed values; normalized error and digests only.
    with (out/"experience.jsonl").open("wb") as f:
        for z in allrows:
            f.write(canonical(dict(record=z,digest=sha(z)))+b"\n")
    (out/"calibration.json").write_bytes(canonical(dict(schema="mrcf-calibration/v1",method="empirical-prefix-guard",micro_scores=cal,macro_micro_scores=mcal,thresholds=result["thresholds"],seed_ranges={"micro":[71000,71159],"macro_micro":[75000,75159]},source_pin=BASE)))
    print(json.dumps({"micro_gate":gate,"hybrid_gate":mgate,"counts":result["case_counts"],"macro":mresults,"seconds":result["elapsed_seconds"]},indent=2),flush=True)
if __name__=="__main__":
    run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]))
