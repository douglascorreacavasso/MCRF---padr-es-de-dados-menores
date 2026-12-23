"""Reproducible synthetic proof, using real MRCF HTTP handler and throwaway SQLite."""
import json, math, random, sqlite3, sys, threading
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from micro_series import analisar_micro,geometry,parametric_curvature
from mrcf_tecnico import App,root
from motor_tecnico import canonical
def run(base,seed_offset=0):
    cases=[]; labels={}
    for split in ("train","holdout"):
        for family in ("linear","quadratic","cubic","sin","noisy","quantized","moderate","spikes","missing","extreme","flat","scaled","irregular"):
            for precision in ("alta","baixa"):
                seed=seed_offset+(100 if split=="train" else 541)
                rng=random.Random(seed+len(family))
                x=[j*.1+(rng.uniform(-.02,.02) if family=="irregular" else 0) for j in range(65)]
                c=2 if split=="train" else -3
                y=[c+(3*t if family=="linear" else t*t if family=="quadratic" else t**3 if family=="cubic" else math.sin(4*t) if family=="sin" else 2*t+rng.gauss(0,1) if family=="noisy" else 2*t+rng.gauss(0,.2) if family=="moderate" else round(t*.7) if family=="quantized" else t+(15 if j%13==0 else 0) if family=="spikes" else t*t if family=="missing" else 1e90*t*t if family=="extreme" else 0 if family=="flat" else 1e-70*t*t if family=="scaled" else t*t) for j,t in enumerate(x)]
                # Scaled case use independent additive shift of same scale, not floating point lost.
                if family=="scaled": y=[1e-70*(t*t+c) for t in x]
                if family=="missing":
                    for j in (15,29,41):y[j]=None
                i=f"s{seed_offset}-{split}-{family}-{precision}"
                labels[i]={"family":family,"target":y[-1],"x":x,"y":y}
                cases.append({"id":i,"group":f"s{seed_offset}-{split}-{family}","unit_x":"u","unit_y":"u","split":split,
                              "precision":precision,"samples":[{"x":a,"y":b} for a,b in zip(x,y)]})
    d={"schema":"series-experience/v1","series":cases}
    # Holdout last sample value withheld at interface.
    for row in d["series"]:row["samples"][-1]["y"]=None
    with App(root(base/"db-v2"),0) as srv:
        thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
        def post(data,registrar=True):
            body={"dataset":data,"registrar":registrar}
            with urlopen(Request(f"http://127.0.0.1:{srv.server_port}/api/micro/analisar",canonical(body),{"Content-Type":"application/json","X-MRCF-Tecnico":"v1"}),timeout=20) as resp:return json.load(resp)
        first=post(d); repeat=post(d)
        assert first==repeat
        held=first["resultado"]["series"]
        changed=json.loads(json.dumps(d))
        for row in changed["series"]:row["samples"][-1]["y"]=1e90
        without=post(changed,False)["resultado"]["series"]
        assert [r["forecast"] for r in held]==[r["forecast"] for r in without]
        # Group leakage and duplicate x invalid.
        invalid=json.loads(json.dumps(d));invalid["series"][-1]["group"]=invalid["series"][0]["group"]
        for bad in [invalid,{"schema":"series-experience/v1","series":[dict(d["series"][0],family="leak")]}]:
            try:post(bad,False);raise AssertionError("invalid accepted")
            except HTTPError as e:assert e.code==422
        srv.shutdown();thread.join()
    with sqlite3.connect(base/"db-v2"/"relatorios-minimos.sqlite3") as con:
        rows=con.execute("select relatorio from micro_laudos").fetchall()
        assert len(rows)==1 and "geometry" not in rows[0][0] and "samples" not in rows[0][0]
    evidence=[]
    for r in held:
        f=r["forecast"]; lab=labels[r["id"]]; rec={"id":r["id"],"family":lab["family"],"split":r["split"],"precision":r["precision"],"status":f["status"],"reason":f.get("reason")}
        if f["status"]=="previsto":
            actual=lab["target"]; err=abs(f["prediction"]-actual)
            rec.update(error_normalized=err/f["scale"],baseline_error_normalized=abs(f["baseline"]-actual)/f["scale"],within_tolerance=err<=f["tolerance"],covered=f["lower"]<=actual<=f["upper"])
        evidence.append(rec)
        if lab["family"] in ("quadratic","irregular"):
            assert max(abs(p["d2"]-2) for p in r["geometry"]["points"])<1e-9
        if lab["family"]=="linear":
            assert max(abs(p["d2"]) for p in r["geometry"]["points"])<1e-9
    check=geometry([-2.,-1.,0.,1.,2.],[-8.,-1.,0.,1.,8.])
    assert check["sign_changes"]==[3]
    t=[j*.01 for j in range(101)]
    circle=parametric_curvature(t,[2*math.cos(a) for a in t],[2*math.sin(a) for a in t])
    assert len(circle)==99 and max(abs(p["k"]-.5) for p in circle)<2e-5
    assert parametric_curvature([0.,1.,2.],[3.,3.,3.],[2.,2.,2.])==[]
    assert geometry([0,1,2],[0,None,4])["status"]=="abster"
    summary={}
    for split in ("train","holdout"):
        for p in ("alta","baixa"):
            g=[r for r in evidence if r["split"]==split and r["precision"]==p]; pred=[r for r in g if r["status"]=="previsto"]
            summary[split+"-"+p]={"total":len(g),"accepted":len(pred),"abstained":len(g)-len(pred),"within_tolerance":sum(r["within_tolerance"] for r in pred),"covered":sum(r["covered"] for r in pred),"mean_normalized_error":sum(r["error_normalized"] for r in pred)/len(pred) if pred else None,"same_subset_baseline":sum(r["baseline_error_normalized"] for r in pred)/len(pred) if pred else None}
    return {"schema":"mrcf.micro.synthetic-proof/v1","base_pin":"ada84362b8f20567d72ea692e0cb285d3252ea63","http_replay":True,"future_target_invariance":True,"duplicate_registration":True,"group_leakage_rejected":True,"family_rejected":True,"geometry_analytic_checks":True,"parametric_circle_check":True,"summary":summary,"cases":evidence,
            "limitations":["synthetic only","no coverage guarantee, serial dependence","no physical units comparable unless chosen","peak candidates noise-sensitive","no production records or promotion"]}
if __name__=="__main__":
    base=Path(sys.argv[1]); results=[]
    for seed in (0,1000,2000):
        folder=base/f"seed-{seed}";folder.mkdir(exist_ok=False)
        results.append(run(folder,seed))
    summary={}; cases=[c for r in results for c in r["cases"]]
    for split in ("train","holdout"):
        for p in ("alta","baixa"):
            g=[r for r in cases if r["split"]==split and r["precision"]==p]; pred=[r for r in g if r["status"]=="previsto"]
            summary[split+"-"+p]={"total":len(g),"accepted":len(pred),"abstained":len(g)-len(pred),"within_tolerance":sum(r["within_tolerance"] for r in pred),"covered":sum(r["covered"] for r in pred),"mean_normalized_error":sum(r["error_normalized"] for r in pred)/len(pred) if pred else None,"same_subset_baseline":sum(r["baseline_error_normalized"] for r in pred)/len(pred) if pred else None}
    result={**results[0],"summary":summary,"cases":cases,"seed_offsets":[0,1000,2000]}
    (base/"micro-proof.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf8");print(json.dumps(result["summary"]))

