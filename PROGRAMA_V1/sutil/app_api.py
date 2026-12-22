# -*- coding: utf-8 -*-
"""SUTIL · o que a janela pede (Claude, 20/11/2026). Uma classe guarda a tabela da vez, a última análise e as configurações.
Tudo que é gravado fica em PROGRAMA_V1\\DADOS e PROGRAMA_V1\\SAIDA (disco E:) e no grafo E:\\NERAEL_GEP\\sutil.gep.sqlite."""
import os, json, glob, sqlite3, threading, time, csv, hashlib
import numpy as np
from . import VERSAO
from .acaso import VERSAO_NUCLEO
from .leitor import ler_texto, ler_arquivo
from .analise import analisar
from . import mega as MG, pista as PI, ponte15, regua as RG
from .gep_sutil import Aprendiz, NOTAS

PASTA_MEGA = r'D:\PROGRAMAS\MY_AI\MEGA SENA\Machine_Learning_MEGA\Machine_Learning_3\Machine_Learning_3\Machine_Learning_2'
FONTE_MEGA = os.path.join(PASTA_MEGA, 'dados_sena', 'saida_tratada.xlsx')
ENTRADA_PROGRAMAS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'ENTRADA_DOS_PROGRAMAS')
AVISO_MEGA = ('Sorteio da Mega é aleatório. Um achado aqui NUNCA é palpite de jogo: o passado não muda a chance do próximo sorteio '
              '(cada aposta de 6 dezenas continua com 1 chance em 50.063.860).')
PADRAO_CFG = dict(embaralhamentos=9999, simulacoes_mega=199, ajuste='BH', sem_aprender=False, inicio_mega=MG.INICIO_PADRAO, fim_mega=MG.FIM_PADRAO)


