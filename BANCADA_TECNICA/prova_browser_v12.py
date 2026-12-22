"""Prova visual do EXE instalado V1.2: não visita sites externos."""
import sys
import json
from playwright.sync_api import sync_playwright,expect
# Only constants and a synthetic macro fingerprint; no MRC data.
HINT={"schema":"mrc.hipotese.tecnica.v1","dominio":"benchmark-tecnico-civil","hipotese":"cpu-latencia",
      "origem_fingerprint":"0"*64,"versao_emissor":"fixture-1"}
base=f"http://127.0.0.1:{int(sys.argv[1])}/"
with sync_playwright() as p:
    b=p.chromium.launch(channel="msedge",headless=True)
    c=b.new_context(viewport={"width":1440,"height":1050})
    blocked=[]
    def route(r):
        if r.request.url.startswith(base):return r.continue_()
        blocked.append(True);r.abort()
    c.route("**/*",route)
    page=c.new_page()
    errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(base)
    page.get_by_role("link",name="Bancada de blocos V1.2").click()
    expect(page).to_have_url(base+"blocos")
    page.get_by_role("button",name="Carregar exemplo sintético V2").click()
    expect(page.locator("#estado")).to_have_text("Exemplo sintético V2 carregado.")
    page.locator("#macro").fill(json.dumps(HINT))
    page.locator("#registro").check()
    page.get_by_role("button",name="Comparar descoberta e confirmação").click()
    expect(page.locator("#estado")).to_contain_text("origem macro vinculada")
    expect(page.locator("#tabela tr")).to_have_count(4)
    expect(page.locator("#tabela tr").first).to_contain_text("replicado")
    exported=page.request.get(base+page.locator("#exportar").get_attribute("href").lstrip("/"))
    assert exported.ok and exported.json()["feedback_macro"]["autoexecutado"] is False
    page.get_by_role("button",name="Comparar descoberta e confirmação").click()
    expect(page.locator("#estado")).to_contain_text("relatório reutilizado")
    page.screenshot(path=sys.argv[2],full_page=True,animations="disabled")
    assert not errors,errors
    print(json.dumps({"chromium":b.version,"interface":"MRCF v1.2 blocos","resultados":4,"macro_sem_execucao":True,
        "cache_reusado":True,"exterior_bloqueado":len(blocked),"exterior_enviado":0,"erros_js":0}))
    b.close()
