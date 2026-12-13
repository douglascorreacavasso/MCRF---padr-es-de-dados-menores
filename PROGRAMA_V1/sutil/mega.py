# -*- coding: utf-8 -*-
"""SUTIL · Fonte Mega (tela 03) — primeiro exemplo do programa. Claude, 20/11/2026.
A régua aqui não é embaralhar a tabela: é comparar com MEGAS SIMULADAS (sorteio justo de 6 em 60 feito pelo computador).
Se uma "regra" aparece igual nas Megas simuladas, é sorte ou formato do jogo, não padrão.
Recorte: parte de DESCOBERTA (onde se procura) e parte GUARDADA (os concursos seguintes, só para conferir depois).
Lê só: nada é gravado na pasta da Mega."""
import csv, os, math, time
import numpy as np
from .acaso import bh, de_cada_100, poucos_dados

LAGS = (1, 2, 3, 4, 5)


def ler_mega(caminho):
    """CSV concurso;d1..d6 ou o saida_tratada.xlsx (aba MegasenaEpreCal). Devolve (concursos, S n×6 ordenado)."""
    if caminho.lower().endswith(('.xlsx', '.xlsm')):
        import openpyxl
        wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
        ws = wb['MegasenaEpreCal'] if 'MegasenaEpreCal' in wb.sheetnames else wb.worksheets[0]
        it = ws.iter_rows(values_only=True); cab = [str(c) for c in next(it)]
        ic, idz = cab.index('Concurso'), cab.index('Números Sorteados')
        conc, S = [], []
        for r in it:
            if r[ic] is None: continue
            d = sorted(int(x) for x in str(r[idz]).replace(' ', '').split(',') if x)
            if len(d) == 6: conc.append(int(r[ic])); S.append(d)
        wb.close()
    else:
        conc, S = [], []
        with open(caminho, encoding='utf-8-sig') as f:
            for k, l in enumerate(csv.reader(f, delimiter=';')):
                if k == 0 or len(l) < 7: continue
                conc.append(int(l[0])); S.append(sorted(int(x) for x in l[1:7]))
    o = np.argsort(conc)
    S = np.array(S)[o]; conc = np.array(conc)[o]
    if S.min() < 1 or S.max() > 60 or any(len(set(s)) != 6 for s in S.tolist()): raise ValueError('sorteio fora do formato 6 de 60')
    return conc, S


def _M(S):
    M = np.zeros((len(S), 60), bool); M[np.arange(len(S))[:, None], S - 1] = True; return M


def _justa(n, rng):
    return np.sort(np.argpartition(rng.random((n, 60)), 6, axis=1)[:, :6] + 1, axis=1)


def _cv_gaps(M):
    out = np.zeros(60)
    for d in range(60):
        p = np.flatnonzero(M[:, d])
        if len(p) < 4: out[d] = 9; continue
        g = np.diff(p); out[d] = g.std() / g.mean()
    return out


def estatisticas(S):
    M = _M(S).astype(np.float32); n = len(S)
    cont = M.sum(0)
    pares = M.T @ M
    atraso = np.stack([M[:-l].T @ M[l:] for l in LAGS])          # [l, x, y]: x no concurso t e y no t+l
    rep = (M[1:] * M[:-1]).sum(1).mean()
    soma = S.sum(1).mean(); par = (S % 2 == 0).sum(1).mean(); cons = (np.diff(S, axis=1) == 1).any(1).mean()
    return dict(cont=cont, pares=pares[np.triu_indices(60, 1)], atraso=atraso.reshape(len(LAGS), -1), cv=_cv_gaps(M > 0),
                rep=rep, soma=soma, par=par, cons=cons, n=n)


def _p_pool(obs, pool, lado='maior'):
    """p de cada valor observado contra o 'pool' de valores das Megas simuladas (todas as dezenas são trocáveis num sorteio justo)."""
    pool = np.sort(np.asarray(pool, float).ravel()); N = len(pool)
    if lado == 'maior':
        b = N - np.searchsorted(pool, obs - 1e-9, 'left')
    elif lado == 'menor':
        b = np.searchsorted(pool, obs + 1e-9, 'right')
    else:   # dois lados, pela distância da média
        mu = pool.mean(); dist = np.sort(np.abs(pool - mu)); b = N - np.searchsorted(dist, np.abs(obs - mu) - 1e-9, 'left')
    return (1 + b) / (1 + N)


# Divisão fixada ANTES de olhar (desenho V2): 2.541–2.874 é do 16 (descoberta); daí em diante é do 15 (guardada, o 16 não olha).
INICIO_PADRAO, FIM_PADRAO = 2541, 2874


