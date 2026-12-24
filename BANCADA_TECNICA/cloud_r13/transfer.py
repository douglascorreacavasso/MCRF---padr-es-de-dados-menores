"""Portable synthetic experience bundles: strict verification, dry-run by default, incremental append.
No program/model weights or raw data are imported. Explicit apply and rollback use a separate ledger."""
import argparse, hashlib, json, os, pathlib, re, tempfile, zipfile
NAMES={"summary.json","experience.jsonl","calibration.json","PREREG.md","README.md","transfer.py"}
MAX_BYTES=16*1024*1024
SCHEMA="mrcf.portable-synthetic-experience/v1"
ID=re.compile(r"^(micro|macro)-r(?:3|4b|5|6|7|8|9|10|11|12|13)-[a-z0-9_-]{3,100}$")
def canonical(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def strict_load(data):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    return json.loads(data,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite")))
def read_records(data):
    if len(data)>MAX_BYTES:raise ValueError("ledger too large")
    out={}
    for line in data.splitlines():
        z=strict_load(line)
        if not isinstance(z,dict) or set(z)!={"record","digest"}:raise ValueError("invalid record envelope")
        r=z["record"]
        if not isinstance(r,dict) or not ID.fullmatch(r.get("id","")) or z["digest"]!=sha(canonical(r)):raise ValueError("invalid id/digest")
        if r["id"] in out:raise ValueError("duplicate case")
        out[r["id"]]=z
    return out
def package(folder,path):
    folder=pathlib.Path(folder)
    blobs={n:(folder/n).read_bytes() for n in NAMES}
    rec=read_records(blobs["experience.jsonl"])
    _=strict_load(blobs["summary.json"]);_=strict_load(blobs["calibration.json"])
    manifest={"schema":SCHEMA,"scope":"synthetic-technical-civil","case_count":len(rec),"files":{n:{"bytes":len(b),"sha256":sha(b)} for n,b in blobs.items()}}
    with zipfile.ZipFile(path,"x",zipfile.ZIP_DEFLATED) as f:
        for n,b in sorted(blobs.items()):f.writestr(n,b)
        f.writestr("manifest.json",canonical(manifest))
    return manifest
def load_bundle(path):
    with zipfile.ZipFile(path) as f:
        infos=f.infolist();expected=NAMES|{"manifest.json"}
        if len(infos)!=len(expected) or set(x.filename for x in infos)!=expected or any(x.file_size>MAX_BYTES for x in infos):raise ValueError("unexpected bundle paths/size")
        m=strict_load(f.read("manifest.json"))
        if set(m)!={"schema","scope","case_count","files"} or m["schema"]!=SCHEMA or m["scope"]!="synthetic-technical-civil" or set(m["files"])!=NAMES:raise ValueError("invalid manifest")
        for n,meta in m["files"].items():
            b=f.read(n)
            if meta!={"bytes":len(b),"sha256":sha(b)}:raise ValueError("hash mismatch")
        rec=read_records(f.read("experience.jsonl"))
        if len(rec)!=m["case_count"]:raise ValueError("count mismatch")
    return m,rec
def atomic_new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".mrcf-")
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def merge(bundle,ledger,apply=False):
    m,new=load_bundle(bundle);ledger=pathlib.Path(ledger)
    before=ledger.read_bytes() if ledger.exists() else b""
    old=read_records(before)
    dup=0
    for k,z in new.items():
        if k in old:
            if old[k]!=z:raise ValueError("conflicting case "+k)
            dup+=1
    added=sorted(set(new)-set(old));after=before
    if added:after=before+(b"" if not before or before.endswith(b"\n") else b"\n")+b"".join(canonical(new[k])+b"\n" for k in added)
    receipt={"schema":"mrcf-transfer-receipt/v1","bundle_sha256":sha(pathlib.Path(bundle).read_bytes()),"before":sha(before),"after":sha(after),"existing":len(old),"added":len(added),"duplicates":dup,"apply":apply}
    if apply and added:
        backup=ledger.with_suffix(ledger.suffix+".rollback-"+receipt["before"][:12])
        journal=ledger.with_suffix(ledger.suffix+".transaction-"+receipt["after"][:12]+".json")
        if backup.exists() or journal.exists():raise ValueError("existing transaction; refuse overwrite")
        ledger.parent.mkdir(parents=True,exist_ok=True)
        with backup.open("xb") as f:f.write(before)
        receipt["backup"]=backup.name
        with journal.open("xb") as f:f.write(canonical(receipt))
        if (ledger.read_bytes() if ledger.exists() else b"")!=before:raise ValueError("concurrent change")
        atomic_new(ledger,after)
        if ledger.read_bytes()!=after:raise RuntimeError("read-back mismatch")
    return receipt
def rollback(ledger,receipt_file):
    ledger=pathlib.Path(ledger);r=strict_load(pathlib.Path(receipt_file).read_bytes())
    if r.get("schema")!="mrcf-transfer-receipt/v1" or not r.get("apply") or not ledger.is_file():raise ValueError("invalid rollback")
    expected=ledger.with_suffix(ledger.suffix+".rollback-"+r["before"][:12])
    if expected.name!=r.get("backup"):raise ValueError("invalid backup path")
    before=expected.read_bytes();current=ledger.read_bytes()
    if sha(before)!=r["before"] or sha(current)!=r["after"]:raise ValueError("rollback hash conflict; nothing written")
    atomic_new(ledger,before)
    return {"restored":sha(ledger.read_bytes())==r["before"],"sha256":r["before"]}
if __name__=="__main__":
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("package");a.add_argument("folder");a.add_argument("bundle")
    a=sub.add_parser("import");a.add_argument("bundle");a.add_argument("ledger");a.add_argument("--apply",action="store_true")
    a=sub.add_parser("rollback");a.add_argument("ledger");a.add_argument("receipt")
    q=p.parse_args()
    if q.cmd=="package":r=package(q.folder,q.bundle)
    elif q.cmd=="import":r=merge(q.bundle,q.ledger,q.apply)
    else:r=rollback(q.ledger,q.receipt)
    print(json.dumps(r,indent=2))
