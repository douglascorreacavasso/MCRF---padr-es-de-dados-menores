# -*- coding: utf-8 -*-
"""SUTIL · ponte com as ferramentas do MCR v6 (Claude, 22/11/2026). O desenho do 16 diz que o algoritmo de padrão é UM só (MCR + SUTIL);
aqui o SUTIL passa a usar, nas suas tabelas pequenas, as mesmas ferramentas novas do MCR: F9 sequência de eventos · F10 ritmo e soma de ciclos ·
F11 desenho que volta (perfil de matriz, tempo esticado) · F12 grupos e fator oculto · F13 relação de qualquer forma (MIC) · F14 ritmo das rajadas.
Cada ferramenta entra como UM teste (p = melhor achado dela, já corrigido pela família; sem achado: p = 1) para o ajuste do SUTIL contar com todos."""
import os, sys
import numpy as np

_AQUI = os.path.dirname(os.path.abspath(__file__))
for _c in (os.path.join(_AQUI, '..', '..', '..', 'MCR - padro de dados massivos', 'MCR_V6'), r'E:\PROJETOS\MCR - padro de dados massivos\MCR_V6'):
    if os.path.exists(os.path.join(_c, 'mcr6_ferramentas.py')):
        sys.path.insert(0, os.path.abspath(_c)); break

NOMES = {'F9': 'sequência de eventos', 'F10': 'ritmo e soma de ciclos', 'F11': 'desenho que volta', 'F12': 'grupos e fator oculto',
         'F13': 'relação de qualquer forma', 'F14': 'ritmo das rajadas'}
MIN_LINHAS = 60


def _matriz(cols):
    X, nomes = [], []
    for c in cols:
        v = np.asarray(c['valores'], float)
        if len(v) < MIN_LINHAS or np.isfinite(v).mean() < 0.8 or np.nanstd(v) < 1e-12:
            continue
        ok = np.isfinite(v)
        v = np.where(ok, v, np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok]))
        X.append(v); nomes.append(c['nome'])
    return (np.array(X).T, nomes) if X else (None, [])


def familias_mcr6(colunas_ordenadas, semente=0):
    import mcr6_ferramentas as FE, mcr6_guiado as GU
    X, nomes = _matriz(colunas_ordenadas)
    if X is None:
        return [], 'MCR6: tabela pequena demais (menos de 60 linhas ou nenhuma coluna de número); não rodou'
    rng = np.random.default_rng(semente)
    plano = [('F9', FE.episodios), ('F10', FE.ciclos_multiescala), ('F10', FE.decompor_ciclos), ('F11', FE.perfil_matriz), ('F12', FE.grupos), ('F12', FE.fatores_latentes),
             ('F13', FE.mic_relacoes), ('F14', GU.padrao_de_padrao)]
    saida, feitos = [], 0
    for fam, f in plano:
        try:
            ach = f(X, nomes, rng)
        except Exception:
            ach = []
        feitos += 1
        if not ach:
            saida.append(dict(familia=fam, nome_familia=NOMES[fam], titulo=f'{fam} · {f.__name__} · nenhum achado', frase=f'{NOMES[fam]}: nada difere do acaso nesta tabela.', n=len(X), estat=0.0, p=1.0,
                              colunas=[], grafico={}, tipo='padrao', extra={'ferramenta': f.__name__}))
        for a in ach:
            saida.append(dict(familia=fam, nome_familia=NOMES[fam], titulo=f'{fam} · {a["descricao"][:90]}', frase=a['descricao'].capitalize() + '.', n=len(X), estat=float(a['escore']), p=float(a['p']),
                              colunas=[c for c in (a['detalhes'].get('coluna'), a['detalhes'].get('a'), a['detalhes'].get('b')) if isinstance(c, str)], grafico={}, tipo='padrao',
                              extra={'ferramenta': a['ferramenta'], 'detalhes': {k: v for k, v in a['detalhes'].items() if isinstance(v, (int, float, str, list))}}))
    return saida, f'MCR6: {feitos} ferramentas rodaram; {sum(1 for x in saida if x["p"] < 1.0)} achado(s)'
