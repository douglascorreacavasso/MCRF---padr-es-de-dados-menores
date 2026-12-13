# -*- coding: utf-8 -*-
"""Lado do 15 na ponte (Claude, 20/11/2026): pega cada pacote TROCA_MCR v1 da fila e confere os achados da MEGA na parte GUARDADA
(os concursos depois do recorte do 16, que o 16 nunca olhou). Grava a volta em <troca>\\volta\\ e tira o pacote da fila.
Feito para rodar pela fila do executor de fundo (um processo pesado por vez). Tabelas que não são da Mega ficam na fila,
esperando o MCR grande (mcr5.py) ganhar a leitura de pacote.
Uso: python conferir_no_15.py [pasta_troca]"""
import os, sys, json, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from sutil import ponte15
from sutil.mega import ler_mega, varrer

pasta = sys.argv[1] if len(sys.argv) > 1 else ponte15.PASTA_TROCA
fila, volta = os.path.join(pasta, 'fila'), os.path.join(pasta, 'volta'); os.makedirs(volta, exist_ok=True)
for nome in sorted(os.listdir(fila)) if os.path.isdir(fila) else []:
    if not nome.endswith('.json'): continue
    pac = json.load(open(os.path.join(fila, nome), encoding='utf-8'))
    if pac.get('contrato') != 'TROCA_MCR v1' or 'impressao' not in pac:
        print('recusado (incompleto):', nome); continue
    rec = pac.get('recorte') or {}
    if rec.get('tipo') != 'mega':
        print('fica na fila (não é Mega):', nome); continue
    conc, S = ler_mega(pac['referencia']['caminho'])
    if pac['referencia'].get('sha256') and ponte15._sha_arquivo(pac['referencia']['caminho']) != pac['referencia']['sha256']:
        print('recusado: a fonte mudou desde o envio:', nome); continue
    pista = rec.get('pista_parametros')
    r = varrer(conc, S, rec['inicio'], rec['fim'], simulacoes=rec.get('simulacoes', 199), pista=pista, conferir_guardada=True)
    resp = dict(contrato='TROCA_MCR v1 · volta', impressao=pac['impressao'], quando=time.strftime('%Y-%m-%d %H:%M:%S'), guardada=r['guardada'],
                achados=[dict(titulo=t['titulo'], confirmado=t.get('confirmado'), p_guardada=t.get('p_guardada')) for t in r['passaram']],
                pista=r.get('pista'))
    json.dump(resp, open(os.path.join(volta, nome), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(os.path.join(fila, nome), os.path.join(volta, nome.replace('.json', '.pacote.json')))
    print('conferido:', nome, '·', len(resp['achados']), 'achados ·', 'pista' if pista else 'sem pista')
