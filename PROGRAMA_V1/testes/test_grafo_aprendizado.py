# -*- coding: utf-8 -*-
"""Rodar: python -m unittest testes.test_grafo_aprendizado -v  (na pasta PROGRAMA_V1)"""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    import mcr_nucleo  # noqa: F401  (núcleo estatístico, fora deste repositório)
except ImportError:
    from unittest.mock import MagicMock
    sys.modules['mcr_nucleo'] = MagicMock(VERSAO_NUCLEO='0')   # o grafo não usa a conta; só precisa importar
from sutil.app_api import Sutil


class GrafoTest(unittest.TestCase):
    def test_retorno_ensina_reabre_sugere_e_exporta(self):
        with tempfile.TemporaryDirectory() as d:
            antes = os.environ.get('NUCLEO_GEP_DIR'); os.environ['NUCLEO_GEP_DIR'] = os.path.join(d, 'gep')
            try:
                s = Sutil(d, os.path.join(d, 'SAIDA')); s.ap.ok = False
                s._memoria_e_historico(dict(passaram=[], defeitos=[], testes=1, registro=[], chave='k'), [dict(id='segredo1', familia='F1'), dict(id='segredo2', familia='F5')])
                s.feedback('segredo1', 'ja_sabia'); s.feedback('segredo1', 'ja_sabia'); s.feedback('segredo2', 'e_sorte')
                s.cfg['sem_aprender'] = True; s.feedback('segredo1', 'ja_sabia')
                r = Sutil(d, os.path.join(d, 'SAIDA')).aprendizado()
                self.assertEqual([(x['acao'], x['acertos'], x['erros']) for x in r['sugestoes']], [('familia:F1', 2, 0), ('familia:F5', 0, 1)])
                self.assertEqual({'project','task','schema_id','x','y','event_id','source'} - set(r['eventos'][0]), set())
                self.assertNotIn('segredo', json.dumps(r))
            finally:
                if antes is None: os.environ.pop('NUCLEO_GEP_DIR')
                else: os.environ['NUCLEO_GEP_DIR'] = antes


if __name__ == '__main__': unittest.main()