def varrer(conc, S, inicio=INICIO_PADRAO, fim=FIM_PADRAO, simulacoes=199, semente=7, pista=None, registro=None, conferir_guardada=False):
    t0 = time.time(); rng = np.random.default_rng(semente); log = registro if registro is not None else []
    n = len(S)
    fim_i = n if fim is None else int(np.searchsorted(conc, fim, 'right'))
    ini_i = 0 if inicio is None else int(np.searchsorted(conc, inicio, 'left'))
    D = S[ini_i:fim_i]; G = S[fim_i:]
    if len(D) < 30: raise ValueError('recorte de descoberta com menos de 30 concursos')
    log.append(f'descoberta: concursos {conc[ini_i]}–{conc[fim_i - 1]} ({len(D)}) · guardada para o 15: {len(G)} concursos depois' + (' (conferência do 15 ligada)' if conferir_guardada else ' (o 16 não olha)'))
    obs = estatisticas(D)
    sims = [estatisticas(_justa(len(D), rng)) for _ in range(simulacoes)]
    log.append(f'{simulacoes} Megas simuladas (sorteio justo) do mesmo tamanho')
    testes = []
    p = _p_pool(obs['cont'], [s['cont'] for s in sims], 'dois')
    esp = len(D) * 6 / 60
    for d in range(60):
        testes.append(dict(familia='M1', titulo=f'dezena {d + 1:02d} mais/menos frequente', n=int(obs['cont'][d]), p=float(p[d]),
                           frase=f'A {d + 1:02d} saiu {int(obs["cont"][d])} vezes em {len(D)} concursos; o esperado é {esp:.0f}.', chave=('M1', d)))
    iu = np.triu_indices(60, 1); p = _p_pool(obs['pares'], [s['pares'] for s in sims], 'maior'); esp = len(D) * 30 / 3540
    for k in range(len(p)):
        a, b = iu[0][k] + 1, iu[1][k] + 1
        testes.append(dict(familia='M2', titulo=f'par {a:02d}-{b:02d}', n=int(obs['pares'][k]), p=float(p[k]),
                           frase=f'O par {a:02d} e {b:02d} saiu junto {int(obs["pares"][k])} vezes; o acaso dá cerca de {esp:.1f}.', chave=('M2', k)))
    p = _p_pool(-obs['cv'], [-s['cv'] for s in sims], 'maior')
    for d in range(60):
        testes.append(dict(familia='M3', titulo=f'ritmo da {d + 1:02d}', n=int(obs['cont'][d]), p=float(p[d]),
                           frase=f'A {d + 1:02d} volta num ritmo mais regular que o normal (variação dos intervalos {obs["cv"][d]:.2f}).', chave=('M3', d)))
    for li, l in enumerate(LAGS):
        p = _p_pool(obs['atraso'][li], [s['atraso'][li] for s in sims], 'maior'); esp = (len(D) - l) * 0.01
        for k in np.flatnonzero(p < 0.01):          # só os candidatos entram no texto; TODOS entram na conta do ajuste
            x, y = divmod(int(k), 60)
            testes.append(dict(familia='M4', titulo=f'{x + 1:02d} puxa {y + 1:02d} em {l}', n=int(obs['atraso'][li][k]), p=float(p[k]),
                               frase=f'Depois de sair a {x + 1:02d}, a {y + 1:02d} saiu {l} concurso(s) depois {int(obs["atraso"][li][k])} vezes; o acaso dá cerca de {esp:.0f}.',
                               chave=('M4', li, int(k))))
    total_m4 = len(LAGS) * 3600
    ps = [t['p'] for t in testes] + [1.0] * (total_m4 - sum(1 for t in testes if t['familia'] == 'M4'))   # os M4 fracos contam como testes feitos
    q = bh(ps)[:len(testes)]
    nt = len(ps)
    # formato do jogo (não é padrão): soma, pares, consecutivos e repetição comparados com as simuladas
    formato = []
    for nome, chave, fmt in (('soma média das 6 dezenas', 'soma', '{:.1f}'), ('pares por concurso', 'par', '{:.2f}'),
                             ('concursos com dezenas vizinhas (ex.: 23-24)', 'cons', '{:.1%}'), ('dezenas repetidas do concurso anterior', 'rep', '{:.3f}')):
        pool = np.array([s[chave] for s in sims]); pp = float(_p_pool(np.array([obs[chave]]), pool, 'dois')[0])
        formato.append(dict(nome=nome, real=fmt.format(obs[chave]), simuladas=fmt.format(pool.mean()), p=pp,
                            frase=f'{nome}: {fmt.format(obs[chave])} na Mega real e {fmt.format(pool.mean())} nas Megas simuladas. '
                                  + ('Igual ao sorteio justo: é o formato do jogo, não padrão.' if pp > 0.01 else 'DIFERENTE do sorteio justo: conferir.')))
    for t, qq in zip(testes, q):
        t['q'] = float(qq); t['estado'] = 'passou' if qq <= 0.05 else ('quase' if t['p'] <= 0.001 else 'nao')
    passaram = [t for t in testes if t['estado'] == 'passou']
    # conferência na parte guardada (os concursos seguintes, que não foram usados para procurar)
    if conferir_guardada and len(G) >= 30 and passaram:
        og = estatisticas(G); sg = [estatisticas(_justa(len(G), rng)) for _ in range(simulacoes)]
        for t in passaram:
            f = t['chave']
            if f[0] == 'M1': pg = _p_pool(og['cont'][[f[1]]], [s['cont'] for s in sg], 'dois')[0]
            elif f[0] == 'M2': pg = _p_pool(og['pares'][[f[1]]], [s['pares'] for s in sg], 'maior')[0]
            elif f[0] == 'M3': pg = _p_pool(-og['cv'][[f[1]]], [-s['cv'] for s in sg], 'maior')[0]
            else: pg = _p_pool(og['atraso'][f[1]][[f[2]]], [s['atraso'][f[1]] for s in sg], 'maior')[0]
            t['p_guardada'] = float(pg); t['confirmado'] = bool(pg < 0.05)
    nt_txt = f'{nt:,}'.replace(',', '.')
    for t in testes:
        t['frase_final'] = poucos_dados(t['n']) + t['frase'] + f' De cada 100 Megas simuladas, {de_cada_100(t["p"])} mostram isso; contando os {nt_txt} testes, a chance de ser sorte fica em {t["q"] * 100:.1f}%.'
        if 'p_guardada' in t:
            t['frase_final'] += ' Nos concursos guardados ' + ('SE REPETIU (ainda assim, só vale como pista para o 15).' if t['confirmado'] else 'NÃO se repetiu: sorte.')
    quase = sorted([t for t in testes if t['estado'] == 'quase'], key=lambda t: t['p'])
    res = dict(descoberta=[int(conc[ini_i]), int(conc[fim_i - 1]), len(D)], guardada=len(G), simulacoes=simulacoes, testes=nt,
               passaram=passaram, quase=quase[:12], esperado_quase=round(nt * 0.001, 1), formato=formato, segundos=0.0, registro=log)
    if pista:
        res['pista'] = testar_pista_atraso(S[ini_i:fim_i], G if conferir_guardada else S[0:0], simulacoes, rng, **pista)
    for t in passaram + quase:
        t.pop('chave', None)
    res['segundos'] = round(time.time() - t0, 1)
    log.append(f'{nt:,} testes · {len(passaram)} passaram o ajuste · {len(quase)} "quase" (o acaso sozinho daria uns {res["esperado_quase"]})'.replace(',', '.'))
    return res


