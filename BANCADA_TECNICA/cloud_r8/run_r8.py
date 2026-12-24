"""Fixed synthetic paired-contour advisory test, no arbitrary data."""
import os,sys,pathlib,math,time,json,hashlib,tempfile,importlib.util
os.environ["OPENBLAS_NUM_THREADS"]="1";os.environ["OMP_NUM_THREADS"]="1";os.environ["MKL_NUM_THREADS"]="1"
import numpy as np
P=pathlib.Path(__file__).resolve().parent;ROOT=P.parents[1]
MRC=ROOT.parent/"mrc-sensors-cloud-r2"/"programa"/"ferramentas"/"geometria_imagem.py"
CURV=P.parent/"cloud_r7"/"robust_curvature.py"
MRC_SHA="f90de76e2a4e88a4699ea3400324907b18a657bf8914149a644f7817db0e17fe"
CURV_SHA="2823d6f2d63f74743d7cfa9eaf3b2b9c7037501928e973ef698666450862a5cd"
SEEDS=range(210000,210120);REGIMES=("clean","noisy","defect","impulse_ambiguous","missing_ambiguous")
OUT=ROOT/".r8-checkpoint"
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
def module(name,p,expected):
    assert fh(p)==expected
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
def generate(seed):
    rng=np.random.default_rng(seed);t=np.cumsum(np.r_[0.,rng.uniform(.7,1.3,40)]);t=2*t/t[-1]-1
    a=rng.uniform(.28,.42);b=rng.uniform(.38,.52)
    if seed%2==0:
        w=a+b*(1-t*t);shape="parabolic"
    else:
        w=a+b*np.cos(math.pi*t/2);shape="cosine"
    clean=np.column_stack((-w,w));noisy=clean+rng.normal(0,rng.uniform(.001,.0025),(41,2))
    defect=noisy.copy();i=int(rng.integers(8,33));defect[:,1]+=rng.uniform(.025,.045)*np.exp(-.5*((t-t[i])/rng.uniform(.07,.12))**2)
    impulse=noisy.copy();i=int(rng.integers(5,36));impulse[i,1]+=rng.choice([-1.,1.])*rng.uniform(.12,.18)
    missing=noisy.tolist();missing[int(rng.integers(5,36))][1]=None
    return t.tolist(),shape,dict(clean=clean.tolist(),noisy=noisy.tolist(),defect=defect.tolist(),impulse_ambiguous=impulse.tolist(),missing_ambiguous=missing)
def measure(t,xy,mrc,curv):
    if any(a is None or b is None for a,b in xy):
        return {"A":False,"B":False,"C":False,"reason":"missing-pair","mrc_calls":0,"mrcf_calls":0}
    arr=np.asarray(xy); t=np.asarray(t)
    if not np.all(np.isfinite(arr)) or not np.all(np.isfinite(t)) or np.any(arr[:,0]>=arr[:,1]):
        return {"A":False,"B":False,"C":False,"reason":"invalid-pair","mrc_calls":0,"mrcf_calls":0}
    grid=(np.arange(96)+.5)/96*2.4-1.2
    yy,xx=np.meshgrid(grid,grid,indexing="ij")
    l=np.interp(grid,t,arr[:,0]);r=np.interp(grid,t,arr[:,1])
    mask=((xx>=l[:,None])&(xx<=r[:,None])&(abs(yy)<=1)).astype(np.float32)
    corr=float(mrc.simetrias_espectro(mask)["simetria.espelho_horizontal"])
    mirror=np.fliplr(mask).astype(bool);mask=mask.astype(bool)
    iou=float((mask&mirror).sum()/(mask|mirror).sum())
    d=abs(arr[:,0]+arr[:,1]);q90=float(np.quantile(d,.9));local=float(max(np.median(d[i:i+5]) for i in range(len(d)-4)));maximum=float(max(d))
    A=corr>=.8
    B=q90<=.018 and local<=.025 and maximum<=.065 and iou>=.90
    discrepancies=[]
    for i in (8,14,20,26,32):
        a=curv.estimate(t.tolist(),(-arr[:,0]).tolist(),t.tolist(),i,True)
        b=curv.estimate(t.tolist(),arr[:,1].tolist(),t.tolist(),i,True)
        discrepancies.append(None if a is None or b is None else abs(a-b))
    C=B and A and all(q is not None and q<=.25 for q in discrepancies)
    return {"A":bool(A),"B":bool(B),"C":bool(C),"reason":"joint-pass" if C else "insufficient-or-conflicting-evidence",
            "native_correlation":corr,"mirror_iou":iou,"q90":q90,"local_median_max":local,"max_residual":maximum,
            "curvature_discrepancies":discrepancies,"mrc_calls":1,"mrcf_calls":10}
