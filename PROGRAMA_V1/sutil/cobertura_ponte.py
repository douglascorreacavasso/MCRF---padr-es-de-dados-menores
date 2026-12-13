# -*- coding: utf-8 -*-
r"""SUTIL - ponte F15 "união de grupos de chutes" (Claude Opus 5.5, 26/11/2026, pedido do doug).
O cálculo é o MESMO do MCR: E:\PROJETOS\_COMUM\_NUCLEO_MCR\cobertura_grupos.py (núcleo comum, sem cópia).

Só abre quando a tabela pequena tem o desenho de "linhas de chute": uma coluna concurso, 6 colunas de dezenas
(n1..n6 ou d1..d6) e uma coluna de texto com o nome do grupo/fonte/técnica; as linhas cujo grupo é SORTEIO/REAL/RESULTADO
são os sorteios. Entra no ajuste do SUTIL como 2 testes: (a) a união de TODOS os grupos contra o acaso do mesmo tamanho;
(b) a melhor combinação escolhida na 1ª parte e medida na 2ª (que a escolha não viu). Sem esse desenho: não roda (0 testes)."""
import os
import sys

import numpy as np

_AQUI = os.path.dirname(os.path.abspath(__file__))
for _c in (os.path.join(_AQUI, '..', '..', '..', '_COMUM', '_NUCLEO_MCR'), r'E:\PROJETOS\_COMUM\_NUCLEO_MCR'):
    if os.path.exists(os.path.join(_c, 'cobertura_grupos.py')):
        sys.path.insert(0, os.path.abspath(_c)); break

NOMES = {'F15': 'união de grupos de chutes'}
NOMES_SORTEIO = {'sorteio', 'real', 'resultado', 'sorteado'}


def _achar(tab):
    low = {c['nome'].strip().lower(): c for c in tab.colunas}
    conc = low.get('concurso')
    dez = [low.get(f'{p}{i}') for p in ('n', 'd') for i in range(1, 7)]
    dez = dez[:6] if all(dez[:6]) else (dez[6:] if all(dez[6:]) else None)
    grupo = next((low[k] for k in ('grupo', 'fonte', 'tecnica', 'técnica', 'estrategia', 'origem') if k in low), None)
    return conc, dez, grupo


def familia_f15(tab, semente=0):
    conc, dez, grupo = _achar(tab)
    if not (conc and dez and grupo):
        return [], 'F15: tabela sem o desenho de linhas de chute (concurso + n1..n6 + grupo); não rodou'
    import cobertura_grupos as CG
    chutes, sorteios = {}, {}
    for i in range(tab.n):
        try:
            c = int(float(conc['bruto'][i])); s = frozenset(int(float(d['bruto'][i])) for d in dez)
        except (ValueError, TypeError):
            continue
        g = str(grupo['bruto'][i]).strip()
        if len(s) != 6 or not all(1 <= x <= 60 for x in s):
            continue
        if g.lower() in NOMES_SORTEIO:
            sorteios[c] = s
        else:
            chutes.setdefault(c, {})[g] = s
    cs = sorted(c for c in chutes if c in sorteios)
    nomes = sorted({g for c in cs for g in chutes[c]})
    nomes = [g for g in nomes if all(g in chutes[c] for c in cs)]
    if len(cs) < 12 or not nomes:
        return [], f'F15: só {len(cs)} concursos com sorteio e grupos completos (mínimo 12); não rodou'
    L = np.array([[CG.mascara(chutes[c][g]) for g in nomes] for c in cs], dtype=np.uint64)
    S = np.array([CG.mascara(sorteios[c]) for c in cs], dtype=np.uint64)
    k, h = CG.medir_combinacao(L, S, tuple(range(len(nomes))))
    r = CG.avaliar(k, h)
    out = [dict(familia='F15', nome_familia=NOMES['F15'], titulo=f'F15 · união dos {len(nomes)} grupos',
                frase=(f'Juntando os {len(nomes)} grupos (média de {r["tamanho_medio"]} dezenas), caíram dentro em média {r["acerto_medio"]} das 6; '
                       f'um conjunto do mesmo tamanho ao acaso põe {r["acaso_acerto_medio"]}. Concursos com 3 ou mais dentro: {r["pct_3"]}% '
                       f'(acaso {r["acaso_pct_3"]}%).'),
                n=len(cs), estat=float(r['z_acerto']), p=float(r['p_acerto']), colunas=[conc['nome'], grupo['nome']], grafico={}, tipo='padrao',
                extra={'resumo': r})]
    meio = len(cs) // 2
    itr = np.arange(len(cs)) < meio
    cego = CG.escolher_e_provar(L, S, itr, ~itr, nomes)
    t = cego['teste']
    out.append(dict(familia='F15', nome_familia=NOMES['F15'], titulo=f'F15 · melhor combinação da 1ª metade ({cego["combinacao"]}) na 2ª metade',
                    frase=(f'Escolhida entre {cego["testadas"]} combinações só na 1ª metade; na 2ª metade pôs {t["acerto_medio"]} dentro '
                           f'contra {t["acaso_acerto_medio"]} do acaso do mesmo tamanho.'),
                    n=int(t['n']), estat=float(t['z_acerto']), p=float(t['p_acerto']), colunas=[conc['nome'], grupo['nome']], grafico={}, tipo='padrao',
                    extra={'combinacao': cego['combinacao'], 'testadas': cego['testadas']}))
    return out, f'F15: {len(cs)} concursos, {len(nomes)} grupos, {cego["testadas"]} combinações (2 testes no ajuste)'
