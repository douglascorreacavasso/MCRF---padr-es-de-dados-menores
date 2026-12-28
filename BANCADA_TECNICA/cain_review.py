"""Optional bounded CAIN review planner, isolated per MRCF profile.

No input rows, labels, raw measures, weights or host reports are sent to CAIN.
The CAIN R24 symbolic planner proposes prospective experimental protocols only; it cannot change a test.
"""
from collections import OrderedDict
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import threading

ENGINE = Path(__file__).with_name("cain24")
VER = "24.0.1"
HEX = re.compile(r"[0-9a-f]{64}\Z")
LIMIT = 64

def canonical(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
def digest(x):
    return hashlib.sha256(canonical(x).encode("utf-8")).hexdigest()
def _sizes(old):
    # Three larger sample budgets where possible; at ceiling, counterfactual
    # sensitivity designs with distinct budgets, not claims of more power.
    return sorted([n for n in (6,8,12,16,20,24,28,32) if n!=old],
                  key=lambda n:(n<old,abs(n-old)))[:3]
def fixed_actions(dn,cn,correction,include):
    def a(id,role,requires,assign):
        return dict(id=id,role=role,requires=requires,delta=[],assign=assign)
    checks=[a("check_units","units",[],[[0,1]]),
      a("check_correction","correction",[],[[1,1]]),
      a("check_stability","stability",[],[[2,1]]),
      a("check_holdout","holdout",[],[[3,1]])]
    required=[[i,1,1] for i in range(4)]
    choose=[]
    choose.extend(a("discovery_"+str(n),"discovery_"+str(n),required+[[4,0,0]],[[4,n]]) for n in _sizes(dn))
    choose.extend(a("confirmation_"+str(n),"confirmation_"+str(n),required+[[5,0,0]],[[5,n]]) for n in _sizes(cn))
    choose.extend(a("correct_"+name.lower(),"correct_"+name.lower(),required+[[6,0,0]],[[6,i]]) for i,name in enumerate(("BY","Holm"),1))
    return checks+choose+[a("fresh_independent_study","fresh_independent_study",required+[[4,6,32],[5,6,32],[6,1,2]],[[7,1]])]
def make_request(report):
    if report.get("schema")!="mrcf.resultado.blocos.v2" or not HEX.fullmatch(report["event_id"]):
        raise ValueError("Somente resultado nativo por blocos.")
    dn=report["achados"][0]["n_descoberta"];cn=report["achados"][0]["n_confirmacao"]
    correction=report["correcao_decisao"]
    states=[a.get("estado") for a in report["achados"]]
    domain="mrcf-benchmark-review-abster" if "abster" in states else "mrcf-benchmark-review"
    return dict(version=3,id="mrcf-review",goal="plan",
       context=dict(domain=domain,initial=[0]*8,limits=[1,1,1,1,32,32,2,1],
          target=[[i,1,1] for i in range(4)]+[[4,6,32],[5,6,32],[6,1,2],[7,1,1]],
          actions=fixed_actions(dn,cn,correction,"abster" in states),horizon=8),
       constraints=dict(budget=900,alternatives=3))
def protocol(a):
    d,c,cor=a["state"][4:7]
    if not (6<=d<=32 and 6<=c<=32 and cor in (1,2)):raise ValueError("Protocolo inválido.")
    return dict(n_descoberta=d,n_confirmacao=c,correcao=("BY","Holm")[cor-1],
        dados_novos_independentes=True,autoridade="MRCF; nenhuma confirmação até novo experimento")
def replay(q,a):
    if not isinstance(a,dict):return False
    c=q["context"];s=c["initial"][:]
    path=a.get("path");actions={x["id"]:x for x in c["actions"]}
    if not isinstance(path,list) or len(path)>c["horizon"] or len(set(path))!=len(path):return False
    roles=[]
    for id in path:
        x=actions.get(id)
        if not x or not all(lo<=s[i]<=hi for i,lo,hi in x["requires"]):return False
        before=s[:]
        for i,v in x["delta"]:s[i]+=v
        for i,v in x["assign"]:s[i]=v
        if before==s or not all(0<=v<=c["limits"][i] for i,v in enumerate(s)):return False
        roles.append(x["role"])
    return s==a.get("state") and roles==a.get("roles") and len(path)==a.get("cost") and all(lo<=s[i]<=hi for i,lo,hi in c["target"])
def invoke(q):
    node=shutil.which("node")
    if not node:return None
    try:
        p=subprocess.run([node,str(ENGINE/"bridge-r24.cjs")],
          input=canonical({"action":"request","request":q,"memory":{}}),text=True,encoding="utf-8",
          capture_output=True,timeout=8,check=True,
          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        o=json.loads(p.stdout)
        r=o["result"]
        if not o["ok"] or r["version"]!=3 or r["id"]!=q["id"] or type(r["used"]) is not int or not 0<=r["used"]<=q["constraints"]["budget"]:return None
        alts=r["alternatives"]
        if not isinstance(alts,list) or not 1<=len(alts)<=q["constraints"]["alternatives"] or not all(replay(q,a) for a in alts):return None
        return r
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
        return None
def origin(q):
    return "review-abstention" if q["context"]["domain"].endswith("-abster") else "review-evidence"
def graph_run(payload):
    node=shutil.which("node")
    if not node:raise ValueError("Motor de experiência CAIN indisponível.")
    try:
        p=subprocess.run([node,str(ENGINE/"mrcf-graph.cjs")],input=canonical(payload),text=True,encoding="utf-8",
              capture_output=True,timeout=8,check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        r=json.loads(p.stdout)
        if not isinstance(r.get("stats"),dict) or not isinstance(r.get("rank"),list):raise ValueError("Resposta inválida.")
        return r
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
        raise ValueError("Experiência CAIN indisponível; nenhum peso alterado.") from None
def get_graph(c):
    if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='graph'").fetchone():return None
    row=c.execute("SELECT snapshot FROM graph WHERE id=1").fetchone()
    return row[0] if row else None
def block_fingerprints(d):
    # Exact content digest independent of opaque block ID or row ordering.
    # Does not claim statistical independence and never stores raw rows.
    from blocos_tecnicos import COLUMNS
    out=[]
    for lot in ("descoberta","confirmacao"):
        for b in d[lot]:
            rr=sorted(tuple(float(x[k]) for k in COLUMNS) for x in b["linhas"])
            out.append(digest(rr))
    return sorted(out)
def source_context(r,d):
    a=r["achados"]
    return {"nD":a[0]["n_descoberta"],"nC":a[0]["n_confirmacao"],"cor":r["correcao_decisao"],
            "abst":sum(x["estado"]=="abster" for x in a)/len(a),"rep":sum(x["estado"]=="replicado" for x in a)/len(a),
            "fingerprints":block_fingerprints(d)}
def neural_features(old,proto):
    return [old["nD"]/32,old["nC"]/32,proto["n_descoberta"]/32,proto["n_confirmacao"]/32,
            int(proto["correcao"]=="BY"),old["abst"],old["rep"],int(old["cor"]=="BY")]
def neural_bridge(observations,saved):
    node=shutil.which("node")
    if not node:raise ValueError("Neural CAIN indisponível; evidência preservada.")
    try:
      p=subprocess.run([node,str(ENGINE/"mrcf-neural.cjs")],input=json.dumps({"observations":observations,"saved":saved},ensure_ascii=False,separators=(",",":"),allow_nan=False),
         encoding="utf8",text=True,capture_output=True,timeout=15,check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
      o=json.loads(p.stdout)
      if not isinstance(o.get("snapshot"),dict):raise ValueError("Resposta neural inválida.")
      return o
    except (OSError,ValueError,subprocess.SubprocessError):raise ValueError("Evidência registrada, rede em abstenção.") from None
class Review:
    def __init__(self, profile):
        self.profile=profile
        self.reports=OrderedDict()
        self.sources=OrderedDict()
        self.proposals=OrderedDict()
        self.lock=threading.RLock()
    def remember(self,r,d):
        q=make_request(r)
        with self.lock:
            self.reports[r["event_id"]]=q
            self.sources[r["event_id"]]=source_context(r,d)
            while len(self.reports)>LIMIT:
                key,_=self.reports.popitem(last=False);self.sources.pop(key,None)
    def propose(self,event):
        if not isinstance(event,str) or not HEX.fullmatch(event):raise ValueError("ID inválido.")
        with self.lock:
            q=self.reports.get(event)
            if q is None:raise ValueError("Calcule um relatório de blocos nesta sessão primeiro.")
        r=invoke(q)
        if r is None:
            return dict(status="fallback",engine=VER,alternatives=[],note="CAIN indisponível ou sem proposta verificada. Resultado estatístico preservado.")
        with self.lock:
            out=dict(status="proposed",engine=VER,report=event,route=r.get("route"),used=r["used"],
                alternatives=[dict(id=a["id"],path=a["path"],protocol=protocol(a),receipt=digest({"report":event,"request":q,"alternative":a})) for a in r["alternatives"]],
                note="Novos desenhos prospectivos: outros tamanhos de amostra e correção pré-declarada. Exigem dados independentes novos. Sem promessa de ganho.")
            db=self.profile/"cain24-mrcf-experiencia.sqlite"
            if db.exists() and not db.is_symlink():
                try:
                    with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as c: graph=get_graph(c)
                    ranks=graph_run(dict(mode="rank",origin=origin(q),graph=graph))["rank"]
                    order={x["acao"]:i for i,x in enumerate(ranks) if x["acertos"]>0}
                    out["alternatives"].sort(key=lambda a:order.get(">".join(a["path"]),len(ranks)))
                    out["experience"]={"ranked":len(order),"scope":"preferência consultiva, sem alterar validade"}
                except (ValueError,sqlite3.Error):pass
            try:
                if db.is_symlink():raise ValueError("Perfil CAIN inesperado.")
                with closing(sqlite3.connect(db)) as c,c:
                    c.execute("CREATE TABLE IF NOT EXISTS proposals(receipt TEXT PRIMARY KEY,proposal TEXT NOT NULL)")
                    for a in out["alternatives"]:
                        proposal=dict(report=event,request=q,alternative=a,source=self.sources[event])
                        c.execute("INSERT OR IGNORE INTO proposals VALUES(?,?)",(a["receipt"],canonical(proposal)))
                        self.proposals[a["receipt"]]=proposal
            except (ValueError,sqlite3.Error,OSError):
                return dict(status="fallback",engine=VER,alternatives=[],note="Histórico CAIN não disponível; resultado MRCF permanece intacto.")
            while len(self.proposals)>LIMIT:self.proposals.popitem(last=False)
        return out
    def validate_protocol(self,selection,r,d):
        # Explicit authorization only; native analysis already completed unchanged.
        if not isinstance(selection,dict) or set(selection)!={"receipt","independent"} or selection["independent"] is not True or not isinstance(selection["receipt"],str) or not HEX.fullmatch(selection["receipt"]):
            raise ValueError("Confirme dados novos e independentes para observar o protocolo.")
        db=self.profile/"cain24-mrcf-experiencia.sqlite"
        if not db.exists() or db.is_symlink():raise ValueError("Proposta CAIN local não localizada.")
        with self.lock,closing(sqlite3.connect(db)) as c,c:
            row=c.execute("SELECT proposal FROM proposals WHERE receipt=?",(selection["receipt"],)).fetchone()
            if not row:raise ValueError("Recibo de proposta inexistente.")
            p=json.loads(row[0]);old=p.get("source");a=p["alternative"];proto=a["protocol"]
            if not old or p["report"]==r["event_id"]:raise ValueError("Protocolo antigo ou mesmo relatório: recalcular dados novos.")
            h=r["achados"]
            if (h[0]["n_descoberta"],h[0]["n_confirmacao"],r["correcao_decisao"])!=(proto["n_descoberta"],proto["n_confirmacao"],proto["correcao"]):
                raise ValueError("Os novos lotes precisam corresponder exatamente ao protocolo escolhido.")
            if d["correcao"]!=proto["correcao"]:raise ValueError("Correção deve ser pré-declarada, sem ajuste após observar dados.")
            fps=block_fingerprints(d)
            if len(set(fps))!=len(fps) or set(fps)&set(old["fingerprints"]):raise ValueError("Reutilização exata de bloco detectada.")
            c.execute("CREATE TABLE IF NOT EXISTS neural_evidence(event TEXT PRIMARY KEY,receipt TEXT NOT NULL UNIQUE,proof TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS neural_snapshot(id INTEGER PRIMARY KEY CHECK(id=1),snapshot TEXT NOT NULL)")
            seen=set();obs=[];cycle=1
            for ev,rec,raw in c.execute("SELECT event,receipt,proof FROM neural_evidence ORDER BY rowid"):
                prev=json.loads(raw)
                if digest(prev)!=rec or prev["event"]!=ev:raise ValueError("Integridade neural divergente.")
                seen.update(prev["fingerprints"])
                obs.append({"receipt":rec,"x":neural_features(prev["origin"],prev["protocol"]),"y":int("abster" not in prev["states"]),"cycle":prev["cycle"]})
                cycle=max(cycle,prev["cycle"]+1)
            if set(fps)&seen:raise ValueError("Lotes já usados em outra evidência neural; não duplicados.")
            states=[x["estado"] for x in h]
            if len(states)!=4 or any(x not in ("replicado","nao-replicado","abster") for x in states):raise ValueError("Resultado técnico incompleto.")
            proof={"event":r["event_id"],"proposal":selection["receipt"],"origin":old,"protocol":proto,"states":states,"fingerprints":fps,"cycle":cycle}
            rec=digest(proof)
            if len(obs)>=1000:raise ValueError("Arquivo neural cheio: preservar antes de prosseguir.")
            c.execute("INSERT INTO neural_evidence VALUES(?,?,?)",(r["event_id"],rec,canonical(proof)))
            obs.append({"receipt":rec,"x":neural_features(old,proto),"y":int("abster" not in states),"cycle":cycle})
            saved=c.execute("SELECT snapshot FROM neural_snapshot WHERE id=1").fetchone()
            try:
                n=neural_bridge(obs,json.loads(saved[0]) if saved else None)
                c.execute("INSERT OR REPLACE INTO neural_snapshot VALUES(1,?)",(json.dumps(n.pop("snapshot"),ensure_ascii=False,separators=(",",":"),allow_nan=False),))
            except ValueError:
                n={"status":"abstain_engine","count":len(obs),"score_use":"disabled"}
            return {"status":"recorded","observation":rec,"label_evaluable":int("abster" not in states),"neural":n,"scope":"estimabilidade do protocolo; não hipótese verdadeira nem previsão"}
    def feedback(self,receipt,ok):
        if not isinstance(receipt,str) or not HEX.fullmatch(receipt) or type(ok) is not bool:raise ValueError("Feedback inválido.")
        with self.lock:
            p=self.proposals.get(receipt)
            if p is None:raise ValueError("Proposta fora da sessão ou inexistente.")
            db=self.profile/"cain24-mrcf-experiencia.sqlite"
            if db.is_symlink():raise ValueError("Perfil CAIN inesperado.")
            with closing(sqlite3.connect(db)) as c,c:
                c.execute("CREATE TABLE IF NOT EXISTS feedback(receipt TEXT PRIMARY KEY, verdict INTEGER NOT NULL, proposal TEXT NOT NULL)")
                row=c.execute("SELECT verdict FROM feedback WHERE receipt=?",(receipt,)).fetchone()
                if row is not None and row[0]!=int(ok):raise ValueError("Feedback já registrado com outra decisão.")
                if row is None:
                    g=graph_run(dict(mode="feedback",origin=origin(p["request"]),graph=get_graph(c),signature=">".join(p["alternative"]["path"]),receipt=receipt,ok=ok))
                    if not isinstance(g["graph"],str):raise ValueError("Grafo não persistiu.")
                    c.execute("CREATE TABLE IF NOT EXISTS graph(id INTEGER PRIMARY KEY CHECK(id=1),snapshot TEXT NOT NULL)")
                    c.execute("INSERT OR REPLACE INTO graph VALUES(1,?)",(g["graph"],))
                    c.execute("INSERT INTO feedback VALUES (?,?,?)",(receipt,int(ok),canonical(p)))
                total=c.execute("SELECT count(*) FROM feedback").fetchone()[0]
            return dict(status="recorded",total=total,graph_feedback=True,learned_neural_weights=False)


