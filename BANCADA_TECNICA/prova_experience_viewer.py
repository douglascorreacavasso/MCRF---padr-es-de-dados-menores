"""Fresh tiny authorial fixture; real loopback HTTP. No historical bundles or calculations."""
import base64, hashlib, http.client, json, pathlib, tempfile, threading, unittest
from mrcf_tecnico import App, root
from cloud_r9.transfer import canonical,sha

def fixture(variant="good"):
    # Four NEW invented records; no prior experiment observations or secrets.
    entries=[{"id":"micro-r3-viewer-fixture-001","split":"train","marker":"PRIVATE-FIXTURE-PATH-DO-NOT-RETURN"},
             {"id":"micro-r3-viewer-fixture-002","split":"holdout"},
             {"id":"micro-r8-viewer-fixture-001","partition":"joint_geometry_holdout"},
             {"id":"micro-r9-viewer-fixture-001","partition":"quadrature_holdout"}]
    calrows=[{"id":"micro-r9-viewer-cal-001","partition":"calibration"}]
    if variant=="duplicate":entries.append(dict(entries[0]))
    if variant=="conflicting":entries.append(dict(entries[0],marker="different"))
    if variant=="cal_collision":calrows[0]["id"]=entries[-1]["id"]
    if variant=="bad_partition":entries[-1]["partition"]="unknown"
    rows=[{"record":r,"digest":sha(canonical(r))} for r in entries]
    if variant=="bad_record_hash":rows[-1]["digest"]="0"*64
    ledger=b"".join(canonical(z)+b"\n" for z in rows)
    frozen={"counts":len(calrows),"calibration_records_sha":sha(canonical(calrows))}
    cal=canonical({"schema":"mrcf.r9-fixed-calibration-manifest/v1","frozen":frozen,"frozen_sha256":sha(canonical(frozen)),
                   "calibration_count":len(calrows),"holdout_count":1,"calibration_records":calrows})
    m={"schema":"mrcf.local-portable-ledger.v7","status":"portable_only_not_installed","native_app_integration":False,
       "ledger_sha256":sha(ledger),"ledger_bytes":len(ledger),"records":len(entries),
       "id_digest_map_sha256":sha(canonical({z["record"]["id"]:z["digest"] for z in rows})),
       "train":1,"holdout":3,"holdout_partitions":{"holdout":1,"joint_geometry_holdout":1,"quadrature_holdout":1},
       "r9_calibration_separate":1,"calibration_sha256":sha(cal),
       "transactions":[{"round":r,"count":n,"source_sha256":c*64,"source":"PRIVATE-FIXTURE-PATH-DO-NOT-RETURN"}
                       for r,n,c in [("r3",2,"a"),("r8",1,"b"),("r9",1,"c")]]}
    manifest=canonical(m)
    blob={k+"_b64":base64.b64encode(v).decode() for k,v in (("manifest",manifest),("ledger",ledger),("calibration",cal))}
    return blob,sha(manifest),[manifest,ledger,cal]
