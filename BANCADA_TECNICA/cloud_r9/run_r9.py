"""MRCF scalar quadrature experiment; fixed authorial synthetic fixtures."""
import os,sys,pathlib,math,time,json,hashlib,tempfile
os.environ["OPENBLAS_NUM_THREADS"]="1";os.environ["OMP_NUM_THREADS"]="1";os.environ["MKL_NUM_THREADS"]="1"
import numpy as np
P=pathlib.Path(__file__).resolve().parent;ROOT=P.parents[1]
sys.path.insert(0,str(P.parent))
from micro_series import geometry
NATIVE_SHA="ea42c5fbef516f955d5e79f46d567c957d6ec8ac741083408d7810d08f1a175a"
CAL=range(300000,300120); HOLD=range(301000,301120)
REGS=("clean","noisy","irregular");ALL=REGS+("missing","time_gap","hidden_pulse")
OUT=ROOT/".r9-checkpoint"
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
def design(seed):
    rng=np.random.default_rng(seed)
    a,b,c,d=rng.uniform(-1.5,1.5,4);f=rng.uniform(2,8);k=rng.uniform(.4,2.2)
    kind=("cubic","sine","exponential")[seed%3]
    if kind=="cubic":
        fun=lambda t:a+b*t+c*t*t+d*t*t*t
        integral=a+b/2+c/3+d/4
    elif kind=="sine":
        fun=lambda t:a+b*t+c*np.sin(f*t+d)
        integral=a+b/2+c*(math.cos(d)-math.cos(f+d))/f
    else:
        fun=lambda t:a+b*t+c*np.exp(-k*t)
        integral=a+b/2+c*(-math.expm1(-k))/k
    xs=10**rng.uniform(-3,3);xo=rng.uniform(-2,2)*xs;ys=10**rng.uniform(-3,3);yo=rng.uniform(-5,5)*ys
    def ts(lo,hi):
        q=np.cumsum(np.r_[0.,rng.uniform(lo,hi,64)])
        return q/q[-1]
    t=ts(.8,1.2);u=ts(.25,1.75);sigma=rng.uniform(.001,.003)
    x=(xo+xs*t).tolist();xx=(xo+xs*u).tolist()
    y=(yo+ys*fun(t)).tolist();yn=(np.asarray(y)+ys*rng.normal(0,sigma,65)).tolist()
    yi=(yo+ys*(fun(u)+rng.normal(0,sigma,65))).tolist()
    # Truth is analytical integral in the transformed coordinates.
    truth=float(xs*(yo+ys*integral));missing=yn.copy();missing[31]=None
    gapx=x[:28]+x[36:];gapy=yn[:28]+yn[36:]
    # Eight deleted points preserve odd count; large-gap guard is the reason.
    pulse_area=.5*1.5*(max(y)-min(y))*(x[31]-x[30])
    return kind,dict(clean=(x,y,truth),noisy=(x,yn,truth),irregular=(xx,yi,truth),
                     missing=(x,missing,truth),time_gap=(gapx,gapy,truth),hidden_pulse=(x,y,truth+pulse_area))
def measure(x,y):
    absent={m:None for m in "ABC"}
    if len(x)!=len(y) or len(x)<9 or any(v is None for v in y):
        return absent,None,0,"missing-or-short"
    a=np.asarray(x,dtype=float);b=np.asarray(y,dtype=float)
    if not np.isfinite(a).all() or not np.isfinite(b).all():return absent,None,0,"nonfinite"
    h=np.diff(a)
    if np.min(h)<=0 or np.max(h)>4*np.median(h) or np.max(h)/np.min(h)>10 or len(a)%2!=1:
        return absent,None,0,"unsupported-spacing-or-even"
    sx=float(a[-1]-a[0]);sy=float(np.ptp(b))
    if not math.isfinite(sx*sy) or sx<=0 or sy<=1e-100:return absent,None,0,"scale"
    z=(b-b[0])/sy;t=(a-a[0])/sx;h=np.diff(t)
    trap=float(np.sum(h*(z[:-1]+z[1:])/2))
    H=t[2::2]-t[:-2:2];r=(t[1::2]-t[:-2:2])/H
    simp=float(np.sum(H*((3*r-1)/(6*r)*z[:-2:2]+1/(6*r*(1-r))*z[1::2]+(2-3*r)/(6*(1-r))*z[2::2])))
    native=geometry(t.tolist(),z.tolist());points=native["points"]
    c=None
    if [p["i"] for p in points]==list(range(1,len(x)-1)):
        d2=np.asarray([p["d2"] for p in points]);d2=np.r_[d2[0],d2,d2[-1]]
        c=trap-float(np.sum(h**3*(d2[:-1]+d2[1:])/24))
    return {"A":trap,"B":simp,"C":c},(sx,sy,float(b[0])),1,"measured"
