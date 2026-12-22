# -*- coding: utf-8 -*-
"""SUTIL · aprendizado pelo CONTRATO GEP V1 (biblioteca única gep.py da FORJA). Claude, 20/11/2026.
Arquivo: E:\\NERAEL_GEP\\sutil.gep.sqlite (NUCLEO_GEP_DIR muda a pasta só nos testes). O programa NUNCA escreve no cérebro (.ngb).
Regra do desenho V2 (documento de desenvolvimento, 16/11): SÓ O TIPO DE ACHADO VIRA NÓ (ex.: sutil:achado_atraso_eventos).
Nome de coluna e valor nunca viram nó. Variáveis por tipo: n_amostra, chance_acaso, testes_na_rodada, versao_nucleo,
estado, peso_inicial (cresce com N, cai com o acaso), confirmacoes_15, rejeicoes_doug.
Episódios: uso_programa (cada achado mostrado), douglas_feedback (é sorte / já sabia / não faz sentido / continua desconfiado),
simulacao_propria (régua do acaso).
O que muda com o aprendizado: o PESO de cada tipo de achado ordena a lista de achados (a estatística nunca muda).
Um fio só fala com o banco (sqlite não aceita fios misturados)."""
import os, sys, json, math, queue, threading

GEP_DIR = r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS'
NOTAS = {'e_sorte': (0.15, 'é sorte'), 'ja_sabia': (0.8, 'já sabia (é real e conhecido)'), 'nao_faz_sentido': (0.05, 'não faz sentido'),
         'desconfiado': (0.65, 'continua desconfiado (quer mais dados)')}
TIPOS = {'F1': 'repeticao_curta', 'F2': 'coocorrencia_rara', 'F3': 'intervalo_regular', 'F4': 'subgrupo_diferente', 'F5': 'tendencia_tempo',
         'F6': 'relacao_colunas', 'F7': 'formula_curta', 'F8': 'defeito_repetido', 'FANT': 'variavel_fantasma', 'M1': 'frequencia_dezena',
         'M2': 'par_junto', 'M3': 'ritmo_dezena', 'M4': 'atraso_eventos', 'P': 'pista_doug', 'FORMATO': 'formato_do_jogo'}


# estado guardado como número (a coluna valor do contrato é REAL): 1 passou · 0,5 quase · 0 não passou · 2 defeito · 0,8 candidato · 0,3 pista não confirmada
ESTADOS = {'passou': 1.0, 'quase': 0.5, 'nao': 0.0, 'defeito': 2.0, 'candidato': 0.8, 'pista não confirmada': 0.3}


def caminho_padrao():
    return os.path.join(os.environ.get('NUCLEO_GEP_DIR', r'E:\NERAEL_GEP'), 'sutil.gep.sqlite')


def tipo_de(achado):
    if (achado.get('extra') or {}).get('fantasma'): return TIPOS['FANT']
    if str(achado.get('familia', '')).startswith('COD:'): return 'codigo_' + achado['familia'][4:].replace(':', '_').lower()   # suspeita de lógica no código
    return TIPOS.get(achado.get('familia', 'P'), 'pista_doug')


def peso_inicial(n, q):
    return round(min(1.0, math.log10(max(n, 1) + 1) / 4) * (1 - min(max(q, 0.0), 1.0)), 4)


