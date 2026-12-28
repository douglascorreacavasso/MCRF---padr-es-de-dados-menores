"""Prospective protocol receptor: only genuine native result receipts, no preloaded fixture weights."""
from tempfile import TemporaryDirectory
from contextlib import closing
from pathlib import Path
from prova_tecnica import serve,req
from blocos_tecnicos import demo
import json,sqlite3
def run():
    gates=[]
    def ck(k,v):
        assert v,k
        gates.append(k)
    with TemporaryDirectory(prefix="mrcf-neural-cain-") as t:
        p=Path(t)/"profile"
        b,stop=serve(p)
        def post(d,receipt=None,independent=True,cain=False):
            body={"dataset":d,"macro":None,"registrar":False,"cain":cain}
            if receipt is not None:body["cainProtocol"]={"receipt":receipt,"independent":independent}
            code,out=req(b,"/api/blocos/analisar",body)
            assert code==200,out
            return out
        try:
            old=demo(n=8)
            r=post(old,cain=True);a=r["cain"]["alternatives"][0];receipt=a["receipt"];proto=a["protocol"]
            x=demo(seed=3001,n=proto["n_descoberta"],correcao=proto["correcao"])
            y=demo(seed=5002,n=proto["n_confirmacao"],correcao=proto["correcao"])
            x["confirmacao"]=y["confirmacao"]
            db=p/"cain24-mrcf-experiencia.sqlite"
            with closing(sqlite3.connect(db)) as c:ck("no invented initial labels",not c.execute("SELECT 1 FROM sqlite_master WHERE name='neural_evidence'").fetchone())
            ck("confirmation mandatory",post(x,receipt,False)["cainProtocol"]["status"]=="abstain")
            ck("unknown receipt rejected",post(x,"0"*64)["cainProtocol"]["status"]=="abstain")
            mixed=json.loads(json.dumps(x));mixed["descoberta"][0]["linhas"]=old["descoberta"][0]["linhas"]
            ck("exact origin block reuse rejected",post(mixed,receipt)["cainProtocol"]["status"]=="abstain")
            wrong=json.loads(json.dumps(x));wrong["correcao"]="Holm" if proto["correcao"]=="BY" else "BY"
            ck("post-hoc correction rejected",post(wrong,receipt)["cainProtocol"]["status"]=="abstain")
            native=post(x)["resultado"]
            answer=post(x,receipt)
            ck("native verdict unchanged",answer["resultado"]==native)
            z=answer["cainProtocol"]
            ck("objective receipt and cold start",z["status"]=="recorded" and z["neural"]["status"]=="cold_start" and z["neural"]["count"]==1)
            ck("label only estimability",z["label_evaluable"]==int(not any(v["estado"]=="abster" for v in native["achados"])))
            ck("dataset duplicate refused",post(x,receipt)["cainProtocol"]["status"]=="abstain")
            with closing(sqlite3.connect(db)) as c:
                saved=json.loads(c.execute("SELECT snapshot FROM neural_snapshot").fetchone()[0])
                ck("isolated real MLP empty trained weights",saved["receiver"]=="mrcf" and saved["state"]["functionalGuard"] is None and len(saved["receipts"])==1)
                ck("actual evidence not raw data",all('"linhas"' not in raw and '"dataset"' not in raw for raw, in c.execute("SELECT proof FROM neural_evidence")))
                ck("host report registry untouched",req(b,"/api/estado")[1]["relatorios"]==0)
                previous=saved["sha"]
        finally:stop()
        b,stop=serve(p)
        try:
            ck("reopened duplicate still refused",post(x,receipt)["cainProtocol"]["status"]=="abstain")
            u=demo(seed=6003,n=proto["n_descoberta"],correcao=proto["correcao"]);v=demo(seed=7004,n=proto["n_confirmacao"],correcao=proto["correcao"]);u["confirmacao"]=v["confirmacao"]
            n=post(u,receipt)["cainProtocol"]
            ck("new independent evidence after reopening",n["status"]=="recorded" and n["neural"]["status"]=="cold_start" and n["neural"]["count"]==2)
            with closing(sqlite3.connect(db)) as c:
                saved=json.loads(c.execute("SELECT snapshot FROM neural_snapshot").fetchone()[0]);ck("cold-start persistence and real cycles",saved["sha"]!=previous and len(saved["receipts"])==2 and saved["state"]["functionalGuard"] is None and [x["cycle"] for x in saved["state"]["functionalReplay"]]==[1,2])
                ck("database integrity",c.execute("PRAGMA integrity_check").fetchone()[0]=="ok")
        finally:stop()
    print(json.dumps({"status":"PASS","tested":len(gates),"gates":gates,"no_neural_training":True},ensure_ascii=False))
if __name__=="__main__":run()

