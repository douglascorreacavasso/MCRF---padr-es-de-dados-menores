"""Uses only synthetic local fixtures; no local user data, no workers, no production."""
import subprocess, ast, contextlib, hashlib, importlib.util, json, os, pathlib, shutil, sqlite3, sys, tempfile, threading, time, types
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.request import urlopen,Request
from urllib.error import HTTPError
import numpy as np
from playwright.sync_api import sync_playwright
BASE=pathlib.Path(__file__).resolve().parents[1]
CHECKS=[]
def ck(name,cond):
 assert cond,name
 CHECKS.append(name)
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def req(port,path,data=None,headers=None):
 h={'Content-Type':'application/json',**(headers or {})}
 try:
  with urlopen(Request(f'http://127.0.0.1:{port}'+path,data=None if data is None else json.dumps(data).encode(),headers=h),timeout=12) as x:return x.status,json.loads(x.read())
 except HTTPError as e:return e.code,json.loads(e.read())
@contextlib.contextmanager
def serve(handler):
 server=ThreadingHTTPServer(('127.0.0.1',0),handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 try:yield server.server_port
 finally:server.shutdown();server.server_close();thread.join()
def stub(name,**attrs):
 m=types.ModuleType(name);m.__dict__.update(attrs);sys.modules[name]=m;return m
def manifest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='mrc-native-fixture-',dir=BASE/'testes') as tmp:
 p=pathlib.Path(tmp);r=p/'camp-a';r.mkdir();mf=r/'fontes.csv';mf.write_text('source,sha\nfixture,0\n')
 for n in ('MRC','MRCF'):(r/n).mkdir()
 def write(engine,i,shape=(2,4),dtype='<u2'):
  f=r/engine/f'{i:04d}.npy';np.save(f,np.zeros(shape,dtype=dtype));return f
 f=write('MRC',0);write('MRCF',0)
 cfg={"schema":"campanha-observada/1","campaigns":[{"id":"Fixture-A","directory":str(r),"manifest_sha256":manifest(mf),"engines":{n:{"lots":3,"evaluations_per_lot":2,"shape":[2,4],"descr":"<u2","file_size":f.stat().st_size} for n in ("MRC","MRCF")}}]}
 d=p/'descriptor.json';d.write_text(json.dumps(cfg));o=load('campaign_observer',BASE/'PROGRAMA_V1/campaign_observer.py')
 clock=[time.time()];ob=o.Observer(d,ttl=0,clock=lambda:clock[0]);row=lambda e='MRC':ob.status(e)['rows'][0]
 ck('disabled-by-default',o.Observer(None).status('MRC')['configured'] is False)
 ck('per-engine count and schema',row()['accepted_lots']==1 and row('MRCF')['accepted_lots']==1)
 ck('snapshot no inferred process',row()['status']=='recent_checkpoint' and not ob.status('MRC')['control_available'])
 before=row()['fingerprint']; ck('refresh-idempotent',row()['fingerprint']==before and row()['accepted_evaluations']==2)
 # Temp files are ignored: only atomically published canonical .npy files count.
 (r/'MRC'/'0001.tmp').write_bytes(b'partial'); ck('temp-not-counted',row()['accepted_lots']==1)
 write('MRC',1);ck('real-forward-change',row()['progress_observed']);ck('same-count-not-new-progress',not row()['progress_observed'])
 # Independent status of the other engine.
 ck('engine-isolation',row('MRCF')['accepted_lots']==1)
 (r/'PAUSA').write_bytes(b'');ck('pause-is-request-not-proof',row()['status']=='pause_requested')
 (r/'PAUSA').unlink();clock[0]+=500;ck('stale-progress',row()['status']=='no_recent_progress')
 # Bad ids, wrong dtype, truncation, symlink and wrong shape all rejected.
 (r/'MRC'/'0003.npy').write_bytes(f.read_bytes());ck('out-of-range-hold',row()['status']=='checkpoint_conflict');(r/'MRC'/'0003.npy').unlink()
 write('MRC',2,dtype='<i2');ck('wrong-dtype',row()['rejected_files']==1);(r/'MRC'/'0002.npy').unlink()
 write('MRC',2,shape=(4,2));ck('wrong-shape',row()['rejected_files']==1);(r/'MRC'/'0002.npy').unlink()
 (r/'MRC'/'0002.npy').write_bytes(b'x');ck('truncated',row()['rejected_files']==1);(r/'MRC'/'0002.npy').unlink()
 
 try:
  (r/'MRC'/'0002.npy').symlink_to(f);ck('symlink',row()['rejected_files']==1);(r/'MRC'/'0002.npy').unlink()
 except OSError:
  if os.name!='nt':raise
  print('Windows runner did not grant symlink creation; this case is not claimed.')
 (r/'MRC'/'00000.npy').write_bytes(f.read_bytes());ck('duplicate-alias',row()['rejected_files']==1);(r/'MRC'/'00000.npy').unlink()
 write('MRC',2);ck('full-lot-only',row()['status']=='checkpoints_complete' and row()['accepted_lots']==3 and not ob.status('MRC')['training_claim'])
 (r/'MRC'/'0002.npy').unlink();ck('regression-raised',row()['status']=='checkpoint_conflict');write('MRC',2)
 # Replacing an existing checkpoint, even with the same count, is a conflict.
 fresh=o.Observer(d,ttl=0);fresh.status('MRC')
 replacement=r/'MRC'/'0001.npy';os.utime(replacement,ns=(replacement.stat().st_atime_ns,replacement.stat().st_mtime_ns+1000000000));ck('same-count-replacement-conflict',fresh.status('MRC')['rows'][0]['status']=='checkpoint_conflict');ck('replacement-hold-persists',fresh.status('MRC')['rows'][0]['status']=='checkpoint_conflict')
 old=mf.read_bytes();mf.write_text('different');ck('manifest-changed-hold',row()['accepted_lots'] is None);mf.write_bytes(old)
 bad=p/'bad.json';bad.write_text('{"schema":"campanha-observada/1","schema":"campanha-observada/1","campaigns":[]}');ck('duplicate-fields',not o.Observer(bad).status('MRC')['configured'])
 # Native MRCF entry class loaded with the unavailable common shell and unrelated legacy data adapter
 # stubbed. Actual native route method, business logic, technical service, markup and JS execute.
 tech=BASE/'BANCADA_TECNICA'; ov=tech
 sys.path[:0]=[str(ov),str(tech)]
 technical=load('mrcf_tecnico',ov/'mrcf_tecnico.py')
 class Program:
  def __init__(self,*a,**k):self.dados=str(p/'original');self.saida=str(p/'original'/'SAIDA')
  def api(self,r,d):return {'legacy_route':r}
 stub('nucleo_app',Programa=Program,preparar_saida_sem_console=lambda *a:None,ja_aberto=lambda *a:False,janela_edge=lambda *a:None)
 stub('sutil',VERSAO='fixture');stub('sutil.app_api',Sutil=lambda *a:types.SimpleNamespace(inicio=lambda:{"nucleo":"fixture","ponte":{},"ultimas":[],"grafo":{}}))
 os.environ['MRCF_CAMPAIGN_DESCRIPTOR']=str(d)
 os.environ.pop('MRCF_EMBEDDED_TECH_PROFILE',None)
 mcf=load('mrcf_native_candidate',BASE/'PROGRAMA_V1/main.py')
 app=mcf.ProgramaSutil()
 call=lambda action,body={}:app.api('/api/sutil/'+action,body)
 ck('MRCF-original-route-preserved',call('inicio')['nucleo']=='fixture')
 ck('MRCF-separate-observer',call('campaign_observation')['rows'][0]['accepted_lots']==1)
 ck('MRCF-technical-hold-default',call('technical_profile')['configured'] is False)
 try:call('technical_demo');raise AssertionError('must reject')
 except ValueError:CHECKS.append('MRCF-no-profile-no-execution')
 os.environ['MRCF_EMBEDDED_TECH_PROFILE']=str(p/'original'/'child')
 try:call('technical_demo');raise AssertionError('must reject')
 except ValueError:CHECKS.append('MRCF-no-overlap-original-dados')
 prof=p/'technical';os.environ['MRCF_EMBEDDED_TECH_PROFILE']=str(prof)
 ck('MRCF-opt-in-profile-no-write-on-status',call('technical_profile')['configured'] is True and not prof.exists())
 try:call('technical_demo');raise AssertionError('must not manufacture profile')
 except ValueError:CHECKS.append('MRCF-requires-existing-profile-no-new-dir')
 ck('MRCF-missing-profile-left-untouched',not prof.exists());technical.root(str(prof)) # fixture setup only
 demo=call('technical_demo');a=call('technical_simple',{'dataset':demo,'registrar':True})
 ck('MRCF-native-simple-real-statistics',a['resultado']['schema']=='mrcf.resultado.tecnico.v1')
 aa=call('technical_simple',{'dataset':demo,'registrar':True})
 ck('MRCF-idempotent-laudo',aa['resultado']['event_id']==a['resultado']['event_id'] and call('technical_status')['relatorios']==1)
 ck('MRCF-native-export-matches',call('technical_export',{'event':a['resultado']['event_id']})==a['resultado'])
 block=call('technical_demo_blocks');bb=call('technical_blocks',{'dataset':block,'macro':None,'registrar':True})
 ck('MRCF-native-blocks-real-statistics',bb['resultado']['schema']=='mrcf.resultado.blocos.v2')
 b2=call('technical_blocks',{'dataset':block,'macro':None,'registrar':True})
 ck('MRCF-cache-and-laudo-idempotent',b2['reuso_cache'] and b2['resultado']['event_id']==bb['resultado']['event_id'] and call('technical_status')['relatorios']==2)
 try:call('technical_simple',{'dataset':demo,'registrar':True,'injected':'no'});raise AssertionError('must reject')
 except ValueError:CHECKS.append('MRCF-contract-refuses-unknown-field')
 invalid=dict(demo,dominio='apostas')
 try:call('technical_simple',{'dataset':invalid,'registrar':False});raise AssertionError('must reject')
 except ValueError:CHECKS.append('MRCF-benchmark-only-domain')
 # Compare patched adapter results to the exact unchanged base implementation on same fixtures.
 original_path=p/'original_mrcf_tecnico.py'
 if os.environ.get('MRCF_FIXTURE_ORIGINAL_FILE'):
  original_path.write_bytes(pathlib.Path(os.environ['MRCF_FIXTURE_ORIGINAL_FILE']).read_bytes())
 else:
  original_path.write_bytes(subprocess.check_output(['git','show','c2b14edc539468c24f4bceac38ed0dcbe96c9802:BANCADA_TECNICA/mrcf_tecnico.py'],cwd=BASE))
 original=load('mrcf_technical_original',original_path)
 original_server=original.App(original.root(str(p/'original-technical')),0)
 z=threading.Thread(target=original_server.serve_forever,daemon=True);z.start()
 try:
  code,x=req(original_server.server_port,'/api/analisar',{'dataset':demo,'registrar':False},{'X-MRCF-Tecnico':'v1'})
  ck('MRCF-unmodified-original-simple-parity',code==200 and x['resultado']==a['resultado'])
  code,x=req(original_server.server_port,'/api/blocos/analisar',{'dataset':block,'macro':None,'registrar':False},{'X-MRCF-Tecnico':'v1'})
  ck('MRCF-unmodified-original-blocks-parity',code==200 and x['resultado']==bb['resultado'])
 finally:original_server.shutdown();original_server.server_close();z.join()
 # Real old technical HTTP compatibility through exact Handler from overlay.
 oldserver=technical.App(technical.root(str(p/'old-server')),0)
 t=threading.Thread(target=oldserver.serve_forever,daemon=True);t.start()
 try:
  code,x=req(oldserver.server_port,'/api/analisar',{'dataset':demo,'registrar':False},{'X-MRCF-Tecnico':'v1'})
  ck('MRCF-old-HTTP-parity',code==200 and x['resultado']==a['resultado'])
  ck('MRCF-old-HTTP-denies-origin',req(oldserver.server_port,'/api/analisar',{'dataset':demo,'registrar':False},{'X-MRCF-Tecnico':'v1','Origin':'https://evil.invalid'})[0]==403)
 finally:oldserver.shutdown();oldserver.server_close();t.join()
 # The original SUTIL native HTML+CSS+icons+app.js, using real app.api (only shell adapter is a fixture).
 webf=p/'mrcf-web';webf.mkdir()
 for n in ['index.html','estilo.css','icones.js']:shutil.copyfile(BASE/'PROGRAMA_V1/web'/n,webf/n)
 shutil.copyfile(BASE/'PROGRAMA_V1/web/app.js',webf/'app.js')
 class FHandler(SimpleHTTPRequestHandler):
  def __init__(self,*a,**kw):super().__init__(*a,directory=str(webf),**kw)
  def log_message(self,*a):pass
  def do_POST(self):
   try:
    x=app.api(self.path,json.loads(self.rfile.read(int(self.headers['Content-Length']))));code=200
   except Exception as e:x={'erro':str(e)};code=400
   data=json.dumps(x).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 with serve(FHandler) as port:
  if os.environ.get('RUN_REAL_BROWSER')=='1':
   with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{port}/index.html#varredura')
    panel=page.locator('[data-native-campaign-view]');panel.get_by_text('Fixture-A · MRCF').wait_for(timeout=10000)
    ck('MRCF-original-tabs-and-campaign',page.locator('#abas [data-aba]').count()==14 and panel.locator('progress').get_attribute('value')=='1')
    tpanel=page.locator('[data-native-technical]');tpanel.get_by_text('Perfil técnico autorizado',exact=False).wait_for()
    ck('MRCF-technical-checkbox-defaults',not any(tpanel.locator('input[type=checkbox]').nth(i).is_checked() for i in range(3)))
    tpanel.get_by_role('button',name='Carregar exemplo sintético').click();page.wait_for_function('document.querySelector("[aria-label=\\"JSON de benchmark\\"]").value.length>10')
    tpanel.get_by_role('button',name='Analisar e verificar').click();tpanel.get_by_text('Evidência ·',exact=False).wait_for(timeout=15000)
    ck('MRCF-browser-real-simple',tpanel.get_by_role('button',name='Exportar laudo').is_disabled())
    page.screenshot(path=str(BASE/'testes'/'mrcf-tecnico-fixture.png'))
    page.locator('#conteudo').evaluate('(e)=>e.scrollTop=0')
    page.screenshot(path=str(BASE/'testes'/'mrcf-varredura-fixture.png'))
    ck('MRCF-localized-file-picker',tpanel.get_by_role('button',name='Abrir JSON').count()==1)
    page.locator('#abas [data-aba=inicio]').click();page.get_by_text('Últimas análises').wait_for()
    ck('MRCF-nav-preserved',tpanel.count()==0 and panel.count()==0)
    ck('MRCF-browser-no-page-errors',not errors);b.close()
 ck('original-profile-never-created',not (p/'original').exists())
 print(json.dumps({'status':'passed','checks':len(CHECKS),'tests':CHECKS,'fixtures_only':True,'native_mrc_http_handler':True,'mrcf_native_route_method':True,'full_real_windows_shell':False,'technical_actual_core':True,'cain_full_engine_tested':False,'actual_browser_tested':os.environ.get('RUN_REAL_BROWSER')=='1'},ensure_ascii=False,indent=2))
