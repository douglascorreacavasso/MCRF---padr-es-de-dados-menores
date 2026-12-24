"""Fresh bounded MRCF synthetic R4b continuation. No external datasets."""
import hashlib,json,math,os,pathlib,sys,time,tempfile
import numpy as np
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/"cloud_r4"))
import run_r4 as old
from run_r4 import canonical
ROOT=P.parents[1]
SOURCE=ROOT.parent/"mrcf-cloud-r3"/"mrc_r2_pinned.py"
RECEIPT=ROOT.parent/"mrcf-cloud-r3"/"mrc_r2_receipt.json"
R3=P.parent/"cloud_r3"/"summary.json"
OUT=ROOT/".r4b-checkpoint"
PARTS={"train":range(91000,91006),"holdout":range(92000,92016)}
def sha(b):return hashlib.sha256(b).hexdigest()
def fh(p):return sha(p.read_bytes())
def atomic(p,b):
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".pair-")
    try:
        with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
        fd=os.open(p.parent,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:
        if os.path.exists(tmp):os.remove(tmp)
def pair(m,t,s,r,split):
    a,target=old.generate(m,s,r);allowed,reason,features=old.macro(m,t,a);ys=old.mask_input(a)
    assert ys[-1] is None
    prefix=[[float(v) if np.isfinite(v) else None for v in ch] for ch in a]
    inp=sha(canonical({"prefix":prefix,"target_timestamp":len(prefix[0]),"target_value":None}))
    hist=[x for x in ys[:-1] if x is not None];scale=max(float(np.quantile(hist,.95)-np.quantile(hist,.05)),max(abs(v) for v in hist)*1e-12,1e-100)
    rows=[]
    for p in old.PREC:
        tol=old.PRECISION[p]*scale
        f=old.call_micro(s,r,p,split,ys);A=old.pack_forecast(f,target,scale,tol)
        if allowed:
            C=dict(A);err=abs(hist[-1]-target)/scale
            B=dict(accept=True,error=err,within=err<=old.PRECISION[p],covered=None)
        else:
            B=dict(accept=False,reason=reason);C=dict(B)
        assert not C["accept"] or allowed and A["accept"] and A==C
        rows.append(dict(id=f"macro-r4b-{s}-{r}-{p}",experiment="macro-eligibility-micro-forecast-r4b",split=split,seed=s,regime=r,precision=p,input_sha256=inp,macro_allowed=allowed,macro_reason=reason,macro_features=features,mrcf_invoked_in_cascade=allowed,A=A,B=B,C=C,baseline_error_if_C=abs(hist[-1]-target)/scale if C["accept"] else None))
    return rows
def validate_blob(blob,expected,run_hash):
    x=json.loads(blob)
    assert x["run_sha256"]==run_hash and x["sha256"]==sha(canonical(x["rows"]))
    assert [r["id"] for r in x["rows"]]==expected
    return x["rows"]
def main():
    if len(sys.argv)!=1:raise SystemExit("fixed input only")
    start=time.monotonic();OUT.mkdir(exist_ok=True)
    m,t,r3=old.load(SOURCE,RECEIPT,R3)
    pin={"schema":"mrcf-r4b-checkpoint/1","source_sha256":fh(pathlib.Path(__file__)),"prereg_sha256":fh(P/"PREREG.md"),"prior_source_sha256":fh(P.parent/"cloud_r4"/"run_r4.py"),"mrc_source_sha256":fh(SOURCE),"mrc_receipt_sha256":fh(RECEIPT),"r3_summary_sha256":fh(R3),"micro_sha256":fh(P.parent/"micro_series.py"),"parts":{k:[v.start,v.stop-1] for k,v in PARTS.items()},"regimes":list(old.REG),"precision":list(old.PREC)}
    run_hash=sha(canonical(pin))
    index=OUT/"run-spec.json"
    if index.exists():assert json.loads(index.read_bytes())==pin
    else:atomic(index,canonical(pin))
    rows=[];done=0;new=0
    for split,seeds in PARTS.items():
      for s in seeds:
       for r in old.REG:
        filename=OUT/f"pair-{s}-{r}.json"
        expected=[f"macro-r4b-{s}-{r}-{p}" for p in old.PREC]
        if filename.exists():
            xs=validate_blob(filename.read_bytes(),expected,run_hash);done+=1
        else:
            xs=pair(m,t,s,r,split)
            atomic(filename,canonical({"run_sha256":run_hash,"rows":xs,"sha256":sha(canonical(xs))}))
            xs=validate_blob(filename.read_bytes(),expected,run_hash);new+=1
        rows.extend(xs)
       print(f"{split} seed {s}: durable {len(rows)} records; reused_pairs={done}, new_pairs={new}",flush=True)
    assert len(rows)==352 and len({r["id"] for r in rows})==352
    dev=[r for r in rows if r["split"]=="train"];hold=[r for r in rows if r["split"]=="holdout"]
    h=old.aggregate(hold);g=old.gate(h)
    summary={"schema":"mrcf.synthetic.cloud-r4b/v1","pins":pin,"checkpoint_spec_sha256":run_hash,"prior_r4_durable_cases":0,"old_reexecution_count":0,"development":old.aggregate(dev),"holdout":h,"gate":g,"case_counts":{"dev":len(dev),"holdout":len(hold)},"pair_counts":{"reused_at_start":done,"new_this_run":new},"elapsed_seconds_this_run":time.monotonic()-start,"limitations":["tiny synthetic holdout not external scientific validation","fixed R2 guard thresholds","no fitted cohort weights","macro baseline is persistence only","cascade identical micro forecast behind guard","no unseen surprise prediction claim"]}
    atomic(OUT/"summary.json",canonical(summary))
    atomic(OUT/"calibration.json",canonical({"schema":"mrcf-r4b-pinned-calibration/v1","mrc_thresholds":t.tolist(),"mrc_pin":old.MRC_PIN,"new_fit":False}))
    atomic(OUT/"experience.jsonl",b"".join(canonical({"record":r,"digest":sha(canonical(r))})+b"\n" for r in rows))
    print(json.dumps({"gate":g,"counts":summary["case_counts"],"generation_pairs":new,"reused_pairs":done,"elapsed":summary["elapsed_seconds_this_run"]},indent=2),flush=True)
if __name__=="__main__":main()
