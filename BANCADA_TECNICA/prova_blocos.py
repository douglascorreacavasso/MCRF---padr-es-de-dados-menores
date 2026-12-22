"""Prova V2: exato, blocos, Monte Carlo, sensibilidade, deriva, cache, ponte e HTTP."""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import numpy as np
from blocos_tecnicos import Cache, demo, infer, multiple, validate,normalize_macro, BOOT
from prova_tecnica import serve,req
from grafo_aprendizado import wilson

HINT={"schema":"mrc.hipotese.tecnica.v1","dominio":"benchmark-tecnico-civil","hipotese":"cpu-latencia",
      "origem_fingerprint":hashlib.sha256(b"referencia macro sintetica").hexdigest(),"versao_emissor":"fixture-1"}

def run():
    g=np.arange(6.)
    ex=infer(g,g,142)
    assert ex["p"]==1/720 and ex["perm"]=="exata" and ex["perm_n"]==720
    assert infer(g,g[::-1],144)["p"]==1
    # Ties have repeated assignments, no invalid point-mass extrapolation.
    tie=np.array([1,1,2,2,3,3],float)
    assert abs(infer(tie,tie,1)["p"]-8/720)<1e-15
    mc=infer(np.arange(10.),np.arange(10.),123)
    assert mc["perm"]=="monte-carlo" and mc["p"]>=1/4096 and mc["bootstrap_validos"]>=.8*BOOT and np.allclose(mc["intervalo"],[1.,1.],atol=1e-12)
    assert np.allclose(multiple([.001,.03,.05,.4],"Holm"),[.004,.09,.10,.40])
    c=Cache(2)
    for n in (6,10):
        r,reuse=c.run(demo(n=n))
        a=r["achados"][0]
        assert not reuse and a["estado"]=="replicado",a
        assert a["descoberta"]["N"]==n
    # Rows duplicated within blocks do not increase n, change p or become fake replicas.
    d=demo(n=6); dr=deepcopy(d)
    for lot in ("descoberta","confirmacao"):
        for block in dr[lot]:block["linhas"]*=2
    r,_=c.run(d);r2,_=c.run(dr)
    assert r["achados"]==r2["achados"] and r["total_linhas"]!=r2["total_linhas"]
    assert c.run(dr)[1]
    assert c.run(demo(n=4))[0]["achados"][0]["motivo"]=="blocos_insuficientes_ou_constante"
    assert not c.run(d)[1]  # bounded LRU evicted this older result
    assert c.run(demo(n=10,kind="deriva"))[0]["achados"][0]["motivo"]=="deriva_marginal_de_bloco"
    bh,_=c.run(demo(n=6,correcao="BH"))
    assert bh["correcao_decisao"]=="BY" and bh["achados"][0]["descoberta"]["q_decisao"]>bh["achados"][0]["descoberta"]["q"]
    safe=normalize_macro(HINT);assert safe==HINT
    try:normalize_macro({**HINT,"comando":"invalido"})
    except ValueError:pass
    else:raise AssertionError("instrução externa não é envelope")
    with tempfile.TemporaryDirectory(prefix="mrcf-blocos-") as t:
        p=Path(t)/"perfil"
        b,stop=serve(p)
        try:
            assert req(b,"/blocos")[0]==200
            d=req(b,"/api/blocos/demo")[1]
            r1=req(b,"/api/blocos/analisar",{"dataset":d,"registrar":True,"macro":HINT})[1]
            assert r1["resultado"]["feedback_macro"]["autoexecutado"] is False
            r2=req(b,"/api/blocos/analisar",{"dataset":d,"registrar":True,"macro":HINT})[1]
            assert r1["resultado"]==r2["resultado"] and r2["reuso_cache"]
            assert req(b,"/api/estado")[1]["relatorios"]==1
            assert req(b,"/api/blocos/analisar",{"dataset":d,"registrar":False,"macro":HINT},orig="http://example.invalid")[0]==403
            ev=r1["resultado"]["event_id"]
        finally:stop()
        b,stop=serve(p)
        try:
            r=req(b,"/api/exportar/"+ev)[1]
            assert r["schema"]=="mrcf.resultado.blocos.v2" and r["event_id"]==ev and "linhas" not in r
            assert req(b,"/api/estado")[1]["grafo"]["eventos"]>0
        finally:stop()
    print("MRCF V1.2: exato, Monte Carlo, reamostragem, cache, deriva e HTTP/SQLite aprovados.",flush=True)

def bounds(k,n):
    return [round(wilson(k,n),6),round(1-wilson(n-k,n),6)]

def measure():
    c=Cache()
    by={}
    for n in (6,8,12):
        rows={}
        for kind in ("nulo","positivo","inversao","deriva"):
            verified=rej=abst=0
            for seed in range(100,120):
                r,_=c.run(demo(seed,n,kind));a=r["achados"][0]
                verified+=int(a["estado"]=="replicado")
                rej+=int(any(h["estado"]=="replicado" for h in r["achados"]))
                abst+=int(a["estado"]=="abster")
            rows[kind]=dict(n_tabelas=20,cpu_latencia_replicou=verified,
                qualquer_replicou=rej,cpu_latencia_absteve=abst,ic95_wilson_taxa_qualquer=bounds(rej,20))
        by[str(n)]=rows
    print(json.dumps({"experimento":"provas sintéticas; estimativas amostrais, não garantia populacional", "por_numero_blocos":by},indent=2))

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--bancada",action="store_true");opts=a.parse_args()
    run()
    if opts.bancada:measure()
