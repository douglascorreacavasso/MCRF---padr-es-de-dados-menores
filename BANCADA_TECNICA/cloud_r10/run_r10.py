"""Prospective synthetic slope recipe selection through the existing MRCF graph."""
import os,sys,pathlib,math,time,json,hashlib,tempfile
os.environ["OPENBLAS_NUM_THREADS"]="1";os.environ["OMP_NUM_THREADS"]="1";os.environ["MKL_NUM_THREADS"]="1"
import numpy as np
P=pathlib.Path(__file__).resolve().parent;ROOT=P.parents[1]
sys.path.insert(0,str(P.parent))
from micro_series import geometry
from grafo_aprendizado import GrafoAprendizado
NATIVE_SHA="ea42c5fbef516f955d5e79f46d567c957d6ec8ac741083408d7810d08f1a175a"
GRAPH_SHA="63361289273b30c3406e4597f67346cc9d343e4a0ab4adc5f94e5bb7a46ca34e"
TRAIN=range(310000,310240);HOLD=range(311000,311240);GAP=range(312000,312040)
TR_FAM=("cubic","sine","exponential","rational")
HO_FAM=("damped_sine","logistic","softplus","tanh_composite")
REG=("clean","noise","impulse");ACTIONS=("native","cubic_ls","theil_sen")
OUT=ROOT/".r10-checkpoint"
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
def generate(seed,part):
    rng=np.random.default_rng(seed);idx=seed-(TRAIN.start if part=="train" else HOLD.start if part=="holdout" else GAP.start)
    family=(TR_FAM if part=="train" else HO_FAM)[idx//60] if part!="gap" else HO_FAM[idx%4]
    regime=REG[(idx//20)%3] if part!="gap" else "gap"
    t=np.cumsum(np.r_[0.,rng.uniform(.6 if seed%2==0 else .4,1.4 if seed%2==0 else 1.6,40)]);t=t/t[-1]
    a,b,c=rng.uniform(.4,1.5,3);sign=-1 if seed%3==0 else 1;f=rng.uniform(2,7);k=rng.uniform(.5,3);m=float(t[20]);phase=rng.uniform(-1,1)
    if family=="cubic":
        y=a*t+sign*b*t*t+c*t**3;der=a+2*sign*b*m+3*c*m*m
    elif family=="sine":
        y=a*np.sin(f*t+phase)+sign*b*t;der=a*f*math.cos(f*m+phase)+sign*b
    elif family=="exponential":
        y=a*np.exp(-k*t)+sign*b*t;der=-a*k*math.exp(-k*m)+sign*b
    elif family=="rational":
        y=a*t/(1+b*t)+sign*c*t;der=a/(1+b*m)**2+sign*c
    elif family=="damped_sine":
        y=a*np.exp(-k*t)*np.sin(f*t+phase)+sign*b*t
        der=a*math.exp(-k*m)*(f*math.cos(f*m+phase)-k*math.sin(f*m+phase))+sign*b
    elif family=="logistic":
        w=1/(1+np.exp(-f*(t-.45)));q=1/(1+math.exp(-f*(m-.45)))
        y=a*w+sign*b*t;der=a*f*q*(1-q)+sign*b
    elif family=="softplus":
        y=a*np.logaddexp(0,f*(t-.42))/f+sign*b*t*t
        q=1/(1+math.exp(-f*(m-.42)));der=a*q+2*sign*b*m
    else:
        y=a*np.tanh(f*(t-.55))+sign*b*np.sin(k*t)
        der=a*f*(1-math.tanh(f*(m-.55))**2)+sign*b*k*math.cos(k*m)
    amplitude=max(float(np.ptp(y)),1e-9)
    if regime in ("noise","impulse","gap"):
        y=y+rng.normal(0,rng.uniform(.001,.006)*amplitude,41)
    if regime=="impulse":
        i=20+int(rng.integers(-4,5));y[i]+=rng.choice([-1.,1.])*rng.uniform(.04,.16)*amplitude
    y=y.tolist()
    if regime=="gap":y[20+int(rng.integers(-3,4))]=None
    return t.tolist(),y,float(der),family,regime
def features_and_estimates(t,y):
    blank={a:None for a in ACTIONS}
    if any(v is None for v in y[16:25]):return None,blank,None,0
    a=np.asarray(t);z=np.asarray(y,dtype=float)
    if not np.isfinite(a).all() or not np.isfinite(z).all():return None,blank,None,0
    h=np.diff(a[16:25]);span=float(a[-1]-a[0]);scale=float(np.ptp(z))
    if np.min(h)<=0 or np.max(h)/np.min(h)>8 or span<=0 or scale<=1e-100:return None,blank,None,0
    a=(a-a[0])/span;z=(z-z[20])/scale
    q=a[16:25];w=z[16:25]
    ds=np.diff(w)/np.diff(q);d=np.abs(np.diff(ds));rough=float(np.median(d));imp=float(np.max(d)/max(.05,rough));irr=float(np.max(h)/np.min(h))
    feat={"spacing_ratio":irr,"roughness":rough,"impulse_ratio":imp,"rough":rough>.2,"impulse":imp>5,"irregular":irr>2}
    v=next((r["d1"] for r in geometry(a.tolist(),z.tolist())["points"] if r["i"]==20),None)
    u=q-q[4];ss=float(np.max(abs(u)));X=np.vander(u/ss,4,increasing=True)
    L=None
    if np.linalg.cond(X)<1e7:
        co=np.linalg.lstsq(X,w,rcond=None)[0];L=float(co[1]/ss)
    T=float(np.median([(w[j]-w[i])/(q[j]-q[i]) for i in range(9) for j in range(i+1,9)]))
    return feat,{"native":v,"cubic_ls":L,"theil_sen":T},span/scale,1
def outcomes(est,truth):
    return {a:{"accepted":v is not None,"estimate":v,
               "error":abs(v-truth) if v is not None and truth is not None else None,
               "useful":v is not None and truth is not None and abs(v-truth)<=.08}
            for a,v in est.items()}
def make(seed,part):
    t,y,der,family,regime=generate(seed,part)
    feat,est,normal,calls=features_and_estimates(t,y)
    truth=der*normal if normal is not None else None
    return {"id":f"micro-r10-{seed}-{part}","group":f"slope-{seed}","seed":seed,"partition":"train" if part=="train" else "holdout",
            "family":family,"regime":regime,"input_sha256":sha(canon([t,y])),"predecision_features":feat,
            "oracle_normalized_derivative":truth,"actions":outcomes(est,truth),"native_calls":calls}
def context(f):return "slope-v1:"+''.join('1' if f[k] else '0' for k in ("rough","impulse","irregular"))
def rule(f):return "theil_sen" if f and f["impulse"] else "cubic_ls"
def fixed_best(rows):return min(ACTIONS,key=lambda a:(-sum(r["actions"][a]["useful"] for r in rows),
    np.mean([r["actions"][a]["error"] for r in rows if r["actions"][a]["accepted"]]),a))
def train_graph(rows,path):
    assert len(rows)==240 and all(r["partition"]=="train" and r["predecision_features"] is not None for r in rows)
    assert not path.exists();ids=set();g=GrafoAprendizado(path,"MRCF-R10-slope-synthetic","recipe-selection")
    try:
        for r in rows:
            for a in ACTIONS:
                v=r["actions"][a];assert v["accepted"]
                eid=sha(canon([r["id"],r["input_sha256"],a]));assert eid not in ids;ids.add(eid)
                g.registrar(context(r["predecision_features"]),a,"within" if v["useful"] else "outside",v["useful"],peso=1,
                           contexto={"case_id":r["id"],"partition":"train","feature_schema":"slope-v1","source_sha256":r["input_sha256"]},evento_id=eid)
        snapshot=g.exportar_json();stats=g.estatisticas()
        assert stats["eventos"]==720
    finally:g.fechar()
    return snapshot,stats
def choose(g,r):
    f=r["predecision_features"];b=rule(f)
    if f is None:return b,"unsupported"
    qs=g.sugerir(context(f),limite=3)
    if len(qs)!=3 or min(q["acertos"]+q["erros"] for q in qs)<8 or qs[0]["nota"]-qs[1]["nota"]<.03:
        return b,"fallback"
    return qs[0]["acao"],"learned"
def decisions(g,r,globalbest):
    b=rule(r["predecision_features"]);c,why=choose(g,r)
    r=dict(r);r["selection"]={"B":b,"C":c,"E":globalbest,"A":"native","L":"cubic_ls","T":"theil_sen"}
    r["graph_reason"]=why;return r
def checkpoint(seed,part,pin,builder):
    p=OUT/f"{part}-{seed}.json"
    if p.exists():
        z=json.loads(p.read_bytes());assert z["pin"]==pin and z["digest"]==sha(canon(z["row"]));return z["row"],False
    r=builder();atomic(p,canon({"pin":pin,"row":r,"digest":sha(canon(r))}));return r,True
def metric(rows):
    out={}
    for m in ("A","L","T","B","C","E"):
        v=[r["actions"][r["selection"][m]] for r in rows];acc=[x for x in v if x["accepted"]]
        errs=[x["error"] for x in acc if x["error"] is not None]
        out[m]={"n":len(rows),"accepted":len(acc),"coverage":len(acc)/len(rows),"useful":sum(x["useful"] for x in acc)/len(rows),
                "conditional_useful":sum(x["useful"] for x in acc)/len(acc) if acc else None,
                "mae":float(np.mean(errs)) if errs else None}
    common=[r for r in rows if all(r["actions"][r["selection"][m]]["accepted"] and r["actions"][r["selection"][m]]["error"] is not None for m in ("A","L","T","B","C","E"))]
    cm={m:float(np.mean([r["actions"][r["selection"][m]]["error"] for r in common])) if common else None for m in ("A","L","T","B","C","E")}
    return {"methods":out,"common_n":len(common),"common_mae":cm,"learned_queries":sum(r["graph_reason"]=="learned" for r in rows),
            "different_B":sum(r["selection"]["B"]!=r["selection"]["C"] for r in rows)}
def gate(groups,gap):
    overall=groups["all"];controls=("A","L","T","B","E");methods=overall["methods"]
    checks={"useful_gain":methods["C"]["useful"]-max(methods[m]["useful"] for m in controls)>=.05-1e-12,
            "coverage":methods["C"]["coverage"]>=.9,
            "common_mae":overall["common_mae"]["C"] is not None and overall["common_mae"]["C"]<=1.05*min(overall["common_mae"][m] for m in controls),
            "different_B":overall["different_B"]>=10,"gap_all_abstain":gap["methods"]["C"]["accepted"]==0}
    for key,v in groups.items():
        if key=="all":continue
        q=v["methods"];checks[key+"_loss"]=max(q[m]["useful"] for m in controls)-q["C"]["useful"]<=.10+1e-12
    return {"passed":all(checks.values()),"checks":checks}
def run():
    assert len(sys.argv)==1 and fh(P.parent/"micro_series.py")==NATIVE_SHA and fh(P.parent/"grafo_aprendizado.py")==GRAPH_SHA
    now=time.monotonic();OUT.mkdir(exist_ok=True)
    spec={"schema":"mrcf-r10-slope-recipe/v1","native_sha":NATIVE_SHA,"graph_sha":GRAPH_SHA,"runner_sha":fh(P/"run_r10.py"),"prereg_sha":fh(P/"PREREG.md"),"train":[TRAIN.start,TRAIN.stop-1],"holdout":[HOLD.start,HOLD.stop-1],"gap":[GAP.start,GAP.stop-1]}
    pin=sha(canon(spec));tr=[];fresh_train=0;fresh_hold=0;fresh_gap=0;calls=0
    for seed in TRAIN:
        r,f=checkpoint(seed,"train",pin,lambda:make(seed,"train"));tr.append(r);fresh_train+=f
        if f:calls+=r["native_calls"]
    assert len({r["group"] for r in tr})==240
    db=OUT/"learned-graph.sqlite";snap=OUT/"learned-graph.json";freeze_path=OUT/"frozen.json"
    if freeze_path.exists():
        freeze=json.loads(freeze_path.read_bytes());assert freeze["pin"]==pin and freeze["train_sha"]==sha(canon(tr)) and freeze["snapshot_sha"]==fh(snap)
        train_new=False
    else:
        snapshot,stats=train_graph(tr,db);atomic(snap,canon(snapshot))
        freeze={"pin":pin,"train_sha":sha(canon(tr)),"snapshot_sha":fh(snap),"graph_stats":stats,"global_train_best":fixed_best(tr)}
        atomic(freeze_path,canon(freeze));train_new=True
    hpin=sha(canon([pin,fh(freeze_path)]));globalbest=freeze["global_train_best"];rows=[];gap=[]
    g=GrafoAprendizado(db,"MRCF-R10-slope-synthetic","recipe-selection")
    try:
        assert g.estatisticas()==freeze["graph_stats"] and sha(canon(g.exportar_json()))==freeze["snapshot_sha"]
        for seed in HOLD:
            r,f=checkpoint(seed,"holdout",hpin,lambda:decisions(g,make(seed,"holdout"),globalbest));rows.append(r);fresh_hold+=f
            if f:calls+=r["native_calls"]
        for seed in GAP:
            r,f=checkpoint(seed,"gap",hpin,lambda:decisions(g,make(seed,"gap"),globalbest));gap.append(r);fresh_gap+=f
            if f:calls+=r["native_calls"]
        assert g.estatisticas()==freeze["graph_stats"] and sha(canon(g.exportar_json()))==freeze["snapshot_sha"]
    finally:g.fechar()
    hidden=[]
    for family in HO_FAM:
        for r in [v for v in rows if v["family"]==family and v["regime"]=="clean"][:10]:
            k=dict(r);k["id"]=r["id"]+"-hidden";k["regime"]="hidden";k["oracle_normalized_derivative"]=r["oracle_normalized_derivative"]+.5
            k["actions"]=outcomes({a:v["estimate"] for a,v in r["actions"].items()},k["oracle_normalized_derivative"])
            k["native_calls"]=0;k["group"]=r["group"];hidden.append(k)
    assert len(hidden)==40 and len({r["id"] for r in tr+rows+gap+hidden})==560
    groups={"all":metric(rows)}
    for kind in HO_FAM:groups["family_"+kind]=metric([r for r in rows if r["family"]==kind])
    for reg in REG:groups["regime_"+reg]=metric([r for r in rows if r["regime"]==reg])
    summary={"schema":spec["schema"],"spec":spec,"pin":pin,"frozen_sha":fh(freeze_path),"graph_snapshot_sha":fh(snap),"graph_stats":freeze["graph_stats"],
             "global_train_best":globalbest,"training_new":train_new,"train_groups":240,"holdout_groups":240,"gap":40,"hidden_paired":40,
             "new_native_calls":calls,"checkpoint":{"train_new":fresh_train,"holdout_new":fresh_hold,"gap_new":fresh_gap},
             "groups":groups,"gap_metrics":metric(gap),"hidden_metrics":metric(hidden),"gate":gate(groups,metric(gap)),
             "holdout_graph_unchanged":True,"neural_training":False,"prior_records_consumed":0,"prior_replay":0,"runtime_llm_calls":0,"elapsed_seconds":time.monotonic()-now}
    atomic(OUT/"summary.json",canon(summary));atomic(OUT/"experience.jsonl",b"".join(canon({"record":r,"digest":sha(canon(r))})+b"\n" for r in tr+rows+gap+hidden))
    print(json.dumps({"gate":summary["gate"],"graph":summary["graph_stats"],"global_best":globalbest,"all":groups["all"],
                      "groups":{k:v["methods"]["C"] for k,v in groups.items()},"hidden":summary["hidden_metrics"],"elapsed":summary["elapsed_seconds"]},indent=2))
if __name__=="__main__":run()
