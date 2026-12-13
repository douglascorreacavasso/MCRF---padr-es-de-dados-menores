# -*- coding: utf-8 -*-
"""SUTIL · pista do doug (tela 04). Claude, 20/11/2026.
A frase vira um dos 7 tipos de pista. Se não entender, mostra os 7 tipos para escolher.
Fórmula: leitor próprio (números, nomes de coluna, + - * / ^, mod, abs, mín, máx). NADA é executado como código Python.
A pista é testada à parte (1 teste) e, como foi vista nos mesmos dados, fica "pista não confirmada" até dados novos."""
import re, unicodedata
import numpy as np
from .acaso import p_embaralhado, de_cada_100, poucos_dados

TIPOS = ['maior / menor média por grupo', 'tendência no tempo', 'relação entre colunas', 'sequência que volta',
         'atraso entre eventos', 'fórmula', 'intervalo regular']


def _norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')


# ---------------------------------------------------------------- leitor de fórmula (sem eval)
FUNCOES = {'abs': 1, 'min': 2, 'max': 2, 'mín': 2, 'máx': 2}
PREC = {'+': 1, '-': 1, '*': 2, '/': 2, 'mod': 2, '^': 3}


def _tokens(expr):
    expr = expr.replace('×', '*').replace('÷', '/').replace('−', '-')
    pos, out = 0, []
    while pos < len(expr):
        m = re.match(r'\s+', expr[pos:])
        if m: pos += m.end(); continue
        m = re.match(r'\d+(?:[.,]\d+)?', expr[pos:])
        if m: out.append(('num', float(m.group().replace(',', '.')))); pos += m.end(); continue
        m = re.match(r'mod\b', expr[pos:])
        if m: out.append(('op', 'mod')); pos += m.end(); continue
        m = re.match(r'[-+*/^(),]', expr[pos:])
        if m: out.append(('op', m.group())); pos += 1; continue
        m = re.match(r'[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*', expr[pos:])
        if m: out.append(('nome', m.group())); pos += m.end(); continue
        raise ValueError(f'não entendi "{expr[pos:pos + 10]}" na fórmula')
    return out


def calcular(expr, colunas):
    """colunas: {nome: array}. Devolve array. Recusa qualquer nome que não seja coluna ou função conhecida."""
    mapa = {_norm(k): v for k, v in colunas.items()}
    saida, pilha = [], []
    toks = _tokens(expr)
    for i, (tp, v) in enumerate(toks):
        if tp == 'num': saida.append(('num', v))
        elif tp == 'nome':
            nv = v.lower()
            if nv in FUNCOES: pilha.append(('fun', nv.replace('í', 'i').replace('á', 'a'))); continue
            if _norm(v) not in mapa: raise ValueError(f'"{v}" não é coluna nem operação conhecida (recusado)')
            saida.append(('col', _norm(v)))
        elif v == ',':
            while pilha and pilha[-1] != ('op', '('): saida.append(pilha.pop())
        elif v == '(': pilha.append(('op', '('))
        elif v == ')':
            while pilha and pilha[-1] != ('op', '('): saida.append(pilha.pop())
            if not pilha: raise ValueError('parêntese sobrando')
            pilha.pop()
            if pilha and pilha[-1][0] == 'fun': saida.append(pilha.pop())
        else:
            if v == '-' and (i == 0 or toks[i - 1][1] in ('(', ',', '+', '-', '*', '/', '^', 'mod')): saida.append(('num', 0.0))
            while pilha and pilha[-1][0] == 'op' and pilha[-1][1] != '(' and (PREC[pilha[-1][1]] > PREC[v] or (PREC[pilha[-1][1]] == PREC[v] and v != '^')):
                saida.append(pilha.pop())
            pilha.append(('op', v))
    while pilha:
        if pilha[-1] == ('op', '('): raise ValueError('parêntese aberto')
        saida.append(pilha.pop())
    st = []
    for tp, v in saida:
        if tp == 'num': st.append(np.float64(v))
        elif tp == 'col': st.append(np.asarray(mapa[v], float))
        elif tp == 'fun':
            if v == 'abs': st.append(np.abs(st.pop()))
            else:
                b, a = st.pop(), st.pop(); st.append(np.minimum(a, b) if v == 'min' else np.maximum(a, b))
        else:
            if len(st) < 2: raise ValueError('fórmula incompleta')
            b, a = st.pop(), st.pop()
            with np.errstate(divide='ignore', invalid='ignore'):
                st.append({'+': a + b, '-': a - b, '*': a * b, '/': np.where(b != 0, a / np.where(b != 0, b, 1), np.nan),
                           '^': np.power(a, b), 'mod': np.mod(a, np.where(b != 0, b, np.nan))}[v])
    if len(st) != 1: raise ValueError('fórmula incompleta')
    return st[0]


