# -*- coding: utf-8 -*-
"""Testes automáticos do SUTIL (Claude, 20/11/2026). Rodar: python -m unittest testes.test_sutil -v  (na pasta PROGRAMA_V1)
Tudo o que é gravado vai para uma pasta temporária DENTRO de testes\\ e é apagado no fim (nada no C:, nada no grafo real)."""
import os, sys, json, shutil, subprocess, tempfile, unittest
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI); sys.path.insert(0, RAIZ)
TMP = os.path.join(AQUI, '_tmp_testes'); os.makedirs(TMP, exist_ok=True)
os.environ['NUCLEO_GEP_DIR'] = os.path.join(TMP, 'gep'); os.environ['SUTIL_TROCA'] = os.path.join(TMP, 'troca')
import numpy as np
from sutil.leitor import ler_texto
from sutil.analise import analisar
from sutil.acaso import p_embaralhado, bh
from sutil import pista as P, mega, ponte15, regua
from sutil.gep_sutil import Aprendiz

def tabela_fantasma(n=60):
    A = np.arange(10, 10 + 2 * n, 2); X = np.where(np.arange(1, n + 1) % 2 == 1, 0, 5); R = A + 20 + X
    rng = np.random.default_rng(2)
    return 'periodo;A;B;C;resultado\n' + '\n'.join(f'{i + 1};{A[i]};20;{rng.normal():.3f};{R[i]}' for i in range(n))


class Leitor(unittest.TestCase):
    def test_excel_brasileiro(self):
        t = ler_texto('Data\tProduto\tQtd\tPreço\tComprador\n01/10/2026\tCapa\t3\tR$ 1.234,50\tMaria\n02/10/2026\tCabo\t\t39,90\tJoão\n'
                      '03/10/2026\tCapa\t1\t#N/D\tMaria\n04/10/2026\tPel\t2\t12,00\tAna\n05/10/2026\tCabo\t5\t8,00\tRui\nTOTAL\t\t11\t1.294,40\t')
        c = {x['nome']: x for x in t.colunas}
        self.assertEqual(t.n, 5)                                   # a linha TOTAL saiu da análise
        self.assertEqual(c['Data']['tipo'], 'data'); self.assertEqual(c['Comprador']['tipo'], 'pessoal')
        self.assertAlmostEqual(c['Preço']['valores'][0], 1234.5); self.assertTrue(np.isnan(c['Preço']['valores'][2]))
        self.assertTrue(np.isnan(c['Qtd']['valores'][1]))         # vazio é falta, nunca zero
        self.assertNotIn('Maria', json.dumps(c['Comprador']['valores']))

    def test_recusa_lixo(self):
        with self.assertRaises(ValueError): ler_texto('senha123')

    def test_bateria_c(self):
        ok, tot, falhas = regua.bateria_c(); self.assertEqual(ok, tot, falhas)


class Acaso(unittest.TestCase):
    def test_p_nunca_zero(self):
        self.assertGreater(p_embaralhado(100, np.zeros(10)), 0); self.assertAlmostEqual(p_embaralhado(5, np.arange(10)), 6 / 11)

    def test_bh(self):
        q = bh([0.01, 0.04, 0.03, 0.5]); self.assertTrue(np.all(q >= [0.01, 0.04, 0.03, 0.5])); self.assertAlmostEqual(q[0], 0.04)