STATUS={"r3":"misto","r8":"reprovado","r9":"reprovado"}
class NativeViewer(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=root(str(pathlib.Path(self.tmp.name)/'profile'))
        self.fixtures={v:fixture(v) for v in ("good","duplicate","conflicting","cal_collision","bad_partition","bad_record_hash")}
        self.app=App(self.p,0,experience_pins={v[1]:STATUS for v in self.fixtures.values()})
        self.thread=threading.Thread(target=self.app.serve_forever,daemon=True);self.thread.start()
        self.origin=f"http://127.0.0.1:{self.app.server_port}"
        self.before={f.name:sha(f.read_bytes()) for f in self.p.iterdir() if f.is_file()}
    def tearDown(self):
        self.app.shutdown();self.app.server_close();self.thread.join(timeout=2)
        after={f.name:sha(f.read_bytes()) for f in self.p.iterdir() if f.is_file()}
        self.assertEqual(self.before,after,"local fixture DB/profile must be unchanged")
        self.tmp.cleanup()
    def request(self,path,body=None,headers=None,raw=None):
        c=http.client.HTTPConnection("127.0.0.1",self.app.server_port,timeout=5)
        h={"Origin":self.origin,"X-MRCF-Tecnico":"v1","Content-Type":"application/json"}
        if headers is not None:
            for k,v in headers.items():
                if v is None:h.pop(k,None)
                else:h[k]=v
        method="GET" if body is None and raw is None else "POST"
        try:
            c.request(method,path,body=raw if raw is not None else None if body is None else canonical(body),headers=h)
            r=c.getresponse();return r.status,r.read(),dict(r.getheaders())
        finally:c.close()
    def attach(self,variant="good"):
        return self.request("/api/experiencias/vincular",self.fixtures[variant][0])
    def status(self):return json.loads(self.request("/api/experiencias")[1])
    def test_actual_ui_endpoints(self):
        for url in ("/","/blocos"):
            s,b,h=self.request(url);self.assertEqual(s,200);self.assertIn(b'/experiencias',b)
        s,b,h=self.request("/experiencias");self.assertEqual(s,200);self.assertIn(b'Vincular somente leitura',b)
        self.assertIn(b'/api/experiencias/vincular',b);self.assertIn(b'.textContent',b);self.assertNotIn(b'innerHTML',b)
        self.assertIn("connect-src 'self'",h['Content-Security-Policy'])
    def test_attach_summary_detach_and_repeat(self):
        self.assertFalse(self.status()['attached'])
        code,b,_=self.attach();self.assertEqual(code,200);s=json.loads(b)
        self.assertEqual((s['records'],s['train'],s['holdout'],s['calibration_separate']),(4,1,3,1))
        self.assertFalse(s['training']);self.assertFalse(s['database_imported']);self.assertFalse(s['operational_promotion'])
        self.assertEqual([r['outcome'] for r in s['rounds']],['misto','reprovado','reprovado'])
        self.assertNotIn(b'PRIVATE-FIXTURE',b);self.assertNotIn(b'viewer-fixture',b)
        self.assertEqual(self.status(),s);self.assertEqual(json.loads(self.attach()[1]),s)
        code,b,_=self.request('/api/experiencias/desvincular',{});self.assertEqual(code,200);self.assertFalse(json.loads(b)['attached'])
        self.assertFalse(self.status()['attached'])
    def test_invalid_manifest_and_corruption_preserve_link(self):
        self.assertEqual(self.attach()[0],200);before=self.status()
        body=dict(self.fixtures['good'][0]);body['manifest_b64']=base64.b64encode(b'{}').decode()
        self.assertEqual(self.request('/api/experiencias/vincular',body)[0],422)
        body=dict(self.fixtures['good'][0]);body['ledger_b64']=base64.b64encode(b'bad').decode()
        self.assertEqual(self.request('/api/experiencias/vincular',body)[0],422)
        body=dict(self.fixtures['good'][0]);body['calibration_b64']=base64.b64encode(b'bad').decode()
        self.assertEqual(self.request('/api/experiencias/vincular',body)[0],422)
        self.assertEqual(self.status(),before)
    def test_immutable_ids_missing_partition_and_cal_collision(self):
        self.assertEqual(self.attach()[0],200);before=self.status()
        for v in ('duplicate','conflicting','cal_collision','bad_partition','bad_record_hash'):
            self.assertEqual(self.attach(v)[0],422,v)
            self.assertEqual(self.status(),before)
    def test_origin_token_and_arbitrary_path(self):
        for hdr in ({"Origin":"https://invalid.example"},{"Origin":None},{"X-MRCF-Tecnico":None},{"Host":"invalid.example"}):
            self.assertEqual(self.request('/api/experiencias/vincular',self.fixtures['good'][0],hdr)[0],403)
        self.assertEqual(self.request('/api/experiencias/vincular',{"path":"C:/not-read"})[0],422)
        self.assertEqual(self.request('/api/experiencias/vincular',raw=b'{"manifest_b64":"x","manifest_b64":"y"}')[0],422)
        self.assertEqual(self.request('/api/experiencias/vincular',raw=b'{"n":NaN}')[0],422)
        self.assertEqual(self.request('/api/experiencias/vincular',self.fixtures['good'][0],{"Content-Type":"text/plain"})[0],422)
        self.assertFalse(self.status()['attached'])
    def test_size_bound_and_detach_contract(self):
        self.assertEqual(self.attach()[0],200);before=self.status()
        self.assertEqual(self.request('/api/experiencias/vincular',raw=b'{}',headers={"Content-Length":str(12*1024*1024+1)})[0],422)
        self.assertEqual(self.request('/api/experiencias/vincular',{"manifest_b64":"!","ledger_b64":"","calibration_b64":""})[0],422)
        self.assertEqual(self.request('/api/experiencias/desvincular',{"path":"must-not-use"})[0],422)
        self.assertEqual(self.status(),before)
    def test_existing_state_no_training(self):
        code,b,_=self.request('/api/estado');self.assertEqual(code,200);s=json.loads(b)
        self.assertEqual(s['relatorios'],0);self.assertFalse(s['aprendizado_neural'])
        self.assertEqual(self.attach()[0],200)
        self.assertEqual(json.loads(self.request('/api/estado')[1]),s)
if __name__=='__main__':unittest.main(verbosity=2)
