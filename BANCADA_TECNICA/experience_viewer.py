"""Read-only, session-bound view of expressly authorized portable evidence.

Never invokes a benchmark, transfer.merge, graph writer, or file path from a
request. The installed Store is independent. No raw rows survive validation.
"""
import base64
import binascii
from collections import Counter
import threading
from cloud_r9.transfer import read_records, strict_load, canonical, sha, ID

MAX_MANIFEST=128*1024
MAX_LEDGER=6*1024*1024
MAX_CAL=2*1024*1024
MAX_RAW=8*1024*1024
MAX_BODY_EXPERIENCE=12*1024*1024
TRUSTED={
    "a484da09126653b928ffaaee61583e1e25c858454575e5fe2af093f274967887":{
        "r3":"misto: micro passou, híbrido reprovado",
        "r4b":"reprovado","r5":"aprovado sintético limitado","r6":"reprovado",
        "r7":"aprovado sintético limitado","r8":"reprovado","r9":"reprovado"},
}
HOLDOUT={"holdout","generalization_holdout","geometry_holdout","joint_geometry_holdout","quadrature_holdout"}

def is_sha(s):
    return isinstance(s,str) and len(s)==64 and all(c in "0123456789abcdef" for c in s)

def decode_b64(v,limit):
    if not isinstance(v,str) or len(v)>4*((limit+2)//3):raise ValueError("limite")
    try:b=base64.b64decode(v,validate=True)
    except (ValueError,binascii.Error) as e:raise ValueError("base64") from e
    if len(b)>limit:raise ValueError("limite")
    return b

class Attachment:
    def __init__(self,pins=None):
        self._pins=TRUSTED if pins is None else pins # injectable only by trusted application/tests, not an HTTP parameter.
        self._lock=threading.Lock()
        self._summary=None
    def status(self):
        with self._lock:
            return self._summary or {"schema":"mrcf.experience-view/v1","attached":False,"mode":"read_only",
                                     "training":False,"recomputed":False}
    def detach(self):
        with self._lock:self._summary=None
        return self.status()
    def attach(self,body):
        if not isinstance(body,dict) or set(body)!={"manifest_b64","ledger_b64","calibration_b64"}:
            raise ValueError("contrato")
        mb=decode_b64(body["manifest_b64"],MAX_MANIFEST)
        pin=sha(mb)
        if pin not in self._pins:raise ValueError("manifesto não autorizado")
        lb=decode_b64(body["ledger_b64"],MAX_LEDGER);cb=decode_b64(body["calibration_b64"],MAX_CAL)
        if len(mb)+len(lb)+len(cb)>MAX_RAW:raise ValueError("limite")
        m=strict_load(mb)
        if (not isinstance(m,dict) or m.get("schema")!="mrcf.local-portable-ledger.v7" or
            m.get("status")!="portable_only_not_installed" or m.get("native_app_integration") is not False or
            m.get("ledger_sha256")!=sha(lb) or m.get("ledger_bytes")!=len(lb) or
            m.get("calibration_sha256")!=sha(cb)):raise ValueError("manifesto e hash")
        # Existing portable implementation, no alternate record digest.
        records=read_records(lb)
        hashes={k:r["digest"] for k,r in records.items()}
        if m.get("records")!=len(records) or m.get("id_digest_map_sha256")!=sha(canonical(hashes)):
            raise ValueError("contagem e identidade")
        parts=Counter();by_round=Counter()
        for k,z in records.items():
            r=z["record"];p=r.get("partition") or r.get("split")
            if p!="train" and p not in HOLDOUT:raise ValueError("partição")
            parts[p]+=1;by_round[k.split("-")[1]]+=1
        training=parts.pop("train",0);holdout=sum(parts.values())
        if training!=m.get("train") or holdout!=m.get("holdout") or dict(parts)!=m.get("holdout_partitions"):
            raise ValueError("partições não conferem")
        statuses=self._pins[pin]
        rounds=[]
        if not isinstance(m.get("transactions"),list):raise ValueError("transações")
        seen=set()
        for t in m["transactions"]:
            rd=t.get("round");digest=t.get("source_sha256")
            if rd in seen or rd not in statuses or by_round[rd]!=t.get("count") or not is_sha(digest):
                raise ValueError("proveniência")
            seen.add(rd);rounds.append({"round":rd,"count":by_round[rd],"source_sha256":digest,"outcome":statuses[rd]})
        if set(by_round)!=seen or set(statuses)!=seen:raise ValueError("origem incompleta")
        cal=strict_load(cb)
        if not isinstance(cal,dict) or cal.get("schema")!="mrcf.r9-fixed-calibration-manifest/v1":raise ValueError("calibração")
        frozen=cal.get("frozen");calrows=cal.get("calibration_records")
        if (not isinstance(frozen,dict) or not isinstance(calrows,list) or
            cal.get("frozen_sha256")!=sha(canonical(frozen)) or
            frozen.get("calibration_records_sha")!=sha(canonical(calrows)) or
            len(calrows)!=m.get("r9_calibration_separate") or cal.get("calibration_count")!=len(calrows) or
            cal.get("holdout_count")!=by_round.get("r9") or frozen.get("counts")!=len(calrows)):
            raise ValueError("calibração não confere")
        calids=set()
        for r in calrows:
            if not isinstance(r,dict):raise ValueError("calibração")
            i=r.get("id")
            if (not isinstance(i,str) or not ID.fullmatch(i) or not i.startswith("micro-r9-") or
                r.get("partition")!="calibration" or i in calids or i in records):raise ValueError("calibração duplicada")
            calids.add(i)
        summary={"schema":"mrcf.experience-view/v1","attached":True,"mode":"read_only",
                 "manifest_sha256":pin,"records":len(records),"train":training,"holdout":holdout,
                 "holdout_partitions":dict(parts),"calibration_separate":len(calids),"rounds":rounds,
                 "training":False,"recomputed":False,"database_imported":False,"operational_promotion":False}
        # Assign only after every check. A failed attempt preserves the earlier link.
        with self._lock:self._summary=summary
        return summary
