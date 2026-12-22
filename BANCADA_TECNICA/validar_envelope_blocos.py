"""Validação independente de envelope V2 (somente biblioteca padrão; não executa hipóteses)."""
import argparse
import json
import math
import re
from pathlib import Path

IDS={"cpu-latencia","fila-latencia","fila-memoria","fila-falha"}
P_RE=re.compile(r"^[0-9a-f]{64}$")

def number(x,a,b):
    return type(x) in (int,float) and math.isfinite(x) and a<=x<=b

def near(a,b):return abs(a-b)<=1e-9

def adjusted(ps,method):
    order=sorted(range(4),key=lambda i:ps[i])
    vals=[ps[i] for i in order]
    k=(25/12 if method=="BY" else 1.)
    if method=="Holm":res=[min(1.,max(vals[j]*(4-j) for j in range(i+1))) for i in range(4)]
    else:res=[min(1.,min(k*4*vals[j]/(j+1) for j in range(i,4))) for i in range(4)]
    out=[0.]*4
    for j,v in zip(order,res):out[j]=v
    return out

def require(ok):
    if not ok:raise ValueError("Envelope incoerente ou fora do contrato")

def verify(r):
    require(isinstance(r,dict) and set(r)=={"schema","event_id","dominio","metodo","correcao","correcao_decisao","total_linhas","total_blocos","achados","feedback_macro"})
    require(r["schema"]=="mrcf.resultado.blocos.v2" and r["dominio"]=="benchmark-tecnico-civil" and r["metodo"]=="blocos-spearman-exato-mc-v2")
    require(isinstance(r["event_id"],str) and bool(P_RE.fullmatch(r["event_id"])))
    c=r["correcao"];cd=r["correcao_decisao"]
    require(c in ("BY","BH","Holm") and cd==("BY" if c=="BH" else c))
    require(all(isinstance(r[k],str) and re.fullmatch(r"\d{1,4}/\d{1,4}",r[k]) for k in ("total_linhas","total_blocos")))
    line=[int(x) for x in r["total_linhas"].split("/")]
    block=[int(x) for x in r["total_blocos"].split("/")]
    require(all(1<=b<=32 and 3*b<=n<=24*b for b,n in zip(block,line)))
    rows=r["achados"]
    require(isinstance(rows,list) and len(rows)==4 and all(isinstance(i,dict) for i in rows) and {i.get("id") for i in rows}==IDS)
    for i,side in enumerate(("descoberta","confirmacao")):
        n=block[i]
        a=[u[side] for u in rows]
        for x in a:
            require(isinstance(x,dict) and set(x)=={"rho","p","N","perm","perm_n","estabilidade","intervalo","bootstrap_validos","q","q_decisao"})
            require(type(x["N"]) is int and x["N"]==n and number(x["p"],1/5040,1) and type(x["bootstrap_validos"]) is int and 0<=x["bootstrap_validos"]<=399)
            r0=x["rho"];p=x["p"];v=x["estabilidade"];ci=x["intervalo"]
            if r0 is None:require(p==1 and x["perm"]=="abster" and x["perm_n"]==0 and v is None and ci is None and not x["bootstrap_validos"])
            else:
                require(n>=6 and number(r0,-1,1) and number(v,0,1) and near(v*n,round(v*n)))
                count=math.factorial(n) if n<=7 else 4096
                require(x["perm"]==("exata" if n<=7 else "monte-carlo") and x["perm_n"]==(count if n<=7 else 4095))
                require(p>=1/count and near(p*count,round(p*count)))
                if ci is not None:
                    require(n>=8 and x["bootstrap_validos"]>=320 and isinstance(ci,list) and len(ci)==2 and all(number(z,-1,1) for z in ci) and ci[0]<=ci[1])
        ps=[x["p"] for x in a]
        for x,q,q2 in zip(a,adjusted(ps,c),adjusted(ps,cd)):
            require(number(x["q"],x["p"],1) and number(x["q_decisao"],x["p"],1) and near(x["q"],q) and near(x["q_decisao"],q2))
    cols={"cpu-latencia":{"cpu_pct","latencia_ms"},"fila-latencia":{"fila","latencia_ms"},"fila-memoria":{"fila","memoria_mb"},"fila-falha":{"fila","falha"}}
    for a in rows:
        require(set(a)=={"id","n_descoberta","n_confirmacao","estado","motivo","descoberta","confirmacao","deriva"})
        require(type(a["n_descoberta"]) is int and type(a["n_confirmacao"]) is int and [a["n_descoberta"],a["n_confirmacao"]]==block)
        require(isinstance(a["deriva"],dict) and set(a["deriva"])==cols[a["id"]])
        require(all(v is None or type(v) in (int,float) and math.isfinite(v) and v>=0 for v in a["deriva"].values()))
        d,f=a["descoberta"],a["confirmacao"]
        if d["rho"] is None or f["rho"] is None:want=("abster","blocos_insuficientes_ou_constante")
        elif any(v is None or v>2.5 for v in a["deriva"].values()):want=("abster","deriva_marginal_de_bloco")
        elif min(d["rho"],f["rho"])<.45:want=("nao-replicado","efeito_ou_direcao")
        elif max(d["q_decisao"],f["q_decisao"])>.05:want=("nao-replicado","q_acima_do_limite")
        elif min(d["estabilidade"],f["estabilidade"])<.8:want=("abster","sensivel_a_um_bloco")
        else:want=("replicado","criterios_de_replicacao_satisfeitos")
        require((a["estado"],a["motivo"])==want)
    v=r["feedback_macro"]
    if v is not None:
        require(isinstance(v,dict) and set(v)=={"schema","hipotese","origem_fingerprint","versao_emissor","estado","autoexecutado","proveniencia"})
        require(v["schema"]=="mrcf.feedback.blocos.v2" and v["autoexecutado"] is False)
        require(isinstance(v["origem_fingerprint"],str) and bool(P_RE.fullmatch(v["origem_fingerprint"])))
        require(isinstance(v["versao_emissor"],str) and bool(re.fullmatch(r"[A-Za-z0-9.-]{1,32}",v["versao_emissor"])))
        require(v["proveniencia"]=="referência declarada pelo operador; não é assinatura autenticada")
        require(any(a["id"]==v["hipotese"] and a["estado"]==v["estado"] for a in rows))
    return {"estados":{k:sum(a["estado"]==k for a in rows) for k in ("abster","replicado","nao-replicado")},"macro":v is not None,
        "limite":"verifica envelope e aritmética; não autentica origem, independência ou dados brutos"}

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("json",type=Path)
    c=a.parse_args()
    require(c.json.stat().st_size<=64*1024)
    print(json.dumps(verify(json.loads(c.json.read_text("utf8"))),ensure_ascii=False))