def evaluate(seed,regimes,radii=None):
    kind,fixtures=design(seed);rows=[];cache={}
    for reg in regimes:
        x,y,truth=fixtures[reg]
        key=sha(canon([x,y]))
        if key in cache:
            pred,scale,_,reason=cache[key];calls=0
        else:
            pred,scale,calls,reason=measure(x,y);cache[key]=(pred,scale,calls,reason)
        results={}
        for m,v in pred.items():
            e=abs(v-(truth/scale[0]-scale[2])/scale[1]) if v is not None and scale else None
            rad=None if radii is None else radii[m];accept=e is not None and (rad is None or rad<=.02)
            results[m]={"accepted":accept,"normalized_error":e,"estimate_normalized":v,"radius":rad,
                        "covered":None if rad is None or not accept else e<=rad,
                        "useful":None if rad is None else bool(accept and e<=.005)}
        rows.append({"id":f"micro-r9-{seed}-{reg}","seed":seed,"family":kind,"regime":reg,
                     "partition":"calibration" if radii is None else "quadrature_holdout",
                     "input_sha256":key,"native_calls":calls,"reason":reason,"methods":results})
    return rows
def checkpoint(seed,regimes,radii,pin):
    p=OUT/f"seed-{seed}.json"
    if p.exists():
        q=json.loads(p.read_bytes());assert q["pin"]==pin and q["digest"]==sha(canon(q["rows"]));rows=q["rows"];fresh=False
    else:
        rows=evaluate(seed,regimes,radii);atomic(p,canon({"pin":pin,"rows":rows,"digest":sha(canon(rows))}));fresh=True
    assert [z["id"] for z in rows]==[f"micro-r9-{seed}-{r}" for r in regimes]
    return rows,fresh
def metrics(rows):
    out={}
    for m in "ABC":
        acc=[z["methods"][m] for z in rows if z["methods"][m]["accepted"]]
        es=[z["normalized_error"] for z in acc]
        out[m]={"accepted":len(acc),"n":len(rows),"decision_coverage":len(acc)/len(rows),
                "empirical_coverage":sum(z["covered"] for z in acc)/len(acc) if acc else None,
                "mae":float(np.mean(es)) if es else None,"median":float(np.median(es)) if es else None,
                "p90":float(np.quantile(es,.9)) if es else None,"radius":rows[0]["methods"][m]["radius"],
                "useful":sum(bool(z["useful"]) for z in acc)/len(rows)}
    common=[z for z in rows if z["methods"]["B"]["accepted"] and z["methods"]["C"]["accepted"]]
    mb=float(np.mean([z["methods"]["B"]["normalized_error"] for z in common])) if common else None
    mc=float(np.mean([z["methods"]["C"]["normalized_error"] for z in common])) if common else None
    out.update(common_BC=len(common),common_B_mae=mb,common_C_mae=mc,common_gain=1-mc/mb if mb else None)
    return out