def evaluate(seed,mrc,curv):
    t,shape,fixtures=generate(seed)
    return [{"id":f"micro-r8-{seed}-{reg}","seed":seed,"shape":shape,"regime":reg,
             "partition":"joint_geometry_holdout","truth_symmetric":reg in ("clean","noisy"),
             "input_sha256":sha(canon([t,fixtures[reg]])),**measure(t,fixtures[reg],mrc,curv)} for reg in REGIMES]
def metrics(rows):
    n=len(rows);sym=sum(z["truth_symmetric"] for z in rows);res={}
    for m in "ABC":
        accept=sum(z[m] for z in rows);correct=sum(z[m] and z["truth_symmetric"] for z in rows);false=accept-correct
        res[m]={"accepted":accept,"n":n,"true_symmetric":sym,"correct_certificates":correct,"false_certificates":false,
                "certificate_coverage":accept/n,"symmetric_coverage":correct/sym if sym else None,
                "conditional_precision":correct/accept if accept else None,"conditional_error":false/accept if accept else None}
    return res
def gate(groups):
    g={}
    for reg in ("clean","noisy"):
        for shape in ("all","parabolic","cosine"):
            z=groups[reg][shape];c=z["C"]["symmetric_coverage"];b=z["B"]["symmetric_coverage"]
            g[f"{reg}_{shape}_coverage"]=c>=.85;g[f"{reg}_{shape}_coverage_loss"]=b-c<=.10+1e-12
    a=groups["defect"]["all"];bc=a["B"]["false_certificates"];cc=a["C"]["false_certificates"]
    g["defect_gain"]=bc>0 and cc<=.75*bc
    g["defect_absolute"]=cc<=.10*a["C"]["n"]
    for sh in ("parabolic","cosine"):
        a=groups["defect"][sh];g[f"defect_{sh}_no_increase"]=a["C"]["false_certificates"]<=a["B"]["false_certificates"]
    for reg in ("impulse_ambiguous","missing_ambiguous"):g[reg+"_refusal"]=groups[reg]["all"]["C"]["accepted"]==0
    return {"passed":all(g.values()),"checks":g}
def run():
    assert len(sys.argv)==1
    start=time.monotonic();mrc=module("mrc_native_geometry",MRC,MRC_SHA);curv=module("mrcf_native_r7",CURV,CURV_SHA)
    OUT.mkdir(exist_ok=True)
    spec={"schema":"mrc-mrcf-r8-outline/v1","mrc_sha":MRC_SHA,"mrcf_sha":CURV_SHA,"runner_sha":fh(P/"run_r8.py"),"prereg_sha":fh(P/"PREREG.md"),"seeds":[SEEDS.start,SEEDS.stop-1]}
    pin=sha(canon(spec));rows=[];fresh=reused=0;native_calls=curv_calls=0
    for seed in SEEDS:
        p=OUT/f"seed-{seed}.json"
        if p.exists():
            q=json.loads(p.read_bytes());assert q["pin"]==pin and q["digest"]==sha(canon(q["rows"]));rec=q["rows"];reused+=1
        else:
            rec=evaluate(seed,mrc,curv);atomic(p,canon({"pin":pin,"rows":rec,"digest":sha(canon(rec))}));fresh+=1
            native_calls+=sum(r["mrc_calls"] for r in rec);curv_calls+=sum(r["mrcf_calls"] for r in rec)
        assert [r["id"] for r in rec]==[f"micro-r8-{seed}-{reg}" for reg in REGIMES];rows+=rec
    assert len(rows)==600 and len({r["id"] for r in rows})==600
    groups={reg:{shape:metrics([r for r in rows if r["regime"]==reg and (shape=="all" or r["shape"]==shape)]) for shape in ("all","parabolic","cosine")} for reg in REGIMES}
    result={"schema":spec["schema"],"spec":spec,"pin":pin,"case_count":len(rows),"native_mrc_calls_new":native_calls,"native_mrcf_calls_new":curv_calls,
            "checkpoint":{"fresh":fresh,"reused":reused},"gate":gate(groups),"groups":groups,"all":metrics(rows),"train":0,"calibration":0,"prior_replay":0,"runtime_llm_calls":0,"elapsed_seconds":time.monotonic()-start}
    atomic(OUT/"summary.json",canon(result));atomic(OUT/"experience.jsonl",b"".join(canon({"record":r,"digest":sha(canon(r))})+b"\n" for r in rows))
    print(json.dumps({"gate":result["gate"],"groups":{r:groups[r]["all"] for r in REGIMES},"all":result["all"],"native_mrc_calls":native_calls,"native_mrcf_calls":curv_calls,"elapsed":result["elapsed_seconds"]},indent=2))
if __name__=="__main__":run()