def _limpo(x):
    """deixa o resultado pronto para JSON (tira arrays numpy)."""
    if isinstance(x, dict): return {k: _limpo(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [_limpo(v) for v in x]
    if isinstance(x, np.ndarray): return _limpo(x.tolist())
    if isinstance(x, (np.floating,)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, float) and not np.isfinite(x): return None
    return x


class Sutil:
    def __init__(self, dados, saida):
        self.dados, self.saida = dados, saida
        os.makedirs(dados, exist_ok=True); os.makedirs(saida, exist_ok=True)
        self.cfg = dict(PADRAO_CFG, **self._ler('config.json', {}))
        self.ap = Aprendiz(versao=VERSAO, versao_nucleo=VERSAO_NUCLEO)
        self.tab = None; self.fonte = ''; self.ultima = None; self.assinatura_replica = None; self.episodios = {}; self.mega = None
        self.trava = threading.Lock(); self.regua_estado = self._ler('regua.json', None); self.regua_rodando = False

    # ------------------------------------------------------------ arquivos do programa
    def _ler(self, nome, padrao):
        try: return json.load(open(os.path.join(self.dados, nome), encoding='utf-8'))
        except Exception: return padrao

    def _gravar(self, nome, obj):
        c = os.path.join(self.dados, nome); tmp = c + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(_limpo(obj), f, ensure_ascii=False, indent=1)
        os.replace(tmp, c)

    def aprende(self):
        return self.ap.ok and not self.cfg.get('sem_aprender')

    # ------------------------------------------------------------ telas
    def inicio(self):
        hist = self._ler('historico.json', {})
        ult = sorted(hist.values(), key=lambda h: h.get('quando', ''), reverse=True)[:6]
        g = self.ap.resumo() if self.ap.ok else {'erro': self.ap.erro}
        return _limpo(dict(versao=VERSAO, nucleo=VERSAO_NUCLEO, ultimas=ult, grafo=g, regua=self.regua_estado, ponte=ponte15.estado(),
                           tem_tabela=self.tab is not None, fonte=self.fonte))

    def entrada(self, texto=None, caminho=None, origem_texto=''):
        with self.trava:
            t = ler_arquivo(caminho) if caminho else ler_texto(texto or '', 'colado')
            self.tab, self.fonte = t, (caminho or ('colado: ' + (origem_texto or 'sem origem')))
            prev = []
            for i in range(min(8, t.n)):
                prev.append([c['valores'][i] for c in t.colunas])     # pessoal já virou código (C01, C02...)
            return _limpo(dict(resumo=t.resumo(), previa=prev))

    def trocar_tipo(self, coluna, tipo):
        if self.tab is None: raise ValueError('cole ou abra uma tabela primeiro')
        c = next((c for c in self.tab.colunas if c['nome'] == coluna), None)
        if c is None: raise ValueError('coluna não existe')
        if tipo == 'texto':
            c.update(tipo='texto', valores=[str(b).strip() for b in c['bruto']]); c['distintos'] = len(set(c['valores'])); c['nota'] = 'texto (corrigido por você)'
        elif tipo == 'fora': c.update(tipo='pessoal', nota='fora da análise (corrigido por você)')
        else: raise ValueError('tipo aceito: texto ou fora')
        return _limpo(dict(resumo=self.tab.resumo()))

    def analisar(self):
        if self.tab is None: raise ValueError('cole ou abra uma tabela primeiro')
        pesos = self.ap.pesos() if self.ap.ok else {}
        r = analisar(self.tab, self.cfg['embaralhamentos'], pesos_familia=pesos, ajuste=self.cfg['ajuste'])
        r['fonte'] = self.fonte
        self._memoria_e_historico(r, [x for x in r['passaram'] + r['defeitos'] + r['quase']])
        self.ultima = r; self.mega = None
        self.assinatura_replica = tuple((c['nome'],c['tipo']) for c in self.tab.colunas)
        return _limpo(r)

    def triagem_replica(self, texto_externo=None, aprender=False, policy='native'):
        from . import replicacao as R
        from .analise import impressao
        tab, ultima = self.tab, self.ultima
        if (tab is None or ultima is None or ultima.get('impressao')!=impressao(tab) or self.mega is not None
                or self.assinatura_replica!=tuple((c['nome'],c['tipo']) for c in tab.colunas)):

            raise ValueError('Analise primeiro a tabela atual, fora da bancada Mega.')
        path=os.path.join(self.dados,'replicacao_r04.sqlite')
        # Learn/review scores are available for comparison only; neither replaces the native ranking.
        result=R.ranking(tab,ultima,path,policy=policy)
        feedback=[]
        if texto_externo is not None and (not isinstance(texto_externo,str) or len(texto_externo)>200000):
            raise ValueError('Replicação exige uma tabela colada de até 200 mil caracteres.')
        if aprender and (texto_externo is None or self.cfg.get('sem_aprender')):
            raise ValueError('Aprender exige tabela externa explícita e aprendizado habilitado.')
        written=[]; gep_output={'estado':'sem_escrita'}
        if texto_externo is not None:
            external=ler_texto(texto_externo,'replicação R04')
            rounds=int(ultima['embaralhamentos'])
            if not 199<=rounds<=9999:
                raise ValueError('Para replicar sem mudar o controle original, rode a descoberta com 199–9999 embaralhamentos.')
            feedback=R.validate(tab,ultima,external,rounds=rounds,adjust=ultima['ajuste'])
            if aprender:
                written=R.store_feedback(path,feedback)
                if self.ap.ok and written:
                    try:
                        count=self.ap.replicacao_f6(written)
                        gep_output={'estado':'nativo','episodios':count}
                    except Exception:
                        gep_output={'estado':'erro_no_gep; memória local preservada'}
                elif written: gep_output={'estado':'GEP externo indisponível; memória local preservada'}
        return _limpo({'politica':policy,'achados_f6':result,'replicacao':feedback,'novos':len(written),
                       'gep':gep_output,'promovido':False,
                       'limite':'Somente ordem de revisão. Valores p/q e controles nativos inalterados.'})

    def _memoria_e_historico(self, r, achados):
        mem = self._ler('memoria.json', {})
        for a in achados:
            m = mem.get(a['id'], {})
            if m.get('sorte'): a['ja_disse'] = f"você já disse que é sorte ({m['sorte']} vez{'es' if m['sorte'] > 1 else ''})"
        if self.aprende():
            try: self.episodios.update(self.ap.registrar(r['passaram'] + r['defeitos'], r['testes']))
            except Exception as e: r['registro'].append(f'aviso: grafo não gravou ({e})')
        else:
            r['registro'].append('analisar sem aprender: nada foi ao grafo')
        hist = self._ler('historico.json', {}); chave = r.get('impressao') or r.get('chave', '')
        antes = hist.get(chave)
        if antes: r['ja_vista'] = f"Esta tabela já foi vista em {antes['quando']}: antes {antes['passaram']} achados passaram; agora {len(r['passaram'])}."
        hist[chave] = dict(quando=time.strftime('%d/%m %H:%M'), fonte=r.get('fonte', ''), testes=r['testes'], passaram=len(r['passaram']), linhas=r.get('linhas'))
        self._gravar('historico.json', hist)

    def feedback(self, aid, tipo):
        if tipo not in NOTAS: raise ValueError('retorno desconhecido')
        mem = self._ler('memoria.json', {}); m = mem.setdefault(aid, {})
        if NOTAS[tipo][0] < 0.5: m['sorte'] = m.get('sorte', 0) + 1
        else: m['real'] = m.get('real', 0) + 1
        self._gravar('memoria.json', mem)
        out = dict(memoria=m)
        if self.aprende() and aid in self.episodios:
            out['grafo'] = self.ap.feedback(self.episodios[aid], tipo)
        return out

    # ------------------------------------------------------------ Mega
    def fonte_mega(self):
        arqs = []
        for sub in ('dados_sena', 'Dados_mega_formulas', 'dados_lua'):
            for c in sorted(glob.glob(os.path.join(PASTA_MEGA, sub, '*'))):
                if os.path.isfile(c):
                    nota = 'fonte limpa (usada)' if c == FONTE_MEGA else ('VAZA a dezena do próprio sorteio: fora' if 'COMPLETO' in c else
                                                                         ('vazio: ignorado' if os.path.getsize(c) == 0 else 'só leitura'))
                    arqs.append(dict(arquivo=os.path.relpath(c, PASTA_MEGA), tamanho=os.path.getsize(c), nota=nota))
        return dict(pasta=PASTA_MEGA, fonte=FONTE_MEGA, existe=os.path.exists(FONTE_MEGA), arquivos=arqs[:60], aviso=AVISO_MEGA,
                    inicio=self.cfg['inicio_mega'], fim=self.cfg['fim_mega'])

    def analisar_mega(self, inicio=None, fim=None, pista=None):
        conc, S = MG.ler_mega(FONTE_MEGA)
        pp = None
        if pista:
            p = PI.entender(pista, mega=True)
            if p['tipo'] != 'atraso entre eventos': raise ValueError('na Mega, a pista aceita hoje é do tipo "quando sai a X, a Y volta em A a B concursos"')
            pp = dict(x=p['x'], y=p['y'], a=p['a'], b=p['b'], texto=pista)
        ini = int(inicio or self.cfg['inicio_mega']); fi = int(fim or self.cfg['fim_mega'])
        r = MG.varrer(conc, S, ini, fi, simulacoes=self.cfg['simulacoes_mega'], pista=pp)
        r['fonte'] = FONTE_MEGA; r['aviso'] = AVISO_MEGA; r['chave'] = f'mega:{ini}-{fi}'; r['ultimo_concurso'] = int(conc[-1])
        for t in r['passaram'] + r['quase']:
            t['id'] = 'm' + hashlib.sha1(t['titulo'].encode('utf-8')).hexdigest()[:10]
        self._memoria_e_historico(r, r['passaram'] + r['quase'])
        if pp and self.aprende():
            pr = dict(r['pista'], familia='P', id='pista', titulo='pista do doug', n=r['pista']['casos'], q=r['pista']['p'])
            try: self.episodios.update(self.ap.registrar([pr], 1))
            except Exception as e: r['registro'].append(f'aviso: a pista não foi ao grafo ({e})')
        self.mega = dict(r, pista_parametros=pp, inicio=ini, fim=fi); self.ultima = None
        return _limpo(r)

    # ------------------------------------------------------------ pista
    def pista_entender(self, frase):
        nomes = [c['nome'] for c in self.tab.colunas] if self.tab else []
        return PI.entender(frase, nomes, mega=self.tab is None)

    def pista_testar(self, frase):
        if self.tab is None:
            return self.analisar_mega(pista=frase).get('pista')
        p = PI.entender(frase, [c['nome'] for c in self.tab.colunas])
        if not p.get('tipo'): return p
        r = PI.testar(p, self.tab, min(self.cfg['embaralhamentos'], 1999)); r['entendi'] = p['entendi']
        return _limpo(r)

    # ------------------------------------------------------------ ponte com o 15
    def ao15(self):
        if self.mega:
            m = self.mega
            pac = ponte15.montar(FONTE_MEGA, [dict(nome='d1..d6', tipo='sorteio')], m['passaram'], m['testes'],
                                 dict(tipo='mega', inicio=m['inicio'], fim=m['fim'], simulacoes=self.cfg['simulacoes_mega'], pista_parametros=m['pista_parametros']),
                                 VERSAO_NUCLEO, pista=m.get('pista'))
        elif self.ultima:
            u = self.ultima; ref = self.fonte if os.path.isfile(self.fonte) else ''
            pac = ponte15.montar(ref, [dict(nome=c['nome'], tipo=c['tipo']) for c in self.tab.colunas], u['passaram'] + u['quase'], u['testes'],
                                 dict(tipo='tabela', impressao=u['impressao'], linhas=u['linhas']), VERSAO_NUCLEO)
        else: raise ValueError('faça uma análise primeiro')
        return _limpo(dict(ponte15.enviar(pac), estado=ponte15.estado()))

    def estado15(self):
        return _limpo(ponte15.estado())

    # ------------------------------------------------------------ treino com outros programas (só leitura)
    def treino(self):
        tabs = [dict(arquivo=os.path.relpath(c, ENTRADA_PROGRAMAS), caminho=c, tamanho=os.path.getsize(c))
                for c in sorted(glob.glob(os.path.join(ENTRADA_PROGRAMAS, '*', '*.csv')))]
        geps = []
        for c in sorted(glob.glob(r'E:\NERAEL_GEP\*.gep.sqlite')):
            if os.path.basename(c).startswith('sutil'): continue
            try:
                con = sqlite3.connect(f'file:{c}?mode=ro', uri=True, timeout=1)
                geps.append(dict(arquivo=os.path.basename(c), nos=con.execute('SELECT COUNT(*) FROM gep_nos').fetchone()[0],
                                 episodios=con.execute('SELECT COUNT(*) FROM gep_episodios').fetchone()[0]))
                con.close()
            except Exception as e:
                geps.append(dict(arquivo=os.path.basename(c), erro=str(e)[:80]))
        return dict(tabelas=tabs, geps=geps)

    def abrir_treino(self, caminho):
        if not os.path.realpath(caminho).startswith(os.path.realpath(ENTRADA_PROGRAMAS)): raise ValueError('só arquivos da pasta ENTRADA_DOS_PROGRAMAS')
        return self.entrada(caminho=caminho)

    # ------------------------------------------------------------ régua, grafo, relatório, configurações
    def regua(self, rapida=True):
        if self.regua_rodando: return dict(rodando=True)
        def tarefa():
            self.regua_rodando = True
            try:
                r = RG.rodar(*((20, 10, 15, 199) if rapida else (60, 20, 40, 499)), aprendiz=self.ap if self.aprende() else None)
                self.regua_estado = r; self._gravar('regua.json', r)
            finally: self.regua_rodando = False
        threading.Thread(target=tarefa, daemon=True).start()
        return dict(rodando=True)

    def regua_ver(self):
        return _limpo(dict(rodando=self.regua_rodando, ultima=self.regua_estado))

    def grafo(self):
        return _limpo(self.ap.grafo()) if self.ap.ok else dict(erro=self.ap.erro)

    def exportar(self):
        r = self.ultima or self.mega
        if not r: raise ValueError('faça uma análise primeiro')
        nome = time.strftime('%Y%m%d_%H%M%S') + ('_mega' if self.mega else '_tabela')
        pasta = os.path.join(self.saida, nome); os.makedirs(pasta, exist_ok=True)
        L = ['# SUTIL · relatório', '', f"Fonte: {r.get('fonte', '')}", f"Testes feitos: {r['testes']} · núcleo de acaso v{VERSAO_NUCLEO} · ajuste {self.cfg['ajuste']}", '']
        if self.mega: L += [AVISO_MEGA, '']
        for titulo, lista in (('Passaram o ajuste', r['passaram']), ('Defeitos de dado', r.get('defeitos', [])), ('Quase (não passaram)', r['quase'])):
            L.append(f'## {titulo}'); L += [f"- {x['frase_final']}" for x in lista] or ['- nenhum']; L.append('')
        if r.get('formato'): L += ['## Formato do jogo (não é padrão)'] + [f"- {f['frase']}" for f in r['formato']] + ['']
        if r.get('pista'): L += ['## Sua pista (testada à parte)', f"- {r['pista']['frase']}", '']
        if r.get('fora_do_teto'): L += ['## Ficaram de fora da lista (todos contaram no ajuste)'] + [f'- {x}' for x in r['fora_do_teto']] + ['']
        L += ['## Como foi feito'] + [f'- {x}' for x in r['registro']]
        open(os.path.join(pasta, 'relatorio.md'), 'w', encoding='utf-8').write('\n'.join(L))
        with open(os.path.join(pasta, 'achados.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f, delimiter=';'); w.writerow(['familia', 'titulo', 'N', 'p', 'q', 'estado', 'frase'])
            for x in r['passaram'] + r.get('defeitos', []) + r['quase']:
                w.writerow([_seguro(v) for v in (x.get('familia'), x.get('titulo'), x.get('n'), f"{x.get('p', 0):.6g}", f"{x.get('q', 0):.6g}", x.get('estado'), x.get('frase_final'))])
        # PLANO-MELHORIAS-2026-12-21: saída no contrato comum MRC/MRCF (padroes-v1) para o Nerael comparar generalista x especialista
        with open(os.path.join(pasta, 'saida_padrao.json'), 'w', encoding='utf-8') as f:
            json.dump(_limpo(saida_padrao(r, self.mega is not None)), f, ensure_ascii=False, indent=1)
        return dict(pasta=pasta, arquivos=['relatorio.md', 'achados.csv', 'saida_padrao.json'])

    def codigo(self, pasta, so_raiz=True):
        """varre o código de um programa (só lê) e grava suspeitas.md / suspeitas.json em SAIDA."""
        from .codigo import varrer, relatorio_md
        if not os.path.isdir(pasta): raise ValueError('pasta não existe: ' + pasta)
        r = varrer(pasta, so_raiz)
        destino = os.path.join(self.saida, 'codigo_' + os.path.basename(os.path.normpath(pasta)).replace(' ', '_')[:40] + time.strftime('_%Y%m%d_%H%M%S'))
        os.makedirs(destino, exist_ok=True)
        with open(os.path.join(destino, 'suspeitas.json'), 'w', encoding='utf-8') as f: json.dump(r, f, ensure_ascii=False, indent=1)
        with open(os.path.join(destino, 'suspeitas.md'), 'w', encoding='utf-8') as f: f.write(relatorio_md(r))
        if self.aprende():
            tipos = {}
            for s in r['suspeitas']: tipos.setdefault(s['regra'], []).append(s)
            try: self.ap.registrar([dict(familia='COD:' + k, id='cod_' + k, titulo=k, n=len(v), q=0.0, estado='candidato') for k, v in tipos.items()], len(r['suspeitas']))
            except Exception as e: r['registro'].append(f'aviso: grafo não gravou ({e})')
        r['pasta_relatorio'] = destino; r['suspeitas'] = r['suspeitas'][:400]
        return _limpo(r)

    def config(self, novo=None):
        if novo:
            for k, v in novo.items():
                if k not in PADRAO_CFG: continue
                if k == 'embaralhamentos': v = int(min(max(int(v), 99), 99999))
                if k == 'simulacoes_mega': v = int(min(max(int(v), 49), 9999))
                if k == 'ajuste' and v not in ('BH', 'Bonferroni'): continue
                if k in ('inicio_mega', 'fim_mega'): v = int(v)
                if k == 'sem_aprender': v = bool(v)
                self.cfg[k] = v
            self._gravar('config.json', self.cfg)
        return dict(self.cfg)

    def restaurar(self):
        self.cfg = dict(PADRAO_CFG); self._gravar('config.json', self.cfg); return dict(self.cfg)


def _seguro(v):
    """proteção contra injeção no Excel: célula que começa com = + - @ ganha apóstrofo."""
    s = '' if v is None else str(v)
    return "'" + s if s[:1] in ('=', '+', '-', '@', '\t', '\r') else s


def saida_padrao(r, mega=False):
    """Contrato comum MRC/MRCF 'padroes-v1' (PLANO-MELHORIAS-2026-12-21). Só reorganiza o que a análise já produziu."""
    if mega:
        d = r.get('descoberta') or [None, None, 0]
        tamanho = int(d[2] or 0) + int(r.get('guardada') or 0)
    else:
        tamanho = r.get('linhas')
    achados = []
    for grupo, lista in (('passou', r.get('passaram', [])), ('defeito_de_dado', r.get('defeitos', [])), ('quase', r.get('quase', []))):
        for x in lista:
            achados.append(dict(grupo=grupo, familia=x.get('familia'), titulo=x.get('titulo'), n=x.get('n'),
                                p=x.get('p'), q=x.get('q'), estado=x.get('estado'), frase=x.get('frase_final')))
    return dict(contrato='padroes-v1', produtor='MRCF', especialidade='amostras pequenas / micropadroes',
                tipo_entrada='mega' if mega else 'tabela', origem=r.get('fonte', ''), data=time.strftime('%Y-%m-%dT%H:%M:%S'),
                tamanho_amostra=tamanho, testes=r.get('testes'), ajuste=r.get('ajuste'),
                confianca=dict(metodo='q (fdr) por achado; passou = sobreviveu ao ajuste de multiplos testes',
                               passaram=len(r.get('passaram', [])), quase=len(r.get('quase', []))),
                padroes_achados=achados)