class Familias(unittest.TestCase):
    def test_formula_e_fantasma(self):
        r = analisar(ler_texto(tabela_fantasma()), 199)
        f7 = [x for x in r['passaram'] if x['familia'] == 'F7']
        self.assertTrue(f7, 'deveria achar resultado = A + 20')
        self.assertIn('fantasma', f7[0]['extra']); self.assertEqual([abs(v) for v in f7[0]['extra']['fantasma']['valores']], [5.0])   # +5 em resultado (ou −5 em A)
        self.assertIn('a cada 2 linhas', f7[0]['frase'])

    def test_subgrupo(self):
        rng = np.random.default_rng(4); g = rng.choice(['n', 's', 'l'], 80); v = rng.normal(100, 10, 80) + (g == 's') * 25
        r = analisar(ler_texto('g;v\n' + '\n'.join(f'{a};{b:.2f}' for a, b in zip(g, v))), 999)
        self.assertTrue(any(x['familia'] == 'F4' and '"s"' in x['frase'] for x in r['passaram']))

    def test_poucos_dados_na_frase(self):
        r = analisar(ler_texto(tabela_fantasma()), 199)
        self.assertTrue(all(x['frase_final'].startswith('Poucos dados (') for x in r['passaram']))

    def test_aleatorio_quase_nunca_acha(self):
        rng = np.random.default_rng(9); falsos = 0
        for _ in range(15): falsos += bool(analisar(ler_texto(regua._tabela_aleatoria(rng)), 199, int(rng.integers(1e9)))['passaram'])
        self.assertLessEqual(falsos, 2)

    def test_defeito_duplicado(self):
        r = analisar(ler_texto('a;b;c;d\n1;2;3;4\n5;6;7;8\n1;2;3;4\n9;1;2;3\n4;5;6;7\n8;9;1;2'), 99)
        self.assertTrue(any(d['titulo'] == 'linhas repetidas' for d in r['defeitos']))


class Pista(unittest.TestCase):
    def test_entende_atraso(self):
        p = P.entender('Quando sai a 53, a 10 volta em 2 a 4 concursos.', mega=True)
        self.assertEqual((p['tipo'], p['x'], p['y'], p['a'], p['b']), ('atraso entre eventos', 53, 10, 2, 4))

    def test_formula_sem_eval(self):
        cols = {'A': np.array([1.0, 2.0]), 'B': np.array([3.0, 4.0])}
        self.assertTrue(np.allclose(P.calcular('(A + B) mod 3', cols), [1, 0]))
        self.assertTrue(np.allclose(P.calcular('máx(A, B) - abs(-2)', cols), [1, 2]))
        for ruim in ("__import__('os').system('del .')", 'open(A)', 'A.real'):
            with self.assertRaises(ValueError): P.calcular(ruim, cols)

    def test_pista_formula(self):
        t = ler_texto(tabela_fantasma()); p = P.entender('A + 20 = resultado', [c['nome'] for c in t.colunas])
        r = P.testar(p, t, 199); self.assertEqual(r['estado'], 'candidato'); self.assertIn('variável fantasma', r['frase'])


class Mega(unittest.TestCase):
    def test_mega_justa_sem_achado(self):
        rng = np.random.default_rng(3); falsos = 0
        for _ in range(5):
            S = mega._justa(334, rng); falsos += bool(mega.varrer(np.arange(1, 335), S, None, None, simulacoes=99, semente=int(rng.integers(1e9)))['passaram'])
        self.assertLessEqual(falsos, 1)

    def test_mega_viciada_acha(self):
        rng = np.random.default_rng(5); S = mega._justa(400, rng)
        for t in range(0, 400, 2):                               # a 07 sai em metade dos concursos: deve aparecer
            if 7 not in S[t]: S[t][0] = 7; S[t] = np.sort(S[t])
        S = np.array([np.sort(s) if len(set(s)) == 6 else mega._justa(1, rng)[0] for s in S])
        r = mega.varrer(np.arange(1, 401), S, None, None, simulacoes=99)
        self.assertTrue(any('07' in x['titulo'] for x in r['passaram']))

    def test_formato_do_jogo(self):
        rng = np.random.default_rng(8); r = mega.varrer(np.arange(1, 335), mega._justa(334, rng), None, None, simulacoes=99)
        self.assertTrue(all('formato do jogo' in f['frase'] or 'DIFERENTE' in f['frase'] for f in r['formato']))


