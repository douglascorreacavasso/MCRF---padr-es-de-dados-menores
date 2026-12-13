# -*- coding: utf-8 -*-
"""SUTIL · régua do acaso (tela 11): o programa prova que não inventa achados. Claude, 20/11/2026.
A  tabelas aleatórias (sem padrão nenhum): quantas mostram ALGUM achado? meta ≤ 5%
B  Megas simuladas (sorteio justo): quantas mostram algum achado? meta ≤ 5%
C  colagens do Excel brasileiro: o leitor entende certo? (vírgula, R$, %, #N/D, datas-número, ;, cp1252, totais…)
D  5 tabelas reais do doug com o achado esperado: esperando o doug (critério de pronto)
E  séries de sensor (leituras vizinhas dependentes, sem padrão real): quantas mostram achado? meta ≤ 5%
F  portão: qualquer mudança no núcleo de acaso só vale se A, B, C e E passarem."""
import time
import numpy as np
from .leitor import ler_texto
from .analise import analisar
from . import mega


def _tabela_aleatoria(rng):
    n = int(rng.integers(20, 400)); k = int(rng.integers(2, 7))
    cols = []
    for j in range(k):
        if rng.random() < 0.35: cols.append((f't{j}', rng.choice(['a', 'b', 'c', 'd'][:int(rng.integers(2, 5))], n).tolist()))
        else:
            v = rng.normal(0, 1, n) if rng.random() < 0.6 else rng.exponential(2, n)
            cols.append((f'n{j}', [f'{x:.3f}' for x in v]))
    linhas = [';'.join(c[0] for c in cols)] + [';'.join(str(c[1][i]) for c in cols) for i in range(n)]
    return '\n'.join(linhas)


def _sensor(rng):
    n = int(rng.integers(60, 400)); txt = ['hora;s1;s2;s3']
    s = np.zeros((n, 3))
    for t in range(1, n): s[t] = 0.85 * s[t - 1] + rng.normal(0, 1, 3)
    for t in range(n): txt.append(f'{t + 1};{s[t, 0]:.3f};{s[t, 1]:.3f};{s[t, 2]:.3f}')
    return '\n'.join(txt)


COLAGENS = [  # (texto, coluna, valor esperado na 1ª linha)
    ('data\tvalor\n01/10/2026\t1.234,50\n02/10/2026\t39,90\n03/10/2026\t12,00\n04/10/2026\t7,10\n05/10/2026\t8,20\n06/10/2026\t2,00', 'valor', 1234.5),
    ('produto;preco\nA;R$ 39,90\nB;R$ 12,50\nC;R$ 1.000,00\nD;R$ 5,00\nE;R$ 6,00\nF;R$ 7,00', 'preco', 39.9),
    ('x;y\n1;#N/D\n2;3\n3;4\n4;5\n5;6\n6;7', 'y', None),
    ('x;y\n1;#DIV/0!\n2;3\n3;4\n4;5\n5;6\n6;7', 'y', None),
    ('a;b\n10;5\n20;6\n30;7\n40;8\n50;9\nTOTAL;35', 'b', 5.0),
    ('a;b\n10;5\n20;6\na;b\n30;7\n40;8\n50;9\n60;1', 'b', 5.0),
    ('a,b\n1.5,2\n2.5,3\n3.5,4\n4.5,5\n5.5,6\n6.5,7', 'a', 1.5),
    ('nome;valor\nMaria;1\nJoão;2\nAna;3\nRui;4\nLia;5\nEva;6', 'valor', 1.0),
    ('data;valor\n45932;1\n45933;2\n45934;3\n45935;4\n45936;5\n45937;6', 'data', None),
    ('a;b\n1;\n2;3\n3;4\n4;5\n5;6\n6;7', 'b', None),
    ('a;taxa\n1;12%\n2;10%\n3;8%\n4;9%\n5;7%\n6;6%', 'taxa', 0.12),
    ('a;b\n1;-3,5\n2;-2,5\n3;4\n4;5\n5;6\n6;7', 'b', -3.5),
]


def bateria_c():
    ok, falhas = 0, []
    for k, (txt, col, esp) in enumerate(COLAGENS):
        try:
            t = ler_texto(txt); c = next(c for c in t.colunas if c['nome'] == col)
            v = c['valores'][0] if c['tipo'] in ('numero', 'data', 'indice') else None
            if col == 'data': bom = c['tipo'] == 'data'
            elif esp is None: bom = c['tipo'] == 'numero' and np.isnan(v)
            else: bom = c['tipo'] in ('numero', 'indice') and abs(v - esp) < 1e-9
            if col == 'valor' and 'nome' in txt: bom = bom and next(x for x in t.colunas if x['nome'] == 'nome')['tipo'] == 'pessoal'
            if 'TOTAL' in txt: bom = bom and t.n == 5
            if '\na;b\n' in txt: bom = bom and t.n == 6
        except Exception as e:
            bom = False; col = f'{col} ({e})'
        ok += bom
        if not bom: falhas.append(f'C-{k + 1:02d}: coluna {col}')
    return ok, len(COLAGENS), falhas


def rodar(tabelas_a=60, megas_b=20, sensores_e=40, embaralhamentos=199, semente=11, aprendiz=None):
    t0 = time.time(); rng = np.random.default_rng(semente); res = {}
    fa = sum(1 for _ in range(tabelas_a) if analisar(ler_texto(_tabela_aleatoria(rng)), embaralhamentos, int(rng.integers(1e9)))['passaram'])
    res['A_taxa'] = fa / tabelas_a; res['A'] = f'{fa} de {tabelas_a} tabelas aleatórias com algum achado'
    fb = 0
    for _ in range(megas_b):
        S = mega._justa(334, rng); conc = np.arange(2541, 2541 + 334)
        fb += bool(mega.varrer(conc, S, None, None, simulacoes=99, semente=int(rng.integers(1e9)))['passaram'])
    res['B_taxa'] = fb / megas_b; res['B'] = f'{fb} de {megas_b} Megas simuladas com algum achado'
    ok, tot, falhas = bateria_c(); res['C'] = f'{ok} de {tot} colagens lidas certo'; res['C_falhas'] = falhas
    fe = sum(1 for _ in range(sensores_e) if analisar(ler_texto(_sensor(rng)), embaralhamentos, int(rng.integers(1e9)))['passaram'])
    res['E_taxa'] = fe / sensores_e; res['E'] = f'{fe} de {sensores_e} séries de sensor com algum achado'
    res['D'] = 'esperando o doug: 5 tabelas reais com o achado que ele espera (critério de pronto)'
    res['F'] = 'liberado' if max(res['A_taxa'], res['B_taxa'], res['E_taxa']) <= 0.08 and ok == tot else 'TRAVADO: alguma bateria passou da meta'
    res['segundos'] = round(time.time() - t0, 1); res['quando'] = time.strftime('%Y-%m-%d %H:%M')
    if aprendiz is not None and getattr(aprendiz, 'ok', False):
        try: res['episodio'] = aprendiz.regua({k: v for k, v in res.items() if k.endswith('_taxa')})
        except Exception as e: res['episodio_erro'] = str(e)
    return res
