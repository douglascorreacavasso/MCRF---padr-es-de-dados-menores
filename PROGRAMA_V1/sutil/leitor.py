# -*- coding: utf-8 -*-
"""SUTIL · leitor de tabela pequena (Claude, 20/11/2026). Tela 02 "Entendi assim".
Aceita: texto colado do Excel (TAB), CSV/TXT (; , TAB |), XLSX/XLSM só valores. Entende o jeito brasileiro:
vírgula decimal, ponto de milhar, R$, %, #N/D, #DIV/0!, datas dd/mm/aaaa e número de data do Excel (45932).
Separa da análise: linhas de TOTAL/Subtotal, cabeçalho repetido e linhas vazias. Vazio nunca vira zero.
Colunas pessoais (nome, comprador, telefone, CPF, e-mail, endereço) viram código e ficam fora dos padrões."""
import csv, io, os, re, datetime
import numpy as np

TETO_LINHAS, TETO_COLUNAS = 50000, 60
FALTA = {'', '#N/D', '#N/A', '#DIV/0!', '#VALOR!', '#VALUE!', '#REF!', '#NOME?', '#NAME?', '#NUM!', 'NA', 'N/A', 'NAN', 'NULL', '-', '—'}
PESSOAL = re.compile(r'(nome|comprador|cliente|telefone|celular|fone|whats|cpf|cnpj|e-?mail|endere[cç]o|rg\b)', re.I)
NUM_BR = re.compile(r'^[-+]?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?$')
NUM_US = re.compile(r'^[-+]?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?$')
DATA = re.compile(r'^(\d{1,2})/(\d{1,2})/(\d{2,4})$')
DATA_ISO = re.compile(r'^(\d{4})-(\d{2})-(\d{2})')
BASE_EXCEL = datetime.date(1899, 12, 30)


