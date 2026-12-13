# -*- coding: utf-8 -*-
"""SUTIL · ponte com o 15 (tela 08) — pacote TROCA_MCR v1. Claude, 20/11/2026.
O pacote leva: referência à tabela (caminho + sha256), tipos das colunas (sem colunas pessoais), pista, achados com N,
chance de acaso e número de testes, recorte, versão do núcleo e impressão digital sha256 do próprio pacote.
Vai para a pasta de troca (fila). O 15 recusa pacote incompleto ou repetido. Sem o 15 rodando, o pacote fica guardado.
O que vem do 16 entra no 15 só como PISTA; vira padrão apenas depois que o 15 confirma com os próprios dados (parte guardada)."""
import os, json, hashlib, time

PASTA_TROCA = os.environ.get('SUTIL_TROCA', r'E:\NERAEL_MCR\troca')
CAMPOS = ('contrato', 'origem', 'referencia', 'tipos', 'pista', 'achados', 'testes', 'recorte', 'versao_nucleo', 'criado')


def _sha_arquivo(c):
    h = hashlib.sha256()
    with open(c, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def montar(fonte, tipos, achados, testes, recorte, versao_nucleo, pista=None):
    ref = dict(caminho=fonte)
    if fonte and os.path.isfile(fonte): ref['sha256'] = _sha_arquivo(fonte)
    pac = dict(contrato='TROCA_MCR v1', origem='sutil', referencia=ref,
               tipos=[t for t in tipos if t.get('tipo') != 'pessoal'],
               pista=pista, testes=int(testes), recorte=recorte, versao_nucleo=versao_nucleo, criado=time.strftime('%Y-%m-%d %H:%M:%S'),
               achados=[dict(familia=a.get('familia'), titulo=a.get('titulo'), n=a.get('n'), p=a.get('p'), q=a.get('q'), estado=a.get('estado'),
                             frase=a.get('frase_final', a.get('frase', ''))[:600]) for a in achados])
    corpo = json.dumps({k: pac[k] for k in CAMPOS if k != 'criado'}, ensure_ascii=False, sort_keys=True)
    pac['impressao'] = hashlib.sha256(corpo.encode('utf-8')).hexdigest()
    return pac


def enviar(pac, pasta=None):
    pasta = pasta or PASTA_TROCA
    fila = os.path.join(pasta, 'fila'); os.makedirs(fila, exist_ok=True); os.makedirs(os.path.join(pasta, 'volta'), exist_ok=True)
    falta = [k for k in CAMPOS + ('impressao',) if k not in pac]
    if falta: raise ValueError('pacote incompleto: falta ' + ', '.join(falta))
    alvo = os.path.join(fila, pac['impressao'][:16] + '.json')
    if os.path.exists(alvo) or os.path.exists(os.path.join(pasta, 'volta', pac['impressao'][:16] + '.json')):
        return dict(enviado=False, motivo='pacote repetido: já está na fila ou já voltou', arquivo=alvo)
    tmp = alvo + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(pac, f, ensure_ascii=False, indent=1)
    os.replace(tmp, alvo)                                   # nunca fica meio pacote na fila
    posicao = len([x for x in os.listdir(fila) if x.endswith('.json')])
    return dict(enviado=True, arquivo=alvo, posicao=posicao)


def estado(pasta=None):
    pasta = pasta or PASTA_TROCA
    fila = os.path.join(pasta, 'fila'); volta = os.path.join(pasta, 'volta')
    ls = lambda d: sorted(x for x in os.listdir(d) if x.endswith('.json')) if os.path.isdir(d) else []
    voltas = []
    for x in ls(volta)[-20:]:
        try: voltas.append(json.load(open(os.path.join(volta, x), encoding='utf-8')))
        except Exception: pass
    return dict(pasta=pasta, na_fila=ls(fila), voltas=voltas)
