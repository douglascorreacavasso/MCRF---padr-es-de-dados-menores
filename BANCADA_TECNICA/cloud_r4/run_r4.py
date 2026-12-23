"""MRC macro eligibility and MRCF short forecast: synthetic technical AR audit."""
import sys,pathlib,hashlib,json,math,time,importlib.util
import numpy as np
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
from micro_series import analisar_micro,PRECISION
from motor_tecnico import canonical
MRC_PIN="c47f746faa2b6f5643a550bc9b3b10047ea29aed";MRCF_PIN="b459e706935f76d885825d3289b516f2d2cd863c"
REG=("null","level","scale","trend","late","ood_rho","missing","surprise")
PREC=("alta","baixa")
def sha(b):return hashlib.sha256(b).hexdigest()
def fh(p):return sha(pathlib.Path(p).read_bytes())
def load(mrc_source,mrc_receipt,r3_summary):
    spec=importlib.util.spec_from_file_location("pinned_mrc_r2",mrc_source);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    r=json.loads(mrc_receipt.read_text());r3=json.loads(r3_summary.read_text())
    assert fh(mrc_source)==r["source_sha256"]==r3["mrc_source_sha256"]=="f264b53b0768482ab8f6cf1e463757f02006209591256e78115a34b2b9484d1d"
    assert fh(mrc_receipt)==r3["mrc_ref_sha256"]
    assert r3["hybrid_gate"]["passed"] is False
    t=np.array(r["guard_thresholds_median_logscale_lag1"])
    assert t.tolist()==r3["thresholds"]["mrc"]
    return m,t,r3
def generate(m,seed,regime):
    alias="null" if regime in ("missing","surprise") else regime
    a=m.generate(seed,alias);rho=.92 if alias=="ood_rho" else m.RHO
    # y AR(t6) transition with known synthetic marginal offset. No latent target leakage into prefix.
    off=3.5 if alias=="level" else 6.0 if alias=="trend" else 4.5 if alias=="late" else 0.0
    nextoff=off+(6.0/(m.T-m.REFERENCE-1) if alias=="trend" else 0.0)
    rng=np.random.default_rng(np.random.SeedSequence([seed,991874]))
    target=float(rho*(a[-1,-1]-off)+math.sqrt(1-rho*rho)*rng.standard_t(6)*math.sqrt(4/6)+nextoff)
    if regime=="surprise":target+=4.5
    if regime=="missing":a[2,180]=np.nan;a[-1,-18]=np.nan
    return a,target
def macro(m,threshold,a):
    try:
        f=m.drift_features(a)
        return bool(np.all(f<=threshold)), "stable" if np.all(f<=threshold) else "macro-rupture-or-domain", f.tolist()
    except ValueError:
        return False,"invalid-missing-prefix",None
def mask_input(a):
    vals=[float(v) if np.isfinite(v) else None for v in a[-1,-64:]]
    return vals+[None]
def call_micro(seed,reg,p,split,ys):
    row={"id":f"micro-r4-{seed}-{reg}-{p}","group":f"macro-r4-{seed}","unit_x":"s","unit_y":"u","split":split,"precision":p,"samples":[{"x":i,"y":v} for i,v in enumerate(ys)]}
    return analisar_micro({"schema":"series-experience/v1","series":[row]})["series"][0]["forecast"]
def pack_forecast(f,target,scale,tol):
    if f["status"]!="previsto":return dict(accept=False,reason=f.get("reason"))
    err=abs(f["prediction"]-target);return dict(accept=True,error=err/scale,within=err<=tol,covered=f["lower"]<=target<=f["upper"],radius=f["radius"]/scale,degree=f["degree"])
def eval_rows(m,threshold,seeds,split):
    rows=[]
    for r in REG:
        for s in seeds:
            a,target=generate(m,s,r);allowed,reason,features=macro(m,threshold,a);ys=mask_input(a)
            prefix=[[float(v) if np.isfinite(v) else None for v in channel] for channel in a]
            inp=sha(canonical({"prefix":prefix,"target_timestamp":len(prefix[0]),"target_value":None}))
            hist=[x for x in ys[:-1] if x is not None];scale=max(float(np.quantile(hist,.95)-np.quantile(hist,.05)),max(abs(v) for v in hist)*1e-12,1e-100)
            for p in PREC:
                tol=PRECISION[p]*scale
                f=call_micro(s,r,p,split,ys);A=pack_forecast(f,target,scale,tol)
                if allowed:
                    f2=call_micro(s,r,p,split,ys);assert f==f2
                    C=pack_forecast(f2,target,scale,tol)
                    b_err=abs(hist[-1]-target)/scale;B=dict(accept=True,error=b_err,within=b_err<=PRECISION[p],covered=None)
                else:
                    C=dict(accept=False,reason=reason);B=dict(accept=False,reason=reason)
                # Invariance of forecast to future target value, including unseen surprise; prefix-only macro.
                if s==next(iter(seeds)):
                    changed=ys[:-1]+[target+1234.]
                    assert call_micro(s,r,p,split,changed)==f
                assert not C["accept"] or allowed and A["accept"]
                rows.append(dict(id=f"macro-r4-{s}-{r}-{p}",experiment="macro-eligibility-micro-forecast",split=split,seed=s,regime=r,precision=p,input_sha256=inp,macro_allowed=allowed,macro_reason=reason,macro_features=features,mrcf_invoked_in_cascade=allowed,A=A,B=B,C=C,baseline_error_if_C=abs(hist[-1]-target)/scale if C["accept"] else None))
    return rows