class Aprendiz(threading.Thread):
    def __init__(self, caminho=None, versao='1.0', versao_nucleo='?'):
        super().__init__(daemon=True)
        self.caminho = caminho or caminho_padrao(); self.versao = versao; self.versao_nucleo = versao_nucleo
        self.fila = queue.Queue(); self.ok = False; self.erro = ''; self._pronto = threading.Event()
        self.start(); self._pronto.wait(15)

    def run(self):
        try:
            if GEP_DIR not in sys.path: sys.path.insert(0, GEP_DIR)
            from gep import GEP
            self.g = GEP('sutil', self.caminho, versao_programa=self.versao, autor='sutil')
            self._semear(); self.ok = True
        except Exception as e:
            self.erro = f'{type(e).__name__}: {e}'
        self._pronto.set()
        while True:
            f, a, k, r = self.fila.get()
            if f is None: break
            try: r.put(('ok', f(*a, **k)))
            except Exception as e: r.put(('erro', f'{type(e).__name__}: {e}'))
        if self.ok:
            try: self.g.fechar()
            except Exception: pass

    def _chamar(self, f, *a, **k):
        if not self.ok: raise RuntimeError('aprendizado desligado: ' + (self.erro or 'iniciando'))
        r = queue.Queue(); self.fila.put((f, a, k, r)); tipo, v = r.get(timeout=60)
        if tipo == 'erro': raise ValueError(v)
        return v

    def fechar(self):
        self.fila.put((None, None, None, None)); self.join(10)

    # ------------------------------------------------------------ estrutura (infraestrutura, não é aprendizado)
    def _semear(self):
        g, ci = self.g, 'claude_infraestrutura'
        if g.con.execute("SELECT 1 FROM gep_nos WHERE id='sutil:achado_formula_curta'").fetchone(): return
        with g.lote():
            for t in TIPOS.values():
                nid = g.no(f'achado_{t}', f'tipo de achado: {t.replace("_", " ")}', tipo='padrao', camada='tipos_de_achado', origem=ci)
                g.variavel(f'{t}__peso', 1.0, 0.3, 2.0, 'x', de=nid, origem=ci)
            r1 = g.no('regra_acaso', 'chance de acaso por embaralhamento p=(b+1)/(m+1), nunca zero', tipo='regra', camada='regras', origem=ci)
            r2 = g.no('regra_muitos_testes', 'ajuste pelo número de testes (Benjamini-Hochberg, 5%)', tipo='regra', camada='regras', origem=ci)
            g.no('regra_poucos_dados', 'toda frase começa com "Poucos dados (N):" quando há menos de 200 linhas', tipo='regra', camada='regras', origem=ci)
            g.no('regra_fantasma', 'variável fantasma é hipótese, nunca dado; só vale se prever linhas novas', tipo='regra', camada='regras', origem=ci)
            g.no('regra_mega', 'Mega: régua são Megas simuladas (sorteio justo); achado da Mega nunca é palpite de jogo', tipo='regra', camada='regras', origem=ci)
            g.no('regra_so_tipo_vira_no', 'só o tipo de achado vira nó; nome de coluna e valor nunca', tipo='regra', camada='regras', origem=ci)
            g.aresta(r2, r1, 'usa', 1.0, origem=ci)
            g.aresta('sutil:achado_variavel_fantasma', 'sutil:achado_formula_curta', 'parte_de', 1.0, origem=ci)
            g.aresta('sutil:achado_formato_do_jogo', 'sutil:regra_mega', 'usa', 1.0, origem=ci)

    def _var(self, nome, padrao=None):
        r = self.g.con.execute('SELECT valor FROM gep_variaveis WHERE nome=?', (nome,)).fetchone()
        return r[0] if r else padrao

    # ------------------------------------------------------------ uso
    def _registrar(self, achados, testes, origem):
        g = self.g; mapa = {}
        with g.lote():
            for a in achados:
                t = tipo_de(a); nid = f'sutil:achado_{t}'
                if not g.con.execute('SELECT 1 FROM gep_nos WHERE id=?', (nid,)).fetchone():
                    g.no(f'achado_{t}', f'tipo de achado: {t}', tipo='padrao', camada='tipos_de_achado', origem='claude_infraestrutura')
                q = float(a.get('q', a.get('p', 1.0)))
                for nome, v in (('n_amostra', int(a.get('n', 0))), ('chance_acaso', round(q, 6)), ('testes_na_rodada', int(testes)),
                                ('versao_nucleo', float(self.versao_nucleo)), ('estado', ESTADOS.get(a.get('estado', ''), -1.0)),
                                ('peso_inicial', peso_inicial(int(a.get('n', 0)), q))):
                    g.variavel(f'{t}__{nome}', v, de=nid, origem=origem)
                regras = ['sutil:regra_acaso', 'sutil:regra_muitos_testes'] + (['sutil:regra_poucos_dados'] if a.get('n', 0) < 200 else []) + \
                         (['sutil:regra_fantasma'] if t == 'variavel_fantasma' else []) + (['sutil:regra_mega'] if str(a.get('familia', '')).startswith('M') else [])
                mapa[a['id']] = g.episodio(entrada=f"{t} · N={a.get('n')} · acaso {q:.4f} · {int(testes)} testes · estado {a.get('estado')}",
                                           nos=[nid] + regras, origem=origem)
        return mapa

    def registrar(self, achados, testes, origem='uso_programa'):
        return self._chamar(self._registrar, achados, testes, origem)

    def _feedback(self, episodio, tipo):
        g = self.g
        if tipo not in NOTAS: raise ValueError('retorno desconhecido')
        r = g.con.execute('SELECT nos FROM gep_episodios WHERE id=?', (episodio,)).fetchone()
        if not r: raise ValueError('episódio não existe')
        nota, texto = NOTAS[tipo]
        g.feedback(episodio, nota, texto, origem='douglas_feedback')
        nos = json.loads(r[0]); t = next((n.split('achado_', 1)[1] for n in nos if ':achado_' in n), None)
        if t:
            atual = float(self._var(f'{t}__peso', 1.0)); novo = max(0.3, min(2.0, atual + (nota - 0.5) * 0.2))
            g.variavel(f'{t}__peso', round(novo, 4), 0.3, 2.0, 'x', de=f'sutil:achado_{t}', origem='douglas_feedback')
            if nota < 0.5:
                g.variavel(f'{t}__rejeicoes_doug', int(self._var(f'{t}__rejeicoes_doug', 0) or 0) + 1, de=f'sutil:achado_{t}', origem='douglas_feedback')
        return dict(nota=nota, texto=texto, tipo=t)

    def feedback(self, episodio, tipo):
        return self._chamar(self._feedback, episodio, tipo)

    def confirmacao_15(self, tipo_achado, confirmou):
        def f():
            nome = f'{tipo_achado}__confirmacoes_15'
            if confirmou: self.g.variavel(nome, int(self._var(nome, 0) or 0) + 1, de=f'sutil:achado_{tipo_achado}', origem='uso_programa')
            return True
        return self._chamar(f)

    def replicacao_f6(self, registros):
        """Mantém eventos de replicação separados da avaliação humana e do peso oficial."""
        def f():
            g=self.g; nid='sutil:achado_'+TIPOS['F6']
            with g.lote():
                for row in registros:
                    ep=g.episodio(entrada='F6 · verificação em amostra externa',
                                  nos=[nid, 'sutil:regra_poucos_dados'], origem='replicacao_r04')
                    g.feedback(ep, 1.0 if row['replicou'] else 0.0,
                               'replicou' if row['replicou'] else 'não replicou neste lote',
                               origem='replicacao_r04')
            return len(registros)
        return self._chamar(f)

    def pesos(self):
        """peso por família (o tipo de achado da família)."""
        return self._chamar(lambda: {f: float(self._var(f'{t}__peso', 1.0)) for f, t in TIPOS.items()})

    def grafo(self):
        def f():
            c = self.g.con
            nos = [dict(id=i, texto=t, tipo=tp, camada=cm) for i, t, tp, cm in c.execute('SELECT id,texto,tipo,camada FROM gep_nos ORDER BY id').fetchall()]
            ar = [dict(de=a, para=b, tipo=t, peso=round(p, 3), usos=u, sucessos=s, falhas=fl) for a, b, t, p, u, s, fl in
                  c.execute('SELECT de,para,tipo,peso,usos,sucessos,falhas FROM gep_arestas').fetchall()]
            vs = [dict(nome=n, valor=v) for n, v in c.execute('SELECT nome, valor FROM gep_variaveis ORDER BY nome').fetchall()]
            eps = c.execute("SELECT origem, COUNT(*) FROM gep_episodios GROUP BY origem").fetchall()
            return dict(nos=nos, arestas=ar, variaveis=vs, episodios=dict(eps), arquivo=self.caminho)
        return self._chamar(f)

    def resumo(self):
        def f():
            c = self.g.con
            d = {t: c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ('gep_nos', 'gep_arestas', 'gep_variaveis', 'gep_episodios')}
            d['arquivo'] = self.caminho; return d
        return self._chamar(f)

    def regua(self, resultado):
        """régua do acaso: episódio de simulacao_propria com nota = 1 − 5 × (o que passar da meta de 5%)."""
        def f():
            g = self.g
            nid = g.no('regua_acaso', 'régua do acaso: o programa prova que não inventa achados', tipo='procedimento', camada='regua', origem='claude_infraestrutura')
            ep = g.episodio(entrada=json.dumps(resultado, ensure_ascii=False)[:600], nos=[nid, 'sutil:regra_acaso', 'sutil:regra_muitos_testes'], origem='simulacao_propria')
            taxa = max([float(v) for k, v in resultado.items() if k.endswith('_taxa')] or [0])
            g.feedback(ep, max(0.0, min(1.0, 1.0 - max(0.0, taxa - 0.05) * 5)), f'pior taxa de falsos {taxa:.1%}', origem='simulacao_propria')
            return ep
        return self._chamar(f)
