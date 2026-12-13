# -*- coding: utf-8 -*-
"""SUTIL · régua do acaso. Desde 21/11/2026 é só uma porta para o núcleo COMUM com o MCR (item 15):
E:\\PROJETOS NERAEL\\_NUCLEO_MCR\\mcr_nucleo.py — os dois programas usam o mesmo cálculo, sem cópia."""
import os, sys

# 22/11: depois da reorganização do E: o núcleo está em E:\PROJETOS\_COMUM\_NUCLEO_MCR (o caminho relativo antigo quebrou o SUTIL)
_AQUI = os.path.dirname(os.path.abspath(__file__))
_NUCLEO = next((os.path.abspath(p) for p in (os.path.join(_AQUI, '..', '..', '..', '_COMUM', '_NUCLEO_MCR'),
                                               os.path.join(_AQUI, '..', '..', '..', '_NUCLEO_MCR'), r'E:\PROJETOS\_COMUM\_NUCLEO_MCR')
                if os.path.exists(os.path.join(p, 'mcr_nucleo.py'))), r'E:\PROJETOS\_COMUM\_NUCLEO_MCR')
if _NUCLEO not in sys.path:
    sys.path.insert(0, _NUCLEO)
from mcr_nucleo import (VERSAO_NUCLEO, p_embaralhado, bh, bonferroni, de_cada_100, poucos_dados, rng,  # noqa: E402,F401
                        rank, corr, corr_posicao, confirma_posicao, n_efetivo, limite_acaso)