# ---------------------------------------------------------------- entender a frase
def entender(frase, nomes_colunas=(), mega=False):
    f = frase.strip(); fn = _norm(f).replace('_', ' ')
    m = re.search(r'quando sai[r]?\s+(?:a\s+|o\s+)?(\d{1,2}).*?(?:a\s+|o\s+)?(\d{1,2})\s+(?:volta|sai|aparece)\D*?(\d+)\s*(?:a|ate|e|-)\s*(\d+)', fn)
    if m:
        x, y, a, b = map(int, m.groups())
        if 1 <= x <= 60 and 1 <= y <= 60 and 1 <= a <= b <= 30:
            return dict(tipo='atraso entre eventos', x=x, y=y, a=a, b=b, texto=f,
                        entendi=f'atraso entre eventos: A = dezena {x:02d} sai · B = dezena {y:02d} sai · atraso de {a} a {b} concursos')
    if '=' in f and not mega:
        esq, dir_ = f.split('=', 1)
        return dict(tipo='fórmula', esquerda=esq.strip(), direita=dir_.strip(), texto=f, entendi=f'fórmula: ({esq.strip()}) comparada com ({dir_.strip()})')
    cols = {_norm(c): c for c in nomes_colunas}
    achadas = [cols[k] for k in sorted(cols, key=len, reverse=True) if re.search(r'(^|_)' + re.escape(k) + r'($|_)', _norm(f))]
    if len(achadas) >= 1 and re.search(r'\b(sobe|cresce|aumenta|cai|desce|diminui)\b', fn) and len(achadas) == 1:
        return dict(tipo='tendência no tempo', coluna=achadas[0], texto=f, entendi=f'tendência no tempo: "{achadas[0]}" muda ao longo das linhas')
    if len(achadas) >= 2 and re.search(r'(junt|acompanha|ligad|relacion|depende|segue)', fn):
        return dict(tipo='relação entre colunas', a=achadas[0], b=achadas[1], texto=f, entendi=f'relação entre colunas: "{achadas[0]}" e "{achadas[1]}"')
    m = re.search(r'(maior|menor|mais|menos)', fn)
    if m and len(achadas) >= 2:
        return dict(tipo='maior / menor média por grupo', y=achadas[0], grupo=achadas[1], texto=f,
                    entendi=f'média por grupo: "{achadas[0]}" muda conforme "{achadas[1]}"')
    return dict(tipo=None, texto=f, entendi='não entendi; escolha um dos 7 tipos de pista', tipos=TIPOS)


