"""Novel synthetic group holdout, temporal prefix only, real HTTP MRCF."""
import sys,os,json,threading,sqlite3,copy,math
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import numpy as np
D=Path(__file__).resolve().parent;r=Path(os.getenv("MRCF_REPO",D.parent));sys.path.insert(0,str(r/"BANCADA_TECNICA"))
from micro_series import analisar_micro, forecast
from micro_incerteza import analisar_incerteza
from mrcf_tecnico import App,root
from motor_tecnico import canonical
from prova_tecnica import run as regression1
from prova_blocos import run as regression2
families=["stable","hetero","level","spike","volatile","future_only","long_gap"]
def generate(f,i):
    rng=np.random.default_rng(76237+i*41);n=96
    x=np.r_[0.,np.cumsum(rng.uniform(.92,1.08,n-1))]
    t=x/x[-1];signal=.15+.85*t+.16*t*t
    noise=rng.normal(0,.003,n)
    if f=="hetero":noise*=.6+1.1*np.sin(t*8)**2
    y=signal+noise
    # Observe only changes BEFORE last target except declared counterexample.
    if f=="level":y[-2]+=.31;y[-1]+=.31
    if f=="spike":y[-2]+=.45
    if f=="volatile":y[-4:-1]+=[-.24,.31,-.19];y[-1]+=.21
    if f=="future_only":y[-1]+=.31
    if f=="long_gap":
        x[-1]+=100;t=x[-1]/x[-2];y[-1]=.15+.85*t+.16*t*t
    scale=[1e-75,1e-6,1.,1e6,1e75][i%5];y*=scale
    samples=[{"x":float(a),"y":float(b)} for a,b in zip(x,y)]
    target=samples[-1]["y"];samples[-1]["y"]=None
    row={"id":f"synthetic_{f}_{i}","group":f"new_{f}_{i}","split":"train" if i<4 else "holdout","precision":"alta" if i%2==0 else "baixa","unit_x":"u","unit_y":"u","samples":samples}
    return row,target
def metric(f,target):
    if f["status"]!="previsto":return {"accepted":False,"reason":f.get("reason"),"covered":None,"err":None,"radius":None}
    scale=f["scale"];err=abs(f["prediction"]-target)/scale;radius=f["radius"]/scale
    return {"accepted":True,"covered":bool(f["lower"]<=target<=f["upper"]),"err":err,"radius":radius,"within_tolerance":abs(f["prediction"]-target)<=f["tolerance"]}
def data(row):return {"schema":"series-experience/v1","series":[row]}
cases=[];paired={}
for i in range(16):
    for f in families:
        row,target=generate(f,i);dataset=data(row);old=analisar_micro(dataset)["series"][0]["forecast"];new=analisar_incerteza(dataset,synthetic=True)["series"][0]["forecast"]
        assert new["previous"]==old
        if new["status"]=="previsto":assert old["status"]=="previsto" and new["prediction"]==old["prediction"] and new["radius"]<=old["tolerance"]
        if f=="stable":paired[i]=(copy.deepcopy(row["samples"]),old,new)
        if f=="future_only":assert paired[i]==(row["samples"],old,new)
        cases.append(dict(family=f,i=i,split=row["split"],precision=row["precision"],scale_group=i%5,A=metric(old,target),B=metric(new,target)))
def summary(group,k):
    selected=[v[k] for v in group if v[k]["accepted"]]
    covered=sum(v["covered"] for v in selected)
    cov=covered/len(selected) if selected else None
    return dict(total=len(group),accepted=len(selected),abstained=len(group)-len(selected),covered=covered,accepted_misses=len(selected)-covered,coverage=cov,nominal_deviation=abs(cov-.9) if cov is not None else None,mae=float(np.mean([v["err"] for v in selected])) if selected else None,mean_radius=float(np.mean([v["radius"] for v in selected])) if selected else None)
h=[v for v in cases if v["split"]=="holdout"]
groups={"stable":[v for v in h if v["family"] in ("stable","hetero")],"observable_break":[v for v in h if v["family"] in ("level","spike","volatile")],"future_only":[v for v in h if v["family"]=="future_only"],"long_gap":[v for v in h if v["family"]=="long_gap"],"all":h}
stats={name:{k:summary(g,k) for k in ("A","B")} for name,g in groups.items()}
family_stats={n:{k:summary([v for v in h if v["family"]==n],k) for k in ("A","B")} for n in families}
s=stats["stable"];b=stats["observable_break"]
checks={"stable_accept":s["B"]["accepted"]>=.9*s["A"]["accepted"],"stable_coverage":s["B"]["coverage"] is not None and s["A"]["coverage"] is not None and s["B"]["coverage"]>=s["A"]["coverage"]-.02,"observable_miss_reduction":b["A"]["accepted_misses"]>0 and b["B"]["accepted_misses"]<=.5*b["A"]["accepted_misses"],"long_gap":stats["long_gap"]["B"]["accepted"]==0,"same_point_and_tolerance":True,"future_shock_indistinguishable":True}
# Real HTTP handler, isolated disposable profile. No raw registration on new route.
row,_=generate("level",6);dataset=data(row)
with App(root(D/"disposable-profile"),0) as srv:
    thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
    def post(path,body):
        try:
            with urlopen(Request(f"http://127.0.0.1:{srv.server_port}"+path,canonical(body),{"Content-Type":"application/json","X-MRCF-Tecnico":"v1"}),timeout=20) as res:return res.status,json.load(res)
        except HTTPError as e:return e.code,json.load(e)
    try:
        a,b=post("/api/micro/incerteza",{"dataset":dataset,"registrar":False,"synthetic":True})
        assert a==200 and b=={"resultado":analisar_incerteza(dataset,synthetic=True),"gravado":False}
        a,b=post("/api/micro/analisar",{"dataset":dataset,"registrar":False});assert a==200 and b["resultado"]==analisar_micro(dataset)
        invalid=copy.deepcopy(dataset);invalid["series"][0]["samples"][-1]["y"]=3
        family=copy.deepcopy(dataset);family["series"][0]["family"]="leak"
        twins=copy.deepcopy(dataset);t=copy.deepcopy(row);t["id"]="newid";t["split"]="train" if row["split"]=="holdout" else "holdout";twins["series"].append(t)
        guards={}
        for name,body in [("target",{"dataset":invalid,"registrar":False,"synthetic":True}),("origin",{"dataset":dataset,"registrar":False,"synthetic":False}),("register",{"dataset":dataset,"registrar":True,"synthetic":True}),("family",{"dataset":family,"registrar":False,"synthetic":True}),("group",{"dataset":twins,"registrar":False,"synthetic":True})]:
            guards[name]=post("/api/micro/incerteza",body)[0]
        assert set(guards.values())=={422},guards
    finally:srv.shutdown();thread.join()
with sqlite3.connect(D/"disposable-profile"/"relatorios-minimos.sqlite3") as con:assert con.execute("select count(*) from laudos").fetchone()[0]==0
regression1(); regression2()
checks.update(http_parity=True,default_http_parity=True,old_regressions=True,no_raw_registration=True)
receipt={"checks":checks,"holdout_total":len(h),"summary":stats,"families":family_stats,"cases":cases,"guards":guards,"scope":"synthetic temporal empirical calibration; no guarantee under dependence","original":"MRCF 1.3.0 micro forecast untouched"}
(D/"receipt.json").write_text(json.dumps(receipt,indent=2));print(json.dumps({k:v for k,v in receipt.items() if k not in ("cases","families")},indent=2))
assert all(checks.values()),checks