def metric(g,key):
    acc=[z[key] for z in g if z[key]["accept"]];n=len(acc);tot=len(g)
    c=[x["covered"] for x in acc if x.get("covered") is not None]
    return dict(total=tot,accepted=n,acceptance=n/tot,abstention=1-n/tot,coverage=sum(c)/len(c) if c else None,within_tolerance=sum(x["within"] for x in acc)/n if n else None,useful=sum(x["within"] for x in acc)/tot,mae_norm=float(np.mean([x["error"] for x in acc])) if n else None)
def aggregate(rows):
    out={}
    for r in REG:
        for p in PREC:
            g=[z for z in rows if z["regime"]==r and z["precision"]==p]
            c=[z for z in g if z["C"]["accept"]]
            out[r+"-"+p]=dict(A=metric(g,"A"),B=metric(g,"B"),C=metric(g,"C"),same_C_persistence_mae=float(np.mean([z["baseline_error_if_C"] for z in c])) if c else None,macro_allowed=sum(z["macro_allowed"] for z in g))
    return out
def gate(m):
    g=m["null-baixa"];a,b,c=(g[k] for k in "ABC")
    stablebase=g["same_C_persistence_mae"];maegain=1-c["mae_norm"]/stablebase if stablebase and c["mae_norm"] is not None else None
    rupt=("level","scale","trend","late","missing")
    checks={"stable_acceptance>=.30":c["acceptance"]>=.30,"stable_coverage>=.80":c["coverage"] is not None and c["coverage"]>=.80,"stable_accuracy>=.70":c["within_tolerance"] is not None and c["within_tolerance"]>=.70,"stable_useful_loss<=.10":a["useful"]-c["useful"]<=.10+1e-12,"stable_same_subset_mae_gain>=.05":maegain is not None and maegain>=.05}
    for r in rupt:checks[r+"_false_accept<=.10"]=m[r+"-baixa"]["C"]["acceptance"]<=.10
    improve=float(np.mean([m[r+"-baixa"]["A"]["acceptance"]-m[r+"-baixa"]["C"]["acceptance"] for r in rupt]));checks["mean_false_accept_improve>=.10"]=improve>=.10-1e-12
    return dict(checks=checks,passed=all(checks.values()),stable_same_subset_mae_gain=maegain,mean_false_accept_improvement=improve)
def output(out,mrc_source,mrc_receipt,r3_summary):
    start=time.monotonic();out.mkdir(exist_ok=False)
    m,t,r3=load(mrc_source,mrc_receipt,r3_summary)
    dev=eval_rows(m,t,range(81000,81020),"train");d=aggregate(dev)
    print("development complete; unchanged prereg and thresholds",flush=True)
    rows=eval_rows(m,t,range(82000,82080),"holdout");h=aggregate(rows);g=gate(h)
    allrows=dev+rows;assert len({x["id"] for x in allrows})==len(allrows)
    summary=dict(schema="mrcf.synthetic.cloud-r4/v1",mrc_pin=MRC_PIN,mrcf_pin=MRCF_PIN,r3_summary_sha256=fh(r3_summary),r3_previous_hybrid_gate=False,mrc_source_sha256=fh(mrc_source),mrc_receipt_sha256=fh(mrc_receipt),mrcf_engine_sha256=fh(P.parent/"micro_series.py"),prereg_sha256=fh(P/"PREREG.md"),source_sha256=fh(__file__),thresholds_mrc=t.tolist(),r3_micro_guard_applied=False,development=d,holdout=h,gate=g,case_counts={"dev":len(dev),"holdout":len(rows)},elapsed_seconds=time.monotonic()-start,limitations=["synthetic AR(t6) domain","MRC macro-only baseline is explicit persistence, not a MRC forecast","MRCF may fail empirical-band precision on AR noise; no cross-domain promotion","unseen surprise not detectable; missing macro prefix blocked without imputation","no neural weights or new cohort fitting"])
    (out/"summary.json").write_bytes(canonical(summary));(out/"calibration.json").write_bytes(canonical(dict(schema="mrcf-r4-pinned-calibration/v1",mrc_thresholds=t.tolist(),mrc_pin=MRC_PIN,r3_summary_sha256=fh(r3_summary),new_cohort_fit=False,r3_smooth_guard_reused=False)))
    with (out/"experience.jsonl").open("wb") as f:
        for z in allrows:f.write(canonical(dict(record=z,digest=sha(canonical(z))))+b"\n")
    print(json.dumps({"gate":g,"counts":summary["case_counts"],"stable":{p:h["null-"+p] for p in PREC},"elapsed":summary["elapsed_seconds"]},indent=2),flush=True)
if __name__=="__main__":output(*(pathlib.Path(x) for x in sys.argv[1:5]))
