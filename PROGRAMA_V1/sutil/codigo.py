# -*- coding: utf-8 -*-
"""SUTIL + MCR para PROGRAMAÇÃO: varre a pasta de um programa inteira e devolve SUSPEITAS DE LÓGICA (arquivo, linha, motivo).
Claude, 20/11/2026, pedido do doug. Só lê o código: nada é executado, nada é alterado na pasta varrida.
Duas camadas, como os dois programas:
  · MIÚDO (SUTIL): em cada arquivo, detalhes que passam despercebidos — nome que não existe, ramo if/else igual, condição repetida no elif,
    comparação consigo mesmo, erro engolido em silêncio, código que nunca roda, chave repetida no dicionário, laço sem saída…
    e a "quase cópia": duas funções iguais menos um pedacinho (muitas vezes é o erro de digitação de uma delas).
  · MASSA (MCR): o projeto todo de uma vez, sem limite de contexto — chamada com número errado de argumentos para função de outro arquivo,
    a mesma função com corpos diferentes em vários arquivos (cópias que divergiram), caminho fixo que não existe no disco, função nunca usada.
Força: alta (quase certo que é erro) · média (vale olhar) · baixa (limpeza).
Uso: python sutil_cmd.py codigo <pasta> [--so-raiz] [--max-arquivos 3000]"""
import ast, os, re, io, json, time, hashlib, difflib, tokenize
from collections import defaultdict

PULAR = re.compile(r'(\\|/)(\.venv|venv|env|site-packages|node_modules|__pycache__|\.git|dist|build|\.codex[^\\/]*|_?backup[^\\/]*|bkp|BACKUP[^\\/]*|MATERIAL_BASE)(\\|/|$)', re.I)
FORCA = {'alta': 0, 'media': 1, 'baixa': 2}
CAMINHO_WIN = re.compile(r'^[A-Za-z]:\\[^<>"|?*\n]{3,}$')
BUILTINS_RUINS = {'list', 'dict', 'str', 'id', 'type', 'input', 'max', 'min', 'sum', 'len', 'open', 'file', 'format', 'filter', 'map', 'range', 'set', 'tuple'}


def _s(a, linha, regra, forca, motivo, trecho=''):
    return dict(arquivo=a, linha=int(linha), regra=regra, forca=forca, motivo=motivo, trecho=trecho.strip()[:160])


def _linha(texto, n):
    ls = texto.splitlines(); return ls[n - 1] if 0 < n <= len(ls) else ''


# ------------------------------------------------------------------ miúdo, arquivo por arquivo (Python)
PYFLAKES = {'UndefinedName': ('alta', 'nome usado sem existir: essa linha dá erro (NameError) quando rodar'),
            'UndefinedLocal': ('alta', 'variável local usada antes de receber valor'),
            'UndefinedExport': ('alta', 'nome no __all__ que não existe'),
            'DuplicateArgument': ('alta', 'argumento repetido na mesma função'),
            'MultiValueRepeatedKeyLiteral': ('alta', 'chave repetida no dicionário: o primeiro valor some sem aviso'),
            'MultiValueRepeatedKeyVariable': ('alta', 'chave repetida no dicionário: o primeiro valor some sem aviso'),
            'RedefinedWhileUnused': ('media', 'definido duas vezes; a primeira versão nunca é usada (qual das duas é a certa?)'),
            'IsLiteral': ('media', '"is" comparando com número ou texto: use == (com "is" pode dar falso mesmo sendo igual)'),
            'PercentFormatMissingArgument': ('alta', 'texto com % pede mais valores do que recebe'),
            'PercentFormatExtraNamedArguments': ('media', 'texto com % recebe valores que não usa'),
            'StringDotFormatMissingArgument': ('alta', '.format() pede um valor que não foi passado'),
            'UnusedVariable': ('baixa', 'variável recebe valor e nunca é usada (sobra de conta ou nome trocado?)'),
            'FStringMissingPlaceholders': ('baixa', 'f-string sem nada para trocar'),
            'ReturnOutsideFunction': ('alta', 'return fora de função')}