def _conta_pista(S, x, y, a, b):
    M = _M(S); n = len(S); c = 0; casos = 0
    for t in np.flatnonzero(M[:, x - 1]):
        if t + b >= n: continue
        casos += 1; c += int(M[t + a:t + b + 1, y - 1].any())
    return c, casos


def testar_pista_atraso(D, G, simulacoes, rng, x, y, a, b, texto=''):
    """Pista do doug, testada à parte (1 teste, sem se misturar na varredura livre)."""
    obs, casos = _conta_pista(D, x, y, a, b)
    nulo = [_conta_pista(_justa(len(D), rng), x, y, a, b)[0] for _ in range(simulacoes)]
    p = (1 + sum(v >= obs for v in nulo)) / (1 + simulacoes)
    esp = float(np.mean(nulo))
    frase = poucos_dados(casos) + f'depois de sair a {x:02d}, a {y:02d} voltou em {a}-{b} concursos {obs} vezes (em {casos} saídas da {x:02d}); o acaso dá cerca de {esp:.0f}. ' \
            f'De cada 100 Megas simuladas, {de_cada_100(p)} mostram isso também.'
    est = 'candidato' if p < 0.01 else 'pista não confirmada'
    r = dict(texto=texto, x=x, y=y, a=a, b=b, vezes=obs, casos=casos, esperado=round(esp, 1), p=p, estado=est, frase=frase)
    if len(G) >= 30:
        og, cg = _conta_pista(G, x, y, a, b)
        ng = [_conta_pista(_justa(len(G), rng), x, y, a, b)[0] for _ in range(simulacoes)]
        r['p_guardada'] = (1 + sum(v >= og for v in ng)) / (1 + simulacoes)
        r['frase'] += f' Nos concursos guardados: {og} vezes em {cg} (acaso ~{np.mean(ng):.0f}).'
    r['frase'] += ' Como você viu a ideia nestes mesmos dados, fica "pista não confirmada" até o 15 conferir em dados novos.' if est == 'candidato' else ''
    return r