# ---------------------------------------------------------------- testar (1 teste, à parte)
def testar(p, tab, embaralhamentos=999, semente=3):
    rng = np.random.default_rng(semente); m = int(embaralhamentos)
    cols = {c['nome']: c['valores'] for c in tab.colunas if c['tipo'] in ('numero', 'data', 'indice')}
    if p['tipo'] == 'fórmula':
        a = calcular(p['esquerda'], cols); b = calcular(p['direita'], cols)
        a = np.broadcast_to(a, (tab.n,)).astype(float); b = np.broadcast_to(b, (tab.n,)).astype(float)
        ok = np.isfinite(a) & np.isfinite(b); n = int(ok.sum()); a, b = a[ok], b[ok]
        igual = np.isclose(a, b, rtol=1e-6, atol=1e-9)
        obs = igual.mean(); nulo = [np.isclose(a, rng.permutation(b), rtol=1e-6, atol=1e-9).mean() for _ in range(m)]
        pv = p_embaralhado(obs, nulo)
        frase = f'{poucos_dados(n)}a fórmula fecha exata em {int(igual.sum())} de {n} linhas; em tabelas embaralhadas fecha em média {np.mean(nulo) * n:.1f}. ' \
                f'De cada 100 embaralhadas, {de_cada_100(pv)} fecham tanto.'
        if 0.5 <= obs < 1:
            frase += f' As linhas que não fecham ({", ".join(str(i + 2) for i in np.flatnonzero(~igual)[:10])}) podem ter uma variável fantasma (hipótese, nunca dado).'
        return dict(p=pv, n=n, frase=frase, estado='candidato' if pv < 0.01 else 'pista não confirmada')
    if p['tipo'] == 'relação entre colunas':
        a, b = cols[p['a']], cols[p['b']]; ok = np.isfinite(a) & np.isfinite(b); a, b = a[ok], b[ok]
        r = np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1]
        nulo = [abs(np.corrcoef(np.argsort(np.argsort(a)), rng.permutation(np.argsort(np.argsort(b))))[0, 1]) for _ in range(m)]
        pv = p_embaralhado(abs(r), nulo)
        frase = f'{poucos_dados(len(a))}"{p["a"]}" e "{p["b"]}" andam {"juntos" if r > 0 else "ao contrário"} com força {abs(r):.2f}. De cada 100 embaralhadas, {de_cada_100(pv)} mostram isso.'
        return dict(p=pv, n=int(len(a)), frase=frase, estado='candidato' if pv < 0.01 else 'pista não confirmada')
    if p['tipo'] == 'tendência no tempo':
        v = cols[p['coluna']]; ok = np.isfinite(v); y = v[ok]; t = np.arange(len(y))
        r = np.corrcoef(t, np.argsort(np.argsort(y)))[0, 1]
        nulo = [abs(np.corrcoef(t, rng.permutation(len(y)))[0, 1]) for _ in range(m)]
        pv = p_embaralhado(abs(r), nulo)
        frase = f'{poucos_dados(len(y))}"{p["coluna"]}" {"sobe" if r > 0 else "desce"} com força {abs(r):.2f}. De cada 100 embaralhadas, {de_cada_100(pv)} mostram isso (leituras vizinhas parecidas podem exagerar; a varredura completa desconta isso).'
        return dict(p=pv, n=int(len(y)), frase=frase, estado='candidato' if pv < 0.01 else 'pista não confirmada')
    if p['tipo'] == 'maior / menor média por grupo':
        y = cols[p['y']]; g = np.array(next(c['valores'] for c in tab.colunas if c['nome'] == p['grupo']), dtype=object)
        ok = np.isfinite(y); y, g = y[ok], g[ok]; grupos = [x for x in set(g) if (g == x).sum() >= 5]
        def est(yv): return max(abs(yv[g == x].mean() - yv[g != x].mean()) for x in grupos)
        obs = est(y); nulo = [est(rng.permutation(y)) for _ in range(m)]; pv = p_embaralhado(obs, nulo)
        frase = f'{poucos_dados(len(y))}a maior diferença de média de "{p["y"]}" entre os grupos de "{p["grupo"]}" é {obs:.4g}. De cada 100 embaralhadas, {de_cada_100(pv)} mostram tanto.'
        return dict(p=pv, n=int(len(y)), frase=frase, estado='candidato' if pv < 0.01 else 'pista não confirmada')
    raise ValueError('este tipo de pista ainda precisa de dados de sorteio (use a Fonte Mega) ou de uma escolha entre os 7 tipos')