def _pyflakes(caminho, texto, rel):
    out = []
    try:
        from pyflakes import api as pf, reporter as rp
    except Exception:
        return out

    class R(rp.Reporter):
        def __init__(s): pass
        def unexpectedError(s, f, m): pass
        def syntaxError(s, f, msg, ln, off, txt): out.append(_s(rel, ln or 1, 'sintaxe', 'alta', f'o arquivo não compila: {msg}', txt or ''))
        def flake(s, m):
            nome = type(m).__name__
            if nome in PYFLAKES:
                f, mot = PYFLAKES[nome]
                if nome == 'UndefinedName' and m.message_args and m.message_args[0] in ('__file__', 'unicode', 'long', 'raw_input', 'xrange', 'basestring', 'WindowsError', 'reload', 'execfile', 'file'): return
                out.append(_s(rel, m.lineno, 'pyflakes:' + nome, f, f'{mot} ({m.message % m.message_args})', _linha(texto, m.lineno)))
    pf.check(texto, caminho, R())
    return out


def _corpo(b):
    return ast.dump(ast.Module(body=b, type_ignores=[]), annotate_fields=False) if b else ''


class Miudo(ast.NodeVisitor):
    def __init__(s, rel, texto):
        s.rel, s.texto, s.out = rel, texto, []

    def add(s, no, regra, forca, motivo):
        s.out.append(_s(s.rel, getattr(no, 'lineno', 1), regra, forca, motivo, _linha(s.texto, getattr(no, 'lineno', 1))))

    def visit_If(s, no):
        if no.orelse and not (len(no.orelse) == 1 and isinstance(no.orelse[0], ast.If)) and _corpo(no.body) == _corpo(no.orelse):
            s.add(no, 'ramos_iguais', 'alta', 'o "se" e o "senão" fazem exatamente a mesma coisa: a condição não decide nada')
        conds, atual = [ast.dump(no.test)], no
        while len(atual.orelse) == 1 and isinstance(atual.orelse[0], ast.If):
            atual = atual.orelse[0]; d = ast.dump(atual.test)
            if d in conds: s.add(atual, 'elif_repetido', 'alta', 'esta condição já foi testada num "if/elif" acima: este ramo nunca roda')
            conds.append(d)
        s.generic_visit(no)

    def visit_Compare(s, no):
        if len(no.ops) == 1 and ast.dump(no.left) == ast.dump(no.comparators[0]) and not isinstance(no.left, ast.Constant):
            tem_chamada = any(isinstance(n, ast.Call) for n in ast.walk(no.left))          # f() > f(): pode mudar entre as chamadas
            if not tem_chamada and not isinstance(no.ops[0], (ast.NotEq, ast.Eq)):          # x != x é o teste de NaN: deixa passar
                s.add(no, 'compara_consigo', 'alta', 'compara uma coisa com ela mesma: o resultado é sempre o mesmo')
        for op, c in zip(no.ops, no.comparators):
            if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(c, ast.Constant) and isinstance(c.value, float) and c.value not in (0.0, 1.0, -1.0):
                s.add(no, 'float_igual', 'baixa', f'número com vírgula comparado com == ({c.value}): por arredondamento quase nunca dá igual')
        s.generic_visit(no)

    def visit_Assign(s, no):
        if len(no.targets) == 1 and isinstance(no.targets[0], ast.Name) and isinstance(no.value, ast.Name) and no.targets[0].id == no.value.id:
            s.add(no, 'auto_atribuicao', 'media', f'"{no.value.id} = {no.value.id}" não muda nada (faltou outra variável?)')
        s.generic_visit(no)

    def visit_Assert(s, no):
        if isinstance(no.test, ast.Tuple) and no.test.elts:
            s.add(no, 'assert_tupla', 'alta', 'assert com parênteses e vírgula é sempre verdadeiro: a checagem não checa nada')
        s.generic_visit(no)

    def _funcao(s, no):
        for d in no.args.defaults + no.args.kw_defaults:
            if isinstance(d, (ast.List, ast.Dict, ast.Set)) or (isinstance(d, ast.Call) and getattr(d.func, 'id', '') in ('list', 'dict', 'set')):
                s.add(d, 'padrao_mutavel', 'media', f'"{no.name}" usa lista/dicionário como valor padrão: ele é o MESMO em todas as chamadas e vai acumulando')
        for a in no.args.args + no.args.kwonlyargs:
            if a.arg in BUILTINS_RUINS: s.add(a, 'esconde_builtin', 'baixa', f'parâmetro "{a.arg}" esconde a função do Python de mesmo nome dentro de "{no.name}"')
        s.generic_visit(no)
    visit_FunctionDef = visit_AsyncFunctionDef = _funcao

    def _bloco(s, corpo):
        for i, st in enumerate(corpo[:-1]):
            if isinstance(st, (ast.Return, ast.Raise, ast.Continue, ast.Break)):
                prox = corpo[i + 1]
                s.add(prox, 'nunca_roda', 'media', 'esta linha vem depois de return/raise/break/continue no mesmo bloco: nunca roda'); break

    def generic_visit(s, no):
        for campo in ('body', 'orelse', 'finalbody'):
            b = getattr(no, campo, None)
            if isinstance(b, list) and b and isinstance(b[0], ast.stmt): s._bloco(b)
        super().generic_visit(no)

    def visit_Try(s, no):
        for h in no.handlers:
            largo = h.type is None or (isinstance(h.type, ast.Name) and h.type.id in ('Exception', 'BaseException'))
            so_passa = all(isinstance(x, (ast.Pass, ast.Continue)) or (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant)) for x in h.body)
            if largo and so_passa:
                s.add(h, 'erro_engolido', 'media', 'qualquer erro aqui é jogado fora sem aviso: se algo quebrar, ninguém fica sabendo')
            elif h.type is None:
                s.add(h, 'except_nu', 'baixa', '"except:" sem tipo pega até o Ctrl+C e o fechamento do programa')
        s.generic_visit(no)
    visit_TryStar = visit_Try

    def visit_While(s, no):
        if isinstance(no.test, ast.Constant) and no.test.value is True:
            saidas = [n for n in ast.walk(no) if isinstance(n, (ast.Break, ast.Return, ast.Raise)) or
                      (isinstance(n, ast.Call) and getattr(n.func, 'attr', getattr(n.func, 'id', '')) in ('exit', '_exit', 'quit'))]
            if not saidas: s.add(no, 'laco_sem_saida', 'media', '"while True" sem break/return/raise: só para matando o programa (é de propósito?)')
        s.generic_visit(no)

    def visit_For(s, no):
        if isinstance(no.iter, ast.Name):
            alvo = no.iter.id
            for n in ast.walk(ast.Module(body=no.body, type_ignores=[])):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == alvo \
                        and n.func.attr in ('remove', 'append', 'pop', 'insert', 'extend', 'clear'):
                    s.add(n, 'muda_lista_no_laco', 'media', f'muda a lista "{alvo}" ({n.func.attr}) enquanto passa por ela: pula ou repete itens'); break
        s.generic_visit(no)


