"""Interface local isolada do MRCF técnico: HTTP real, grafo e relatório mínimo."""
import argparse
from contextlib import closing
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import sqlite3
import sys
import threading
import webbrowser

from grafo_aprendizado import GrafoAprendizado
from motor_tecnico import analisar, canonical, demo
from blocos_tecnicos import Cache, demo as demo_blocos
from micro_series import analisar_micro
from experience_viewer import Attachment, MAX_BODY_EXPERIENCE
VERSION="1.3.1-experience-viewer-candidate"

WEB=Path(__file__).with_name("index-tecnico.html")
WEB_BLOCOS=Path(__file__).with_name("index-blocos.html")
WEB_EXPERIENCIAS=Path(__file__).with_name("index-experiencias.html")
MAX_BODY=65536
MAX_BODY_BLOCOS=262144
DATA_MARKER="perfil-mrcf-tecnico-v1.json"


def root(explicit=None):
    if explicit:
        p=Path(explicit)
    else:
        base=Path(os.environ.get("LOCALAPPDATA",Path.home()))
        p=base/"MRCF Tecnico Blocos Candidato"/"Dados"
    if not p.is_absolute() or p.is_symlink():raise ValueError("Use perfil separado absoluto.")
    p=p.resolve(); marker=p/DATA_MARKER
    if p.exists() and not marker.exists() and any(p.iterdir()):
        raise ValueError("Pasta não vazia sem marcador da bancada. Nada foi aberto.")
    p.mkdir(parents=True,exist_ok=True)
    if not marker.exists():
        with marker.open("x",encoding="ascii") as w:w.write('{"schema":"mrcf.perfil.tecnico.v1"}\n')
    if marker.is_symlink() or marker.stat().st_size>200 or json.loads(marker.read_text("ascii"))!={"schema":"mrcf.perfil.tecnico.v1"}:
        raise ValueError("Marcador de versão inválido.")
    return p


class Store:
    def __init__(self, p):
        self.p=p
        self.lock=threading.Lock()
        self.database=p/"relatorios-minimos.sqlite3"
        self.gpath=p/"grafo-aprendizado.sqlite"
        if self.database.is_symlink() or self.gpath.is_symlink():
            raise ValueError("Perfil contém link inesperado.")
        with closing(sqlite3.connect(self.database)) as c,c:
            c.execute("CREATE TABLE IF NOT EXISTS laudos(id TEXT PRIMARY KEY,relatorio TEXT NOT NULL)")
    def save(self,r):
        with self.lock:
            g=GrafoAprendizado(self.gpath,"MRCF","replicacao-tecnica")
            try:
                for a in r["achados"]:
                    if a["estado"]=="abster":continue
                    origem="benchmark-tecnico-blocos-v2" if r["schema"]=="mrcf.resultado.blocos.v2" else "benchmark-tecnico"
                    g.registrar(origem,a["id"],a["estado"],a["estado"]=="replicado",
                      evento_id=r["event_id"]+":"+a["id"],contexto={"n_descoberta":a["n_descoberta"],"n_confirmacao":a["n_confirmacao"]})
            finally:g.fechar()
            with closing(sqlite3.connect(self.database)) as c,c:
                c.execute("INSERT OR IGNORE INTO laudos VALUES(?,?)",(r["event_id"],canonical(r).decode()))
    def save_micro(self,r):
        # Store only aggregate schema, counts and hash, not raw input or coordinates.
        summary={"schema":r["schema"],"event_id":r["event_id"],"total":len(r["series"]),
                 "previstos":sum(x["forecast"]["status"]=="previsto" for x in r["series"])}
        with self.lock, closing(sqlite3.connect(self.database)) as c,c:
            c.execute("CREATE TABLE IF NOT EXISTS micro_laudos(id TEXT PRIMARY KEY,relatorio TEXT NOT NULL)")
            c.execute("INSERT OR IGNORE INTO micro_laudos VALUES(?,?)",(r["event_id"],canonical(summary).decode()))
    def summary(self):
        with self.lock,closing(sqlite3.connect(self.database)) as c:
            n=c.execute("SELECT count(*) FROM laudos").fetchone()[0]
            if not self.gpath.exists():return dict(relatorios=n,grafo={"eventos":0,"arestas":0},aprendizado_neural=False)
            g=GrafoAprendizado(self.gpath,"MRCF","replicacao-tecnica")
            try:return dict(relatorios=n,grafo=g.estatisticas(),aprendizado_neural=False)
            finally:g.fechar()
    def export(self,event):
        if len(event)!=64 or any(x not in "0123456789abcdef" for x in event):raise ValueError("ID inválido.")
        with self.lock,closing(sqlite3.connect(self.database)) as c:
            row=c.execute("SELECT relatorio FROM laudos WHERE id=?",(event,)).fetchone()
            if row is None:return None
            return json.loads(row[0])


