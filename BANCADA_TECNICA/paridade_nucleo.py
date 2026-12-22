"""Teste de paridade com o núcleo do próprio Douglas, opcional, por SHA."""
import hashlib
import importlib.util
from pathlib import Path
import numpy as np
from motor_tecnico import analisar, demo, adjust, internal_rank

PIN="709bbd9a639bea300bfa6f49315b920e6803784ad770ed2d2e6d0a367b973982"
PIN_GEP="87ea6208a54b491c7d6bcb518cf40a42b9f43d836429316f8404084d270c48f9"


def carregar(arquivo,expected,name):
    p=Path(arquivo)
    if not p.is_file() or p.stat().st_size>1000000 or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
        raise ValueError("Fonte local não corresponde à revisão permitida; nenhuma execução.")
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def validar(rank_module):
    a=np.array([8,8,3.,13.,2.,2.]); ps=[.01,.03,.011,.92,.0005]
    np.testing.assert_allclose(rank_module.rank(a),internal_rank(a),rtol=0,atol=0)
    np.testing.assert_allclose(rank_module.bh(ps),adjust(ps),rtol=1e-12,atol=1e-12)
    for i,k in enumerate(["positivo","nulo","invertido","descoberta","constante"]):
        d=demo(k,n=24,seed=111+i)
        assert analisar(d,rank_module.rank,rank_module.bh)==analisar(d)
    return {"status":"paridade","fixtures":5,"estatistica":"rank e BH; cauda extrapolada do núcleo anterior não foi usada"}


if __name__=="__main__":
    import argparse,json,tempfile
    ap=argparse.ArgumentParser()
    ap.add_argument("fonte")
    ap.add_argument("--gep")
    a=ap.parse_args()
    m=carregar(a.fonte,PIN,"nucleo_mrcf_pin")
    r=validar(m)
    if a.gep:
        g=carregar(a.gep,PIN_GEP,"gep_mrcf_pin")
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"probe.gep.sqlite"
            db=g.GEP("mrcfprobe",str(path),versao_programa="1.1.0",autor="fixture")
            try:
                with db.lote():
                    start=db.no("analise-tecnica","Análise técnica sintética",tipo="estado",camada="fixture",origem="simulacao_propria")
                    end=db.no("replica","Replicação sintética",tipo="padrao",camada="fixture",origem="simulacao_propria")
                    db.aresta(start,end,"usa",1.0,origem="simulacao_propria")
                assert db.con.execute("SELECT count(*) FROM gep_nos").fetchone()[0]==2
                assert db.con.execute("SELECT count(*) FROM gep_arestas").fetchone()[0]==1
            finally:db.fechar()
        r["gep_local_prova"]="2 nós e 1 aresta sintéticos; não ativado no app"
    print(json.dumps(r,ensure_ascii=False))
