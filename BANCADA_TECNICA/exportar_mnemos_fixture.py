"""Exportação explicitamente autorizada da fixture V2, sem enviar para MNEMOS."""
import argparse
import hashlib
import json
from pathlib import Path
from blocos_tecnicos import Cache,demo
from motor_tecnico import canonical
from prova_blocos import HINT
from validar_envelope_blocos import verify


def pacote(candidato):
    verify(candidato)
    # Only the committed synthetic fixture, not arbitrary user datasets.
    truth,_=Cache().run(demo(n=6),HINT)
    if candidato!=truth:raise ValueError("Exportação autorizada somente para a fixture sintética congelada da bancada V2.")
    rows=[]
    for p in candidato["achados"]:
        if p["estado"]=="abster":continue
        d=p["descoberta"]
        x={"hipotese":p["id"],"n_blocos":d["N"],"rho":d["rho"],"q":d["q_decisao"],"estabilidade":d["estabilidade"]}
        key=hashlib.sha256(canonical(["mrcf.revisao.blocos.sintetico.v1",candidato["event_id"],p["id"]])).hexdigest()
        rows.append(dict(project="MRCF",task="triagem-revisao-blocos",schema_id="mrcf.revisao.blocos.sintetico.v1",
                         x=x,y=p["estado"]=="replicado",event_id=key,source="fixture-mrcf-v12-autorizada"))
    return rows


if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("envelope",type=Path)
    a.add_argument("--autorizar-copia-fixture",action="store_true")
    o=a.parse_args()
    if not o.autorizar_copia_fixture:raise SystemExit("Nenhuma exportação gerada sem autorização explícita.")
    if o.envelope.stat().st_size>64*1024:raise SystemExit("Envelope excede limite.")
    print(json.dumps(pacote(json.loads(o.envelope.read_text("utf8"))),ensure_ascii=False))