class App(ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=8
    def __init__(self,p,port,experience_pins=None):
        self.store=Store(p)
        self.experience=Attachment(experience_pins)
        self.budget=threading.BoundedSemaphore(1)
        self.cache_blocos=Cache()
        super().__init__(("127.0.0.1",port),Handler)


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(8)
    def log_message(self,*args):pass
    def _json(self,n,p):self._send(n,canonical(p),"application/json; charset=utf-8")
    def _send(self,n,b,kind):
        self.send_response(n);self.send_header("Content-Type",kind)
        self.send_header("X-Content-Type-Options","nosniff");self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
    def _local(self):
        expected=f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host")==expected and self.headers.get("Origin") in (None,f"http://{expected}")
    def do_GET(self):
        if not self._local():return self._json(403,{"erro":"Host ou origem não local."})
        if self.path=="/":return self._send(200,WEB.read_bytes(),"text/html; charset=utf-8")
        if self.path=="/blocos":return self._send(200,WEB_BLOCOS.read_bytes(),"text/html; charset=utf-8")
        if self.path=="/experiencias":return self._send(200,WEB_EXPERIENCIAS.read_bytes(),"text/html; charset=utf-8")
        if self.path=="/api/experiencias":return self._json(200,self.server.experience.status())
        if self.path=="/experiencias-tecnicas":return self._send(200,WEB.with_name("index-experiencias-tecnicas.html").read_bytes(),"text/html; charset=utf-8")
        if self.path=="/api/technical-experience":
            if self.headers.get("X-MRCF-Tecnico")!="v1":return self._json(403,{"erro":"Consulta técnica somente leitura."})
            try:
                from technical_experience import configured_summary
                return self._json(200,configured_summary())
            except (ValueError,OSError,sqlite3.Error):
                return self._json(422,{"erro":"Base técnica não configurada ou integridade recusada."})

        if self.path=="/api/blocos/demo":return self._json(200,demo_blocos())
        if self.path=="/icone.ico":
            return self._send(200,WEB.with_name("mrcf.ico").read_bytes(),"image/x-icon")
        if self.path=="/api/demo":return self._json(200,demo())
        if self.path=="/api/estado":return self._json(200,{"version":VERSION,**self.server.store.summary()})
        if self.path.startswith("/api/exportar/"):
            try:
                r=self.server.store.export(self.path.rsplit("/",1)[-1])
                return self._json(200 if r else 404,r or {"erro":"Relatório não salvo."})
            except ValueError as e:return self._json(400,{"erro":str(e)})
        return self._json(404,{"erro":"Rota inexistente nesta bancada."})
    def do_POST(self):
        if not self._local() or self.headers.get("X-MRCF-Tecnico")!="v1":return self._json(403,{"erro":"Origem não autorizada."})
        if self.path in ("/api/experiencias/vincular","/api/experiencias/desvincular"):
            return self._experience_post()
        blocos=self.path=="/api/blocos/analisar"
        micro=self.path=="/api/micro/analisar"
        if not blocos and not micro and self.path!="/api/analisar":return self._json(404,{"erro":"Rota inexistente."})
        if not self.server.budget.acquire(blocking=False):return self._json(429,{"erro":"Bancada ocupada."})
        try:
            if self.headers.get_content_type()!="application/json":raise ValueError("É necessário JSON.")
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=(MAX_BODY_BLOCOS if blocos or micro else MAX_BODY):raise ValueError("JSON vazio ou acima do limite da bancada.")
            def strict(pairs):
                result=dict(pairs)
                if len(result)!=len(pairs):raise ValueError("Campo duplicado no JSON.")
                return result
            d=json.loads(self.rfile.read(n),object_pairs_hook=strict)
            expected={"dataset","registrar","macro"} if blocos else {"dataset","registrar"}
            if not isinstance(d,dict) or set(d)!=expected or type(d["registrar"]) is not bool:raise ValueError("Pedido fora do contrato.")
            if micro:
                r=analisar_micro(d["dataset"])
                if d["registrar"]:self.server.store.save_micro(r)
                return self._json(200,{"resultado":r,"gravado":d["registrar"]})
            if blocos:
                r,reuso=self.server.cache_blocos.run(d["dataset"],d["macro"])
                if d["registrar"]:self.server.store.save(r)
                return self._json(200,{"resultado":r,"gravado":d["registrar"],"reuso_cache":reuso,
                   "metadados":{"unidade":"blocos independentes, não linhas","intervalos":"bootstrap percentil descritivo"}})
            r=analisar(d["dataset"])
            if d["registrar"]:self.server.store.save(r)
            return self._json(200,{"resultado":r,"gravado":d["registrar"],"metadados":{
               "q":"Benjamini-Yekutieli, separadamente por lote (4 hipóteses fixas)",
               "permutacoes":1999,"escopo":"associação, não causalidade; hipótese ausente não prova ausência"}})
        except (ValueError,TypeError,TimeoutError,RecursionError,OverflowError) as e:return self._json(422,{"erro":str(e)})
        finally:self.server.budget.release()


    def _experience_post(self):
        expected=f"http://127.0.0.1:{self.server.server_port}"
        if self.headers.get("Origin")!=expected:return self._json(403,{"erro":"Origem local explícita necessária."})
        if not self.server.budget.acquire(blocking=False):return self._json(429,{"erro":"Bancada ocupada."})
        try:
            if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding"):
                raise ValueError("contrato")
            lengths=self.headers.get_all("Content-Length") or []
            if len(lengths)!=1:raise ValueError("comprimento")
            n=int(lengths[0]);limit=MAX_BODY_EXPERIENCE if self.path.endswith("/vincular") else 1024
            if not 0<n<=limit:raise ValueError("limite")
            from cloud_r9.transfer import strict_load
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError("incompleto")
            d=strict_load(raw)
            if self.path.endswith("/desvincular"):
                if d!={}:raise ValueError("contrato")
                return self._json(200,self.server.experience.detach())
            return self._json(200,self.server.experience.attach(d))
        except (ValueError,TypeError,KeyError,AttributeError,TimeoutError,RecursionError,OverflowError):
            return self._json(422,{"erro":"Vínculo recusado: formato, tamanho, proveniência ou integridade não conferem."})
        finally:self.server.budget.release()


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--perfil");ap.add_argument("--porta",type=int,default=0)
    ap.add_argument("--sem-janela",action="store_true");ap.add_argument("--smoke",action="store_true")
    a=ap.parse_args()
    if a.smoke:
        from prova_tecnica import run
        run()
        from prova_blocos import run as run_blocos
        run_blocos()
        return 0
    p=root(a.perfil)
    with App(p,a.porta) as server:
        url=f"http://127.0.0.1:{server.server_port}/"
        print("MRCF Técnico",VERSION,url,flush=True)
        if not a.sem_janela:
            webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
    return 0

if __name__=="__main__":sys.exit(main())