def gate(g,rows):
    checks={}
    for reg in REGS:
        for shape in ("all","cubic","sine","exponential"):
            v=g[reg][shape];b=v["B"];c=v["C"];mb=v["common_B_mae"];mc=v["common_C_mae"]
            checks[f"{reg}_{shape}_decision"]=c["decision_coverage"]>=.9
            checks[f"{reg}_{shape}_coverage"]=c["empirical_coverage"] is not None and c["empirical_coverage"]>=.8
            checks[f"{reg}_{shape}_mae"]=mb is not None and mc is not None and mc<=1.1*mb
            checks[f"{reg}_{shape}_useful_loss"]=b["useful"]-c["useful"]<=.05+1e-12
    v=g["irregular"]["all"];checks["irregular_gain"]=v["common_gain"] is not None and v["common_gain"]>=.15
    for reg in ("missing","time_gap"):checks[reg+"_refusal"]=g[reg]["all"]["C"]["accepted"]==0
    return {"passed":all(checks.values()),"checks":checks}
def run():
    assert len(sys.argv)==1 and fh(P.parent/"micro_series.py")==NATIVE_SHA
    now=time.monotonic();OUT.mkdir(exist_ok=True)
    spec={"schema":"mrcf-r9-integral/v1","native_sha":NATIVE_SHA,"runner_sha":fh(P/"run_r9.py"),"prereg_sha":fh(P/"PREREG.md"),"cal_seeds":[CAL.start,CAL.stop-1],"hold_seeds":[HOLD.start,HOLD.stop-1]}
    pin=sha(canon(spec));cal=[];ncal=0;native=0;reused=0
    for s in CAL:
        r,f=checkpoint(s,REGS,None,pin);cal+=r;ncal+=f;reused+=not f
        if f:native+=sum(x["native_calls"] for x in r)
    assert len(cal)==360
    radii={}
    for m in "ABC":
        e=sorted(z["methods"][m]["normalized_error"] for z in cal if z["methods"][m]["normalized_error"] is not None)
        assert len(e)>=324
        radii[m]=e[min(len(e)-1,math.ceil(.9*(len(e)+1))-1)]
    freeze={"schema":"mrcf-r9-calibration/v1","pin":pin,"counts":len(cal),"radii":radii,"calibration_records_sha":sha(canon(cal))}
    p=OUT/"calibration.json"
    if p.exists():assert p.read_bytes()==canon(freeze)
    else:atomic(p,canon(freeze))
    hpin=sha(canon([pin,sha(canon(freeze))]));rows=[];nhold=0
    for s in HOLD:
        r,f=checkpoint(s,ALL,radii,hpin);rows+=r;nhold+=f;reused+=not f
        if f:native+=sum(x["native_calls"] for x in r)
        assert r[0]["input_sha256"]==r[-1]["input_sha256"]
        assert all(r[0]["methods"][m]["estimate_normalized"]==r[-1]["methods"][m]["estimate_normalized"] and r[0]["methods"][m]["accepted"]==r[-1]["methods"][m]["accepted"] for m in "ABC")
    assert len(rows)==720 and len({r["id"] for r in rows+cal})==1080
    groups={r:{sh:metrics([z for z in rows if z["regime"]==r and (sh=="all" or z["family"]==sh)]) for sh in ("all","cubic","sine","exponential")} for r in ALL}
    summary={"schema":spec["schema"],"spec":spec,"pin":pin,"holdout_pin":hpin,"calibration_sha":sha(canon(freeze)),"calibration_cases":360,"holdout_cases":720,
             "native_calls_new":native,"checkpoint":{"calibration_fresh":ncal,"holdout_fresh":nhold,"reused":reused},"gate":gate(groups,rows),"groups":groups,
             "prior_replay":0,"runtime_llm_calls":0,"elapsed_seconds":time.monotonic()-now}
    atomic(OUT/"summary.json",canon(summary));atomic(OUT/"experience.jsonl",b"".join(canon({"record":r,"digest":sha(canon(r))})+b"\n" for r in rows))
    print(json.dumps({"gate":summary["gate"],"radii":radii,"groups":{r:groups[r]["all"] for r in ALL},"native_calls":native,"elapsed":summary["elapsed_seconds"]},indent=2))
if __name__=="__main__":run()
