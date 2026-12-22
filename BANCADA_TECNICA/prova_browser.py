"""Validação headless da bancada pelo HTTP do executável ou fonte isolada."""
import sys
import json
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect

port=int(sys.argv[1])
base=f"http://127.0.0.1:{port}/"
with sync_playwright() as p:
    b=p.chromium.launch(channel="msedge",headless=True)
    c=b.new_context(viewport={"width":1440,"height":1010})
    blocked=[]
    def route(r):
        if r.request.url.startswith(base):return r.continue_()
        blocked.append(urlsplit(r.request.url).hostname);r.abort()
    c.route("**/*",route)
    page=c.new_page()
    errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(base)
    page.get_by_role("button",name="Carregar exemplo sintético").click()
    expect(page.locator("#status")).to_have_text("Exemplo sintético pronto.")
    page.locator("#registro").check()
    page.get_by_role("button",name="Analisar e verificar replicação").click()
    expect(page.locator("#status")).to_contain_text("Relatório mínimo salvo.")
    expect(page.locator("#achados tr")).to_have_count(4)
    expect(page.locator("#achados tr").first).to_contain_text("replicado")
    expect(page.locator("#grafo")).to_contain_text("Relatórios registrados: 1")
    exported=page.request.get(base+page.locator("#exportar").get_attribute("href").lstrip("/"))
    assert exported.ok and exported.json()["metodo"]=="spearman-permutacao-by-confirmacao-v1"
    page.screenshot(path=sys.argv[2],full_page=True)
    assert not errors,errors
    print(json.dumps({"chromium":b.version,"entrada":"MRCF Técnico","linhas":4,"exportou":True,"erros_js":0,"rede_externa_enviada":0,"tentativas_bloqueadas":blocked}))
    b.close()