# ------------------------------------------------------------------ massa, o projeto inteiro
def _assinatura(f):
    a = f.args; pos = [x.arg for x in a.posonlyargs + a.args]
    if pos and pos[0] in ('self', 'cls'): pos = pos[1:]
    obrig = len(pos) - len(a.defaults)
    return dict(minimo=max(obrig, 0), maximo=None if a.vararg else len(pos), kw=bool(a.kwarg), nomes=set(pos) | {x.arg for x in a.kwonlyargs},
                kw_obrig={x.arg for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is None})


def _tokens_funcao(texto, f):
    linhas = texto.splitlines()[f.lineno - 1:getattr(f, 'end_lineno', f.lineno)]
    try:
        toks = [t.string if t.type != tokenize.NAME or t.string in ('def', 'return', 'if', 'else', 'for', 'in', 'not', 'and', 'or', 'None', 'True', 'False') else 'N'
                for t in tokenize.generate_tokens(io.StringIO('\n'.join(linhas)).readline) if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)]
        crus = [t.string for t in tokenize.generate_tokens(io.StringIO('\n'.join(linhas)).readline) if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)]
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None, None
    return toks, crus


def varrer(pasta, so_raiz=False, max_arquivos=3000, registro=None):
    t0 = time.time(); log = registro if registro is not None else []
    import warnings; warnings.filterwarnings('ignore', category=SyntaxWarning)
    arquivos = []
    for raiz, dirs, nomes in os.walk(pasta):
        if PULAR.search(raiz + os.sep): dirs[:] = []; continue
        dirs[:] = [d for d in dirs if not PULAR.search(os.path.join(raiz, d) + os.sep)]
        for n in nomes:
            if n.lower().endswith(('.py', '.js', '.mjs')) and not n.endswith('.min.js'): arquivos.append(os.path.join(raiz, n))
        if so_raiz: dirs[:] = []
    arquivos = sorted(arquivos)[:max_arquivos]
    log.append(f'{len(arquivos)} arquivos de código em {pasta}' + (' (só a pasta de cima)' if so_raiz else ''))
    sus, defs, chamadas, usados, funcoes, linhas_total = [], defaultdict(list), [], set(), [], 0
    importados, atribuidos, metodos = defaultdict(set), defaultdict(set), set()
    textos = {}
    for c in arquivos:
        rel = os.path.relpath(c, pasta)
        try:
            with open(c, 'rb') as fh: bruto = fh.read()
            if len(bruto) > 3_000_000: log.append(f'pulado (grande demais): {rel}'); continue
            texto = bruto.decode('utf-8-sig', 'replace')
        except OSError:
            continue
        textos[rel] = texto; linhas_total += texto.count('\n') + 1
        if c.lower().endswith(('.js', '.mjs')):
            sus += _js(rel, texto); continue
        sus += _pyflakes(c, texto, rel)
        try: arv = ast.parse(texto, c)
        except (SyntaxError, ValueError): continue
        m = Miudo(rel, texto); m.visit(arv); sus += m.out
        metodos.update(id(n) for cl in ast.walk(arv) if isinstance(cl, ast.ClassDef) for n in cl.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        for no in ast.walk(arv):
            if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
                defs[no.name].append((rel, no))
                funcoes.append((rel, no))
            elif isinstance(no, ast.Call):
                nome = no.func.id if isinstance(no.func, ast.Name) else None
                if nome: chamadas.append((rel, no, nome))
            if isinstance(no, ast.ImportFrom):
                for a in no.names: importados[rel].add((a.asname or a.name, a.name, (no.module or '').rsplit('.', 1)[-1]))
            elif isinstance(no, ast.Lambda) or (isinstance(no, ast.Name) and isinstance(no.ctx, ast.Store)):
                if isinstance(no, ast.Name): atribuidos[rel].add(no.id)
            elif isinstance(no, ast.arg): atribuidos[rel].add(no.arg)
            if isinstance(no, ast.Name): usados.add(no.id)
            elif isinstance(no, ast.Attribute): usados.add(no.attr)
            elif isinstance(no, ast.Constant) and isinstance(no.value, str):
                v = no.value
                if len(v) < 80 and re.fullmatch(r'[A-Za-z_]\w*', v): usados.add(v)       # nome em texto (getattr, rotas, callbacks)
                elif CAMINHO_WIN.match(v) and '{' not in v and '%' not in v and '*' not in v:
                    base = v.rstrip('\\')
                    if not os.path.exists(base) and not os.path.exists(os.path.dirname(base)):
                        cria = 'makedirs' in texto or 'mkdir' in texto          # o próprio programa cria pastas: pode ser a que ele cria
                        sus.append(_s(rel, no.lineno, 'caminho_inexistente', 'baixa' if cria else 'media',
                                      f'caminho fixo que não existe neste PC: {v[:90]}' + (' (o arquivo cria pastas: se esta é uma delas, ignore)' if cria else ''), _linha(texto, no.lineno)))
    # chamada com número errado de argumentos (só quando o nome da função é único no projeto e é função solta, não método)
    soltas = {}
    for nome, lista in defs.items():
        if len(lista) == 1:
            rel, f = lista[0]
            if f.col_offset == 0 and not f.decorator_list: soltas[nome] = (rel, _assinatura(f))
    for rel, ch, nome in chamadas:
        if nome not in soltas or nome in atribuidos[rel]: continue
        orig_mod = os.path.splitext(os.path.basename(soltas[nome][0]))[0]
        if rel != soltas[nome][0] and not any(local == nome and real == nome and mod == orig_mod for local, real, mod in importados[rel]): continue   # só quando a ligação é certa
        if any(isinstance(a, ast.Starred) for a in ch.args) or any(k.arg is None for k in ch.keywords): continue
        orig, sig = soltas[nome]; npos = len(ch.args); kws = {k.arg for k in ch.keywords}
        erro = None
        if sig['maximo'] is not None and npos > sig['maximo']: erro = f'recebe {npos} valores, mas "{nome}" ({orig}) aceita no máximo {sig["maximo"]}'
        elif npos + len(kws & sig['nomes']) < sig['minimo']: erro = f'recebe {npos + len(kws)} valores, mas "{nome}" ({orig}) precisa de {sig["minimo"]}'
        elif not sig['kw'] and kws - sig['nomes']: erro = f'passa {", ".join(sorted(kws - sig["nomes"]))}=…, que "{nome}" ({orig}) não conhece'
        elif sig['kw_obrig'] - kws: erro = f'falta {", ".join(sorted(sig["kw_obrig"] - kws))}=… que "{nome}" ({orig}) exige'
        if erro: sus.append(_s(rel, ch.lineno, 'chamada_errada', 'alta', f'chamada com argumentos errados: {erro} → TypeError quando rodar', _linha(textos[rel], ch.lineno)))
    # mesma função em vários arquivos com corpos diferentes / clones / quase cópias
    corpos = defaultdict(list); toks = []
    for rel, f in funcoes:
        n_linhas = getattr(f, 'end_lineno', f.lineno) - f.lineno + 1
        if n_linhas < 6: continue
        d = hashlib.sha1(_corpo(f.body).encode()).hexdigest(); corpos[d].append((rel, f))
        t, crus = _tokens_funcao(textos[rel], f)
        if t and len(t) >= 40: toks.append((rel, f, t, crus))
    for nome, lista in defs.items():
        lista = [(r, f) for r, f in lista if id(f) not in metodos and f.col_offset == 0]     # métodos de classes diferentes não são cópias
        arqs = {r for r, _ in lista}
        if len(arqs) >= 2 and not nome.startswith(('__', 'test', 'main', 'run', 'setUp')) and nome not in ('rodar', 'main', 'api', 'visit', 'get', 'post'):
            difs = {hashlib.sha1(_corpo(f.body).encode()).hexdigest() for _, f in lista}
            dumps = [ast.dump(f)[:20000] for _, f in lista[:6]]
            parecidas = any(difflib.SequenceMatcher(None, dumps[i], dumps[j], autojunk=False).quick_ratio() >= 0.75 and
                            difflib.SequenceMatcher(None, dumps[i], dumps[j], autojunk=False).ratio() >= 0.6
                            for i in range(len(dumps)) for j in range(i + 1, len(dumps)) if dumps[i] != dumps[j])
            if len(difs) >= 2 and parecidas and all(getattr(f, 'end_lineno', f.lineno) - f.lineno >= 4 for _, f in lista):     # mesmo nome E corpo parecido = cópia que divergiu
                r, f = lista[0]
                sus.append(_s(r, f.lineno, 'copias_divergentes', 'media',
                              f'"{nome}" existe em {len(arqs)} arquivos com {len(difs)} versões diferentes ({", ".join(sorted(arqs)[:4])}): corrigir uma não corrige as outras', ''))
    for d, lista in corpos.items():
        arqs = {r for r, _ in lista}
        if len(arqs) >= 3:
            r, f = lista[0]
            sus.append(_s(r, f.lineno, 'clone', 'baixa', f'a função "{f.name}" está copiada igual em {len(arqs)} arquivos: melhor uma peça comum', ''))
    # quase cópia: mesma forma, mas um pedacinho diferente (o miúdo que passa despercebido)
    unicos = {}
    for x in toks: unicos.setdefault(tuple(x[3][2:]), x)          # cópias idênticas (backups) contam uma vez só
    grupos = defaultdict(list)
    for x in unicos.values(): grupos[len(x[3]) // 4].append(x)
    vistos = set(); orcamento = 400_000
    for k in sorted(grupos):
        cand = grupos[k] + grupos.get(k + 1, [])
        for i in range(len(cand)):
            if orcamento <= 0: break
            for j in range(i + 1, len(cand)):
                a, b = cand[i], cand[j]
                if abs(len(a[3]) - len(b[3])) > 3: continue
                orcamento -= 1
                if orcamento <= 0: log.append('quase cópia: limite de 400 mil comparações atingido (parte das funções não foi comparada)'); break
                sm = difflib.SequenceMatcher(None, a[3][2:], b[3][2:], autojunk=False)     # sem o 'def nome'
                if sm.real_quick_ratio() < 0.95 or sm.quick_ratio() < 0.95: continue
                difs = [(op, a[3][2:][i1:i2], b[3][2:][j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']
                if not (1 <= len(difs) <= 2) or sum(len(x[1]) + len(x[2]) for x in difs) > 4: continue
                if all(x[1] and x[2] and re.fullmatch(r'[\'"].*', x[1][0] + x[2][0]) for x in difs): continue    # só troca de texto: normal
                chave = tuple(sorted([(a[0], a[1].lineno), (b[0], b[1].lineno)]))
                if chave in vistos: continue
                vistos.add(chave)
                troca = '; '.join(f'"{" ".join(x[1])}" ↔ "{" ".join(x[2])}"' for x in difs)
                sus.append(_s(a[0], a[1].lineno, 'quase_copia', 'media',
                              f'"{a[1].name}" é igual a "{b[1].name}" ({b[0]}:{b[1].lineno}) menos {troca}: confira se a diferença é de propósito', ''))
    # função nunca usada em lugar nenhum do projeto
    nunca = 0
    for nome, lista in defs.items():
        if nome in usados or nome.startswith(('_', 'test', 'visit_', 'do_', 'on_')) or nome in ('main', 'setUpModule', 'tearDownModule', 'setUp', 'tearDown', 'load_tests'): continue
        for rel, f in lista:
            if f.col_offset == 0 and not f.decorator_list:
                nunca += 1
                if nunca <= 60: sus.append(_s(rel, f.lineno, 'nunca_usada', 'baixa', f'a função "{nome}" não é chamada em nenhum arquivo do projeto (sobra ou ligação esquecida?)', ''))
    # arquivo com muitos nomes de fora é PEDAÇO de código (feito para ser colado em outro): vira uma suspeita só, média
    nfora = defaultdict(list)
    for x in sus:
        if x['regra'] == 'pyflakes:UndefinedName': nfora[x['arquivo']].append(x)
    for arq, xs in nfora.items():
        nomes_fora = sorted({re.search(r"undefined name '([^']+)'", x['motivo']).group(1) for x in xs if "undefined name '" in x['motivo']})
        if len(nomes_fora) > 3 or len(xs) > 12:
            sus = [x for x in sus if not (x['arquivo'] == arq and x['regra'] == 'pyflakes:UndefinedName')]
            sus.append(_s(arq, xs[0]['linha'], 'pedaco_de_codigo', 'media', f'usa {len(nomes_fora)} nomes que não existem neste arquivo ({", ".join(nomes_fora[:8])}…): parece um pedaço feito para ser colado em outro; sozinho não roda', ''))
    # a mesma suspeita repetida muitas vezes no mesmo arquivo vira uma linha só (com a lista das linhas)
    por = defaultdict(list)
    for x in sus: por[(x['arquivo'], x['regra'])].append(x)
    juntas = []
    for (arq, regra), xs in por.items():
        if len(xs) > 3 and regra not in ('pyflakes:UndefinedName', 'chamada_errada', 'quase_copia', 'copias_divergentes'):
            xs.sort(key=lambda x: x['linha']); y = dict(xs[0])
            y['motivo'] += f' — {len(xs)} vezes neste arquivo (linhas {", ".join(str(x["linha"]) for x in xs[:15])}{"…" if len(xs) > 15 else ""})'
            y['linhas'] = [x['linha'] for x in xs]; juntas.append(y)
        else: juntas += xs
    sus = sorted(juntas, key=lambda x: (FORCA[x['forca']], x['arquivo'], x['linha']))
    cont = defaultdict(int)
    for x in sus: cont[x['forca']] += 1
    log.append(f'{linhas_total:,}'.replace(',', '.') + f' linhas lidas · {len(funcoes)} funções · {len(sus)} suspeitas (alta {cont["alta"]}, média {cont["media"]}, baixa {cont["baixa"]}) · {time.time() - t0:.1f}s')
    return dict(pasta=pasta, arquivos=len(arquivos), linhas=linhas_total, funcoes=len(funcoes), suspeitas=sus, contagem=dict(cont), registro=log,
                segundos=round(time.time() - t0, 1))


# ------------------------------------------------------------------ JavaScript (checagens simples por texto)
def _condicoes_if(l):
    """o que está entre os parênteses de cada if( ) da linha (com parênteses equilibrados; textos entre aspas ignorados)."""
    out = []
    for m in re.finditer(r'\bif\s*\(', l):
        i, prof, j = m.end(), 1, m.end()
        while j < len(l) and prof:
            prof += {'(': 1, ')': -1}.get(l[j], 0); j += 1
        out.append(re.sub(r'([\'"`]).*?\1', '`', l[i:j - 1]))
    return out


def _js(rel, texto):
    out = []; nomes = defaultdict(list)
    for i, l in enumerate(texto.splitlines(), 1):
        if re.search(r'catch\s*\(\s*\w*\s*\)\s*\{\s*\}', l): out.append(_s(rel, i, 'js_erro_engolido', 'media', 'catch vazio: o erro some sem aviso', l))
        if re.search(r'[!=]==?\s*NaN\b', l): out.append(_s(rel, i, 'js_nan', 'alta', 'comparar com NaN é sempre falso: use Number.isNaN(x)', l))
        for cond in _condicoes_if(l):
            if re.search(r'(?<![=!<>+\-*/%&|^])=(?![=>])', cond):
                out.append(_s(rel, i, 'js_atribui_no_if', 'alta', 'um "=" sozinho dentro do if: atribui em vez de comparar', l))
        m = re.match(r'\s*(?:async\s+)?function\s+(\w+)\s*\(', l)
        if m: nomes[m.group(1)].append(i)
    for n, ls in nomes.items():
        if len(ls) >= 2: out.append(_s(rel, ls[-1], 'js_funcao_repetida', 'alta', f'função "{n}" definida {len(ls)} vezes no mesmo arquivo (linhas {", ".join(map(str, ls))}): só a última vale', ''))
    return out


def relatorio_md(r, limite=150):
    L = [f"# Suspeitas de lógica · {r['pasta']}", '', f"{r['arquivos']} arquivos · {r['linhas']:,} linhas · {r['funcoes']} funções · {r['segundos']} s".replace(',', '.'),
         'Força: **alta** = quase certo que é erro · **média** = vale olhar · **baixa** = limpeza. Nada foi executado nem alterado.', '']
    for f in ('alta', 'media', 'baixa'):
        xs = [x for x in r['suspeitas'] if x['forca'] == f]
        L.append(f"## Força {f} ({len(xs)})")
        for x in xs[:limite]:
            L.append(f"- `{x['arquivo']}:{x['linha']}` — {x['motivo']}" + (f"  \n  `{x['trecho']}`" if x['trecho'] else ''))
        if len(xs) > limite: L.append(f'- … e mais {len(xs) - limite} (lista completa no suspeitas.json)')
        L.append('')
    return '\n'.join(L)
