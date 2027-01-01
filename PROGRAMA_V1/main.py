# -*- coding: utf-8 -*-
"""SUTIL · Padrões sutis (MCR Leve) — item 16. Programa do Windows (janela própria) na base comum _NUCLEO_ROBOS.
Escrito por Claude em 20/11/2026 (infraestrutura), seguindo o desenho V2 (TELAS_V2\\NAVEGACAO.md e o documento de desenvolvimento).
Uso:  SUTIL.bat   |   python main.py --sem-janela   (só o servidor, para testes: http://127.0.0.1:47881/)"""
import os, sys, threading
from pathlib import Path
from campaign_observer import Observer

AQUI = os.path.dirname(os.path.abspath(__file__))
NUCLEO = os.path.abspath(os.path.join(AQUI, '..', '..', '_COMUM', '_NUCLEO_ROBOS'))
sys.path.insert(0, NUCLEO); sys.path.insert(0, AQUI)
from nucleo_app import Programa, preparar_saida_sem_console, ja_aberto, janela_edge  # noqa: E402
from sutil import VERSAO  # noqa: E402
from sutil.app_api import Sutil  # noqa: E402

PORTA = int(os.environ.get('SUTIL_PORTA', '47881'))


class ProgramaSutil(Programa):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if os.environ.get('SUTIL_DADOS'):          # só para testes isolados
            self.dados = os.environ['SUTIL_DADOS']; self.saida = os.path.join(self.dados, 'SAIDA'); os.makedirs(self.saida, exist_ok=True)
        self.s = Sutil(self.dados, self.saida)
        self.campaign_observer = Observer(os.environ.get("MRCF_CAMPAIGN_DESCRIPTOR"))
        self.embedded_technical = None
        self.embedded_technical_lock = threading.Lock()

    def api(self, rota, d):
        if not rota.startswith('/api/sutil/'): return super().api(rota, d)
        S, ac = self.s, rota[len('/api/sutil/'):]
        if ac=="campaign_observation":
            if d!={}:raise ValueError("Parâmetros inesperados.")
            return self.campaign_observer.status("MRCF")
        if ac=="technical_profile":
            if d!={}:raise ValueError("Parâmetros inesperados.")
            profile=os.environ.get("MRCF_EMBEDDED_TECH_PROFILE")
            target=Path(profile) if profile else None
            original=Path(self.dados).resolve()
            resolved=target.resolve() if target else None
            marker=target/"perfil-mrcf-tecnico-v1.json" if target else None
            ready=bool(target and target.is_absolute() and not target.is_symlink() and marker.is_file() and not marker.is_symlink()
                       and original!=resolved and original not in resolved.parents and resolved not in original.parents)
            return {"configured":bool(profile),"ready":ready,"separate_profile":True}
        if ac.startswith("technical_"):
            profile=os.environ.get("MRCF_EMBEDDED_TECH_PROFILE")
            if not profile:raise ValueError("Perfil técnico não configurado, nada executado.")
            original=Path(self.dados).resolve();target=Path(profile).resolve()
            if original==target or original in target.parents or target in original.parents:
                raise ValueError("Perfil técnico deve permanecer separado dos dados originais.")
            with self.embedded_technical_lock:
                if self.embedded_technical is None:
                    technical=str(Path(AQUI).parent/"BANCADA_TECNICA")
                    if technical not in sys.path:sys.path.insert(0,technical)
                    from mrcf_tecnico import EmbeddedTechnical
                    self.embedded_technical=EmbeddedTechnical(profile)
            return self.embedded_technical.call(ac[len("technical_"):],d)
        tabela = {
            'inicio': lambda: S.inicio(),
            'colar': lambda: S.entrada(texto=str(d.get('texto', '')), origem_texto=str(d.get('origem', ''))[:120]),
            'abrir': lambda: S.entrada(caminho=str(d['caminho'])),
            'trocar_tipo': lambda: S.trocar_tipo(str(d['coluna']), str(d['tipo'])),
            'analisar': lambda: S.analisar(),
            'fonte_mega': lambda: S.fonte_mega(),
            'mega': lambda: S.analisar_mega(d.get('inicio'), d.get('fim'), d.get('pista') or None),
            'pista_entender': lambda: S.pista_entender(str(d.get('frase', ''))),
            'pista_testar': lambda: S.pista_testar(str(d.get('frase', ''))),
            'feedback': lambda: S.feedback(str(d['id']), str(d['tipo'])),
            'aprendizado': lambda: S.aprendizado(),
            'ao15': lambda: S.ao15(),
            'estado15': lambda: S.estado15(),
            'treino': lambda: S.treino(),
            'abrir_treino': lambda: S.abrir_treino(str(d['caminho'])),
            'regua': lambda: S.regua(bool(d.get('rapida', True))),
            'regua_ver': lambda: S.regua_ver(),
            'grafo': lambda: S.grafo(),
            'exportar': lambda: S.exportar(),
            'config': lambda: S.config(d.get('novo')),
            'codigo': lambda: S.codigo(str(d['pasta']), bool(d.get('so_raiz', True))),
            'restaurar': lambda: S.restaurar(),
        }
        if ac not in tabela: raise ValueError('ação desconhecida: ' + ac)
        try:
            return tabela[ac]()
        except KeyError as e:
            raise ValueError(f'faltou o campo {e}')


if __name__ == '__main__':
    preparar_saida_sem_console('sutil')
    if ja_aberto(PORTA, 'sutil') and '--sem-janela' not in sys.argv:
        janela_edge(f'http://127.0.0.1:{PORTA}/', 'sutil'); sys.exit(0)
    ProgramaSutil('sutil', 'SUTIL · Padrões sutis (MCR Leve)', AQUI, PORTA, versao=VERSAO).rodar(sem_janela='--sem-janela' in sys.argv)
