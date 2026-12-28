from tempfile import TemporaryDirectory
from contextlib import closing
from pathlib import Path
from prova_tecnica import serve,req
from cain_review import make_request,replay
import json
import sqlite3

def run():
    gates=[]
    def ck(name,v):
        assert v,name
        gates.append(name)
    with TemporaryDirectory(prefix="mrcf-cain-") as t:
        p=Path(t)/"profile"
        b,stop=serve(p)
        try:
            ck("version",req(b,"/api/estado")[1]["version"]=="1.2.2")
            d=req(b,"/api/blocos/demo")[1]
            base=req(b,"/api/blocos/analisar",{"dataset":d,"registrar":False,"macro":None})[1]
            ck("baseline no CAIN", "cain" not in base)
            auto=req(b,"/api/blocos/analisar",{"dataset":d,"registrar":False,"macro":None,"cain":True})[1]
            ck("actual baseline preserved",auto["resultado"]==base["resultado"])
            x=auto["cain"]
            ck("actual R24",x["status"]=="proposed" and x["engine"]=="24.0.1")
            ck("independent variants",len(x["alternatives"])>=2 and len({tuple(a["path"]) for a in x["alternatives"]})==len(x["alternatives"]))
            ck("bounded",0<x["used"]<=900)
            event=base["resultado"]["event_id"]
            from blocos_tecnicos import Cache,demo
            seen=set()
            for i,a in enumerate(x["alternatives"]):
                proto=a["protocol"];n1=proto["n_descoberta"];n2=proto["n_confirmacao"];cor=proto["correcao"]
                key=(n1,n2,cor)
                assert key not in seen and n1!=8 and n2!=8 and proto["dados_novos_independentes"]
                seen.add(key)
                for mode in ("positivo","nulo"):
                    f1=demo(seed=120+i,n=n1,kind=mode,correcao=cor)
                    f2=demo(seed=220+i,n=n2,kind=mode,correcao=cor)
                    f1["confirmacao"]=f2["confirmacao"]
                    rr,_=Cache().run(f1)
                    actual=rr["achados"][0]
                    assert actual["n_descoberta"]==n1 and actual["n_confirmacao"]==n2 and rr["correcao_decisao"]==cor
                    if mode=="nulo":assert not any(h["estado"]=="replicado" for h in rr["achados"])
            ck("novel prospective designs and native synthetic controls",len(seen)==3)
            m=req(b,"/api/cain/revisar",{"event":event})[1]
            ck("manual session",m["alternatives"]==x["alternatives"] and m["used"]==x["used"])
            with closing(sqlite3.connect(p/"cain24-mrcf-experiencia.sqlite")) as db:
                ck("validated proposals persisted once",db.execute("select count(*) from proposals").fetchone()[0]==3)
                ck("no feedback before explicit action",not db.execute("select 1 from sqlite_master where name='feedback'").fetchone())
            a=x["alternatives"][0]["receipt"]
            ck("foreign origin rejected",req(b,"/api/cain/feedback",{"receipt":a,"ok":True},orig="http://example.invalid")[0]==403)
            ck("foreign receipt rejected",req(b,"/api/cain/feedback",{"receipt":"0"*64,"ok":True})[0]==422)
            ck("foreign event rejected",req(b,"/api/cain/revisar",{"event":"0"*64})[0]==422)
            ck("feedback accepted",req(b,"/api/cain/feedback",{"receipt":a,"ok":True})[1]["total"]==1)
            ck("feedback dedup",req(b,"/api/cain/feedback",{"receipt":a,"ok":True})[1]["total"]==1)
            ck("conflicting feedback refused",req(b,"/api/cain/feedback",{"receipt":a,"ok":False})[0]==422)
            ck("host untouched",req(b,"/api/estado")[1]["relatorios"]==0)
            with closing(sqlite3.connect(p/"cain24-mrcf-experiencia.sqlite")) as db:
                ck("isolated integrity",db.execute("pragma integrity_check").fetchone()[0]=="ok")
                graph=json.loads(db.execute("select snapshot from graph").fetchone()[0])
                ck("native CAIN graph weights",graph["projeto"]=="cain24-mrcf" and sum(x["acertos"] for x in graph["arestas"].values())==1 and len(graph["eventos"])==1)
                row=db.execute("select proposal from feedback").fetchone()[0]
                ck("minimal typed review", "dataset" not in row and "linhas" not in row and "mrcf-benchmark-review" in row)
        finally:stop()
        b,stop=serve(p)
        try:
            ck("session isolation",req(b,"/api/cain/revisar",{"event":event})[0]==422)
            req(b,"/api/blocos/analisar",{"dataset":d,"registrar":False,"macro":None})
            m=req(b,"/api/cain/revisar",{"event":event})[1]
            ck("native graph consultation after restart",m["experience"]["ranked"]==1)
            ck("feedback restart persistence",req(b,"/api/cain/feedback",{"receipt":m["alternatives"][0]["receipt"],"ok":True})[1]["total"]==1)
        finally:stop()
    print(json.dumps({"gates":gates,"passed":len(gates),"status":"PASS"},ensure_ascii=False))

if __name__=="__main__":run()


