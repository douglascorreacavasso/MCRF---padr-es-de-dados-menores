# -*- coding: utf-8 -*-
"""Teste de ponta a ponta do programa aberto (servidor): cola, acha, dá retorno, Mega com pista, ponte, grafo, exporta.
Uso: python testes/teste_servidor.py <porta>   (rodar com o servidor em pasta temporária)"""
import sys, json, time, urllib.request
P = sys.argv[1] if len(sys.argv) > 1 else '47891'

def api(acao, d=None):
    r = urllib.request.Request(f'http://127.0.0.1:{P}/api/sutil/{acao}', data=json.dumps(d or {}).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=600) as x: return json.loads(x.read().decode())
    except urllib.error.HTTPError as e: return {'HTTP': e.code, **json.loads(e.read().decode())}

ok = lambda c, m: print(('OK   ' if c else 'FALHA'), m)
i = api('inicio'); ok('versao' in i, f"início: núcleo {i.get('nucleo')} · grafo {i.get('grafo')}")
html = urllib.request.urlopen(f'http://127.0.0.1:{P}/').read().decode(); ok('SUTIL' in html, 'página abre')
n = 60; txt = 'periodo;A;B;resultado;Comprador\n' + '\n'.join(f'{k + 1};{10 + 2 * k};20;{30 + 2 * k + (5 if (k + 1) % 2 == 0 and k > 1 else 0)};Cliente {k % 7}' for k in range(n))
e = api('colar', {'texto': txt, 'origem': 'teste'}); ok(e['resumo']['linhas'] == 60 and any(c['tipo'] == 'pessoal' for c in e['resumo']['colunas']), 'colar + entendi assim (comprador escondido)')
r = api('analisar'); ok(any(x['familia'] == 'F7' for x in r['passaram']), f"achar: {r['testes']} testes, {len(r['passaram'])} passaram, fórmula+fantasma achada")
x = r['passaram'][0]; f = api('feedback', {'id': x['id'], 'tipo': 'e_sorte'}); ok('grafo' in f, f"retorno 'é sorte' gravado: {f}")
r2 = api('analisar'); ok('ja_vista' in r2, r2.get('ja_vista', 'sem aviso de tabela já vista'))
ok(any(a.get('ja_disse') for a in r2['passaram']), 'lembra que você disse "é sorte"')
p = api('pista_testar', {'frase': 'A + 20 = resultado'}); ok(p.get('estado') == 'candidato', 'pista de fórmula: ' + p.get('frase', str(p))[:120])
ruim = api('pista_testar', {'frase': "__import__('os').system('dir') = A"}); ok(ruim.get('HTTP') == 400, 'fórmula perigosa recusada: ' + str(ruim.get('erro'))[:80])
t0 = time.time(); m = api('mega', {'pista': 'quando sai a 53, a 10 volta em 2 a 4 concursos'})
ok('testes' in m, f"Mega {m.get('descoberta')}: {m.get('testes')} testes, {len(m.get('passaram', []))} passaram, {time.time() - t0:.1f}s · pista: {m.get('pista', {}).get('frase', '')[:140]}")
a15 = api('ao15'); ok(a15.get('enviado'), f"pacote ao 15: {a15.get('arquivo')}"); ok(not api('ao15').get('enviado'), 'pacote repetido recusado')
g = api('grafo'); ok(g.get('nos') and not any('resultado' in n['texto'] or 'Comprador' in n['texto'] for n in g['nos']), f"grafo: {len(g['nos'])} nós, episódios {g.get('episodios')}, nenhum nome de coluna")
ex = api('exportar'); ok('pasta' in ex, 'exportar: ' + str(ex.get('pasta')))
tr = api('treino'); ok(len(tr['tabelas']) >= 1, f"treino: {len(tr['tabelas'])} tabelas, {len(tr['geps'])} grafos lidos só para leitura")
c = api('config', {'novo': {'embaralhamentos': 1999}}); ok(c['embaralhamentos'] == 1999, 'configuração salva')
