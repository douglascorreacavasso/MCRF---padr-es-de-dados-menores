"""Prova de release em HTTP loopback e SQLite sintético; sem acesso à fila de produção."""
import argparse
import json
from pathlib import Path
import tempfile
import threading
from urllib.request import Request,urlopen
from urllib.error import HTTPError

from motor_tecnico import demo, analisar
def req(base,route,data=None,*,orig=None):
    headers={"X-MRCF-Tecnico":"v1","Content-Type":"application/json"}
    if orig:headers["Origin"]=orig
    body=json.dumps(data).encode() if data is not None else None
    try:
        with urlopen(Request(base+route,data=body,headers=headers),timeout=15) as r:
            content=r.read()
            return r.status,json.loads(content) if r.headers.get_content_type()=="application/json" else content
    except HTTPError as e:
        with e:return e.code,json.loads(e.read())

def serve(p):
    from mrcf_tecnico import App,root
    app=App(root(str(p)),0)
    t=threading.Thread(target=app.serve_forever,daemon=True)
    t.start()
    def stop():
        app.shutdown();app.server_close(); t.join(5)
    return f"http://127.0.0.1:{app.server_port}",stop

def run():
    with tempfile.TemporaryDirectory(prefix="mrcf-tecnico-") as d:
        p=Path(d)/"perfil"
        b,stop=serve(p)
        try:
            assert req(b,"/")[0]==200
            assert req(b,"/icone.ico")[0]==200
            assert req(b,"/api/sutil/mega")[0]==404
            assert req(b,"/api/analisar",{"dataset":demo(),"registrar":False},orig="http://example.invalid")[0]==403
            status,record=req(b,"/api/analisar",{"dataset":demo(),"registrar":False})
            assert status==200 and not record["gravado"]
            a=record["resultado"]["achados"][0]
            assert a["estado"]=="replicado" and a["p_descoberta"]>=.0005 and a["q_descoberta"]>=a["p_descoberta"]
            assert req(b,"/api/estado")[1]["relatorios"]==0
            status,stored=req(b,"/api/analisar",{"dataset":demo(),"registrar":True})
            assert status==200 and stored["gravado"] and stored["resultado"]==record["resultado"]
            assert req(b,"/api/analisar",{"dataset":demo(),"registrar":True})[1]==stored
            # Ensure strict field rejection and duplicated IDs cannot leak across cohorts.
            bad=demo();bad["descoberta"][0]["extra"]="fora-do-escopo"
            assert req(b,"/api/analisar",{"dataset":bad,"registrar":False})[0]==422
            bad=demo();bad["confirmacao"][0]["caso"]=bad["descoberta"][0]["caso"]
            assert req(b,"/api/analisar",{"dataset":bad,"registrar":True})[0]==422
            assert req(b,"/api/estado")[1]["relatorios"]==1
            assert req(b,"/api/estado")[1]["grafo"]["eventos"]<=4
            bshort=req(b,"/api/analisar",{"dataset":demo(n=8),"registrar":False})[1]
            assert all(a["estado"]=="abster" for a in bshort["resultado"]["achados"])
            inv=req(b,"/api/analisar",{"dataset":demo("invertido"),"registrar":False})[1]["resultado"]["achados"][0]
            assert inv["rho_confirmacao"]<0 and inv["estado"]=="nao-replicado"
            evid=stored["resultado"]["event_id"]
        finally:stop()
        b,stop=serve(p)
        try:
            assert req(b,"/api/exportar/"+evid)[1]==stored["resultado"]
            assert req(b,"/api/estado")[1]["relatorios"]==1
            assert req(b,"/api/estado")[1]["grafo"]["eventos"]>0
            raw=json.dumps(req(b,"/api/exportar/"+evid)[1])
            assert not any(k in raw for k in ('"caso"', '"cpu_pct"', '"latencia_ms"'))
        finally:stop()
    print("MRCF técnico: HTTP local, grafo persistente, replay idempotente, exportação mínima e guardas aprovados.",flush=True)

def benchmark():
    # Comparador forte: mesmos p/q e efeito, só no primeiro lote.
    cases={}
    for k in ["positivo","nulo","invertido","descoberta","constante"]:
        rep=0;baseline=0;abster=0;any_rep=0
        for i in range(24):
            r=analisar(demo(k,n=(20,28,40,56)[i%4],seed=92013+i))
            a=r["achados"][0]
            baseline+=int(a["rho_descoberta"] is not None and a["rho_descoberta"]>=.45 and a["q_descoberta"]<=.05)
            rep+=int(a["estado"]=="replicado");abster+=int(a["estado"]=="abster")
            any_rep+=int(any(x["estado"]=="replicado" for x in r["achados"]))
        cases[k]=dict(casos=24,replicou_cpu_latencia=rep,baseline_so_descoberta=baseline,
                      absteve_cpu_latencia=abster,replicou_qualquer_das_4=any_rep)
    assert cases["positivo"]["replicou_cpu_latencia"]>=23
    assert cases["invertido"]["replicou_cpu_latencia"]==0
    assert cases["nulo"]["replicou_qualquer_das_4"]<=1
    print(json.dumps({"objetivo":"medir replicação de sinal conhecido em fixtures", "lotes":cases},indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--bancada",action="store_true")
    opts=ap.parse_args()
    run()
    if opts.bancada:benchmark()