class Tabela:
    def __init__(self):
        self.colunas = []        # dict(nome, tipo, valores, nota)
        self.notas = []          # "entendi assim"
        self.duvidas = []        # perguntas para o doug
        self.separadas = []      # linhas fora da análise
        self.n = 0
        self.origem = ''

    def numericas(self):
        return [c for c in self.colunas if c['tipo'] in ('numero', 'data')]

    def categoricas(self):
        return [c for c in self.colunas if c['tipo'] == 'texto' and 2 <= c.get('distintos', 0) <= max(12, self.n // 5)]

    def resumo(self):
        return dict(linhas=self.n, colunas=[dict(nome=c['nome'], tipo=c['tipo'], nota=c.get('nota', '')) for c in self.colunas],
                    notas=self.notas, duvidas=self.duvidas, separadas=self.separadas[:50], origem=self.origem)


def _texto_de_arquivo(caminho):
    bruto = open(caminho, 'rb').read()
    for cod in ('utf-8-sig', 'cp1252', 'latin-1'):
        try:
            return bruto.decode(cod), cod
        except UnicodeDecodeError:
            continue
    return bruto.decode('utf-8', 'replace'), 'utf-8 (com troca)'


def _separador(linhas):
    melhor, nota = '\t', -1
    for s in ('\t', ';', '|', ','):
        cont = [l.count(s) for l in linhas[:30] if l.strip()]
        if not cont or max(cont) == 0: continue
        moda = max(set(cont), key=cont.count)
        pts = sum(1 for c in cont if c == moda) * (1 if s != ',' else 0.9) + moda * 0.01
        if pts > nota: melhor, nota = s, pts
    return melhor


def ler_texto(texto, origem='colado'):
    linhas = texto.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    sep = _separador(linhas)
    linhas_csv = list(csv.reader(io.StringIO('\n'.join(linhas)), delimiter=sep))
    t = montar(linhas_csv, origem)
    t.notas.insert(0, f"separador: {'TAB' if sep == chr(9) else repr(sep)}")
    return t


def ler_arquivo(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    if os.path.getsize(caminho) > 20 * 1024 * 1024:
        raise ValueError('arquivo maior que 20 MB: mande direto ao MCR grande (15)')
    if ext in ('.xlsx', '.xlsm'):
        import openpyxl
        wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)    # só valores: macros e fórmulas não rodam
        ws = wb.worksheets[0]
        linhas = []
        for k, r in enumerate(ws.iter_rows(values_only=True)):
            if k > TETO_LINHAS + 5: break
            linhas.append(['' if v is None else (v.strftime('%d/%m/%Y') if isinstance(v, (datetime.date, datetime.datetime)) else v) for v in r])
        wb.close()
        t = montar(linhas, os.path.basename(caminho)); t.notas.insert(0, f'planilha: aba "{ws.title}" (só valores)')
        return t
    if ext in ('.csv', '.txt', '.tsv'):
        texto, cod = _texto_de_arquivo(caminho)
        t = ler_texto(texto, os.path.basename(caminho)); t.notas.insert(0, f'codificação: {cod}')
        return t
    raise ValueError('formato não aceito: use CSV, TXT ou XLSX (imagem e PDF ainda não)')


def _num(v, br):
    if isinstance(v, bool): return float(v), None
    if isinstance(v, (int, float)): return float(v), None
    s = str(v).strip()
    if s.upper() in FALTA: return np.nan, 'falta'
    s2 = s.replace('R$', '').replace(' ', '').replace(' ', '')
    pct = s2.endswith('%')
    if pct: s2 = s2[:-1]
    if br and NUM_BR.match(s2): x = float(s2.replace('.', '').replace(',', '.'))
    elif NUM_US.match(s2): x = float(s2.replace(',', ''))
    elif NUM_BR.match(s2): x = float(s2.replace('.', '').replace(',', '.'))
    else: return None, None
    return (x / 100.0, 'porcento') if pct else (x, None)


def _data(v):
    if isinstance(v, (datetime.date, datetime.datetime)): return float(v.toordinal())
    s = str(v).strip(); m = DATA.match(s)
    if m:
        d, mm, a = int(m.group(1)), int(m.group(2)), int(m.group(3)); a += 2000 if a < 100 else 0
        try: return float(datetime.date(a, mm, d).toordinal())
        except ValueError: return None
    m = DATA_ISO.match(s)
    if m:
        try: return float(datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).toordinal())
        except ValueError: return None
    return None


def montar(linhas, origem):
    t = Tabela(); t.origem = origem
    linhas = [list(l) for l in linhas]
    while linhas and not any(str(c).strip() for c in linhas[0]): linhas.pop(0)
    if not linhas: raise ValueError('não veio nada com forma de tabela')
    cab = [str(c).strip() or f'coluna_{i + 1}' for i, c in enumerate(linhas[0])]
    vistos = {}
    for i, c in enumerate(cab):
        if c in vistos: cab[i] = f'{c}_{i + 1}'
        vistos[c] = 1
    if len(cab) < 1 or (len(cab) == 1 and len(linhas) < 3): raise ValueError('não veio nada com forma de tabela (texto solto?)')
    corpo = []
    for k, l in enumerate(linhas[1:], start=2):
        vals = [str(x).strip() if not isinstance(x, (int, float)) else x for x in l]
        if not any(str(x).strip() for x in vals): t.separadas.append(f'linha {k}: vazia'); continue
        if [str(x).strip() for x in vals[:len(cab)]] == cab[:len(vals)]: t.separadas.append(f'linha {k}: cabeçalho repetido'); continue
        primeiro = str(vals[0]).strip().lower() if vals else ''
        if re.match(r'^(sub)?total\b|^soma\b', primeiro): t.separadas.append(f'linha {k}: "{vals[0]}" (linha de soma)'); continue
        corpo.append((vals + [''] * len(cab))[:len(cab)])
    if len(corpo) > TETO_LINHAS or len(cab) > TETO_COLUNAS:
        raise ValueError(f'tabela acima do teto do modo leve ({TETO_LINHAS:,} linhas × {TETO_COLUNAS} colunas): mande ao MCR grande (15)'.replace(',', '.'))
    if len(corpo) < 5: raise ValueError('menos de 5 linhas: pouco demais para achar qualquer padrão')
    t.n = len(corpo)
    texto_todo = ' '.join(str(c) for l in corpo[:200] for c in l if isinstance(c, str))
    br = len(re.findall(r'\d,\d', texto_todo)) >= len(re.findall(r'\d\.\d{1,2}(?!\d)', texto_todo))
    t.notas.append('números no jeito brasileiro (vírgula decimal)' if br else 'números com ponto decimal')
    for j, nome in enumerate(cab):
        bruto = [l[j] for l in corpo]
        cheios = [b for b in bruto if str(b).strip() and str(b).strip().upper() not in FALTA]
        col = dict(nome=nome, bruto=bruto)
        if PESSOAL.search(nome):
            codigos = {}
            col.update(tipo='pessoal', valores=[codigos.setdefault(str(b), f'C{len(codigos) + 1:02d}') if str(b).strip() else '' for b in bruto],
                       nota='pessoal: escondido (virou código), fora dos padrões')
            t.colunas.append(col); continue
        datas = [_data(b) for b in cheios]
        nome_data = bool(re.search(r'^data|data$|\bdata\b|^date|^dt_', nome, re.I))
        seriais = sum(1 for b in cheios if _data(b) is None and (lambda x: x is not None and 20000 <= x <= 70000 and float(x).is_integer())(_num(b, True)[0])) if nome_data else 0
        if cheios and ((nome_data and sum(d is not None for d in datas) + seriais >= 0.8 * len(cheios)) or
                       sum(d is not None for d in datas) >= 0.8 * len(cheios)):
            v, conv = [], 0
            for b in bruto:
                d = _data(b) if str(b).strip() else None
                if d is None and str(b).strip():
                    x, _ = _num(b, True)
                    if x is not None and 20000 <= x <= 70000: d = float(BASE_EXCEL.toordinal() + int(x)); conv += 1
                v.append(np.nan if d is None else d)
            col.update(tipo='data', valores=np.array(v, float), nota='data (dia/mês/ano)' + (f' · {conv} número(s) de data do Excel convertidos' if conv else ''))
            t.colunas.append(col); continue
        nums = [_num(b, br) for b in bruto]
        ok = [x for x, _ in nums if x is not None and not (isinstance(x, float) and np.isnan(x))]
        if cheios and len(ok) >= 0.8 * len(cheios):
            v = np.array([x if x is not None else np.nan for x, _ in nums], float)
            faltas = int(np.isnan(v).sum()); pcts = [k for k, (_, f) in enumerate(nums) if f == 'porcento']
            nota = 'número' + (f' · {faltas} vazios = falta' if faltas else '')
            if 0 < len(pcts) < 0.2 * len(cheios):
                t.duvidas.append(f'"{nome}": {len(pcts)} valor(es) com % (linhas {", ".join(str(k + 2) for k in pcts[:5])}); parece valor colado na coluna errada. Marquei como falta.')
                v[pcts] = np.nan
            nao = [k for k, (x, _) in enumerate(nums) if x is None]
            if nao: v[nao] = np.nan; nota += f' · {len(nao)} texto(s) no meio viraram falta'
            f = v[np.isfinite(v)]
            if len(f) > 10 and np.all(np.diff(f) == 1):
                col.update(tipo='indice', valores=v, nota='contador/índice (1, 2, 3...): usado só como ordem'); t.colunas.append(col); continue
            nm = np.nanmedian(np.abs(v)) if len(f) else 0
            if nm > 0:
                grandes = [k for k in range(len(v)) if np.isfinite(v[k]) and abs(v[k]) >= 90 * nm]
                if 0 < len(grandes) <= max(3, len(f) // 20):
                    t.duvidas.append(f'"{nome}": {len(grandes)} valor(es) uns 100× maiores que o normal ({", ".join(f"{v[k]:g}" for k in grandes[:5])}). Centavos? Mantive como estão.')
            col.update(tipo='numero', valores=v, nota=nota); t.colunas.append(col); continue
        vals = [str(b).strip() for b in bruto]
        dist = len(set(x for x in vals if x))
        col.update(tipo='texto', valores=vals, distintos=dist, nota=f'texto · {dist} valores diferentes'); t.colunas.append(col)
    return t