class GrafoGEP(unittest.TestCase):
    def test_aprende_e_valida(self):
        ap = Aprendiz(versao_nucleo='1.3'); self.assertTrue(ap.ok, ap.erro)
        r = analisar(ler_texto(tabela_fantasma()), 199)
        mapa = ap.registrar(r['passaram'], r['testes'])
        g = ap.grafo(); ids = [n['id'] for n in g['nos']]
        self.assertTrue(all(i.startswith('sutil:achado_') or i.startswith('sutil:regra_') or i.startswith('sutil:var_') or i.startswith('sutil:regua') for i in ids))
        self.assertFalse(any('resultado' in n['texto'] for n in g['nos']), 'nome de coluna não pode virar nó')
        x = next(a for a in r['passaram'] if a['familia'] == 'F5')
        antes = ap.pesos()['F5']; ap.feedback(mapa[x['id']], 'e_sorte'); depois = ap.pesos()['F5']
        self.assertLess(depois, antes)
        ap.fechar()
        val = r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS\validar_gep.py'
        out = subprocess.run([sys.executable, '-X', 'utf8', val, os.path.join(os.environ['NUCLEO_GEP_DIR'], 'sutil.gep.sqlite')], capture_output=True, text=True, encoding='utf-8')
        self.assertIn('PASSOU', out.stdout + out.stderr, out.stdout + out.stderr)


class Ponte(unittest.TestCase):
    def test_pacote_e_repetido(self):
        pac = ponte15.montar('', [dict(nome='a', tipo='numero'), dict(nome='cpf', tipo='pessoal')], [], 10, dict(tipo='tabela'), '1.3')
        self.assertEqual(len(pac['tipos']), 1)                    # coluna pessoal não vai para o 15
        self.assertTrue(ponte15.enviar(pac)['enviado']); self.assertFalse(ponte15.enviar(pac)['enviado'])
        with self.assertRaises(ValueError): ponte15.enviar({'contrato': 'TROCA_MCR v1'})


PLANTADO_A = '''
def soma(a, b, c=0):
    return a + b + c

def preco_final(valor, taxa):
    total = valor
    for i in range(3):
        total = total + valor * taxa
        total = round(total, 2)
    if total > 100:
        total = total - 1
    return total

def preco_final2(valor, taxa):
    total = valor
    for i in range(3):
        total = total + valor / taxa
        total = round(total, 2)
    if total > 100:
        total = total - 1
    return total

def decide(x):
    if x > 3:
        return 'alto'
    elif x > 3:
        return 'muito alto'
    if x == 0:
        y = 1
    else:
        y = 1
    return y + nao_existe

def roda():
    while True:
        print(1)
'''
PLANTADO_B = '''
from a import soma
CAMINHO = r"Z:\\\\pasta_que_nao_existe\\\\arquivo.txt"
def usa():
    assert (1 > 2, "nunca checa")
    return soma(1, 2, 3, 4)
'''


class Codigo(unittest.TestCase):
    def test_acha_os_erros_plantados(self):
        from sutil.codigo import varrer
        d = os.path.join(TMP, 'prog'); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'a.py'), 'w', encoding='utf-8').write(PLANTADO_A)
        open(os.path.join(d, 'b.py'), 'w', encoding='utf-8').write(PLANTADO_B)
        open(os.path.join(d, 'c.js'), 'w', encoding='utf-8').write('function f(x){ if (x === NaN) { return 1 } try { g() } catch (e) {} }\nfunction f(){}\nif (y = 3) { z() }\nconst g = async () => { if (a === b) { c.x = 1 } }\n')
        r = varrer(d); regras = {s['regra'] for s in r['suspeitas']}
        for esperado in ('pyflakes:UndefinedName', 'elif_repetido', 'ramos_iguais', 'laco_sem_saida', 'chamada_errada', 'assert_tupla',
                         'caminho_inexistente', 'quase_copia', 'js_nan', 'js_erro_engolido', 'js_funcao_repetida', 'js_atribui_no_if'):
            self.assertIn(esperado, regras, f'não achou {esperado}')
        self.assertEqual(sum(s['regra'] == 'js_atribui_no_if' for s in r['suspeitas']), 1)   # o if (a === b) não pode ser acusado
        q = next(s for s in r['suspeitas'] if s['regra'] == 'quase_copia'); self.assertIn('*', q['motivo']); self.assertIn('/', q['motivo'])


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
