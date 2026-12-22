import ast
import copy
import tempfile
import unittest
from pathlib import Path
import numpy as np
from sutil import replicacao as R
from sutil.leitor import ler_texto

class ReplicacaoR04(unittest.TestCase):
    def setUp(self):
        g=np.random.default_rng(9); x=g.normal(size=32);y=x+g.normal(0,.08,size=32)
        self.tab=ler_texto('A;B;C\n'+'\n'.join(f'{a:.6f};{b:.6f};{c:.6f}' for a,b,c in zip(x,y,g.normal(size=32))))
        self.a={'id':'a','familia':'F6','colunas':['A','B'],'p':.01,'q':.03,'peso_aprendido':1.,
                'extra':{'r':.95,'n_efetivo':32}}
        self.b={'id':'b','familia':'F6','colunas':['A','C'],'p':.03,'q':.10,'peso_aprendido':1.,
                'extra':{'r':.2,'n_efetivo':32}}
        self.result={'passaram':[self.a],'quase':[self.b],'defeitos':[{'familia':'F8','id':'c','q':0}]}
    def test_all_modes_preserve_pq_and_input(self):
        saved=copy.deepcopy(self.result)
        with tempfile.TemporaryDirectory() as d:
            for p in ('native','margin','bounded','learned'):
                out=R.ranking(self.tab,self.result,Path(d)/'g.sqlite',policy=p)
                self.assertEqual({v['id']:(v['p'],v['q']) for v in out},{'a':(.01,.03),'b':(.03,.10)})
                self.assertTrue(all(not x['triagem']['confirmacao'] for x in out))
            self.assertEqual(self.result,saved)
            self.assertFalse((Path(d)/'g.sqlite').exists())
    def test_idempotence_and_bounded_feedback(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'g.sqlite';base=R.ranking(self.tab,self.result,path)
            bucket=base[0]['triagem']['grupo']
            records=[{'grupo':bucket,'proof':str(i),'replicou':True} for i in range(60)]
            self.assertEqual(len(R.store_feedback(path,records)),60)
            self.assertEqual(len(R.store_feedback(path,records)),0)
            self.assertEqual(R.stats(path)[bucket],(60,60))
            learned=R.ranking(self.tab,self.result,path,policy='learned')
            self.assertTrue(0.<learned[0]['triagem']['ajuste']<=.08)
    def test_scope_guards_and_sources_parse(self):
        with self.assertRaises(ValueError):R.ranking(self.tab,self.result,'x',policy='invalida')
        self.tab.n=96
        with self.assertRaises(ValueError):R.check_table(self.tab)
        for f in ('main.py','sutil/app_api.py','sutil/gep_sutil.py'):
            ast.parse((Path(__file__).parents[1]/f).read_text(encoding='utf-8'))
