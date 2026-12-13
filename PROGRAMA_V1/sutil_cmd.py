# -*- coding: utf-8 -*-
"""SUTIL pela linha de comando (Claude, 20/11/2026). Sem janela; mesma matemática do programa.
  python sutil_cmd.py analisar <arquivo.csv|.txt|.xlsx> [--sem-aprender]
  python sutil_cmd.py mega [--inicio 2541] [--fim 2874] [--pista "quando sai a 53, a 10 volta em 2 a 4 concursos"]
  python sutil_cmd.py regua [--completa]
  python sutil_cmd.py testar          (roda os testes automáticos)"""
import os, sys, json, argparse, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)


def main():
    ap = argparse.ArgumentParser(description='SUTIL · padrões sutis'); sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('analisar'); a.add_argument('arquivo'); a.add_argument('--sem-aprender', action='store_true')
    m = sub.add_parser('mega'); m.add_argument('--inicio', type=int); m.add_argument('--fim', type=int); m.add_argument('--pista'); m.add_argument('--sem-aprender', action='store_true')
    r = sub.add_parser('regua'); r.add_argument('--completa', action='store_true')
    sub.add_parser('testar')
    c = sub.add_parser('codigo', help='varre a pasta de um programa e lista suspeitas de lógica (arquivo, linha, motivo)')
    c.add_argument('pasta'); c.add_argument('--so-raiz', action='store_true'); c.add_argument('--max-arquivos', type=int, default=3000)
    c.add_argument('--saida'); c.add_argument('--aprender', action='store_true', help='grava no grafo GEP do SUTIL os tipos de suspeita achados')
    x = ap.parse_args()
    if x.cmd == 'codigo':
        import time as _t
        from sutil.codigo import varrer, relatorio_md
        r = varrer(x.pasta, x.so_raiz, x.max_arquivos)
        nome = os.path.basename(os.path.normpath(x.pasta)).replace(' ', '_')[:40]
        destino = x.saida or os.path.join(AQUI, 'SAIDA', f'codigo_{nome}_{_t.strftime("%Y%m%d_%H%M%S")}')
        os.makedirs(destino, exist_ok=True)
        json.dump(r, open(os.path.join(destino, 'suspeitas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(os.path.join(destino, 'suspeitas.md'), 'w', encoding='utf-8').write(relatorio_md(r))
        if x.aprender:
            from sutil.gep_sutil import Aprendiz
            ap_ = Aprendiz(); tipos = {}
            for s in r['suspeitas']: tipos.setdefault(s['regra'], []).append(s)
            ap_.registrar([dict(familia='COD:' + k, id='cod_' + k, titulo=k, n=len(v), q=0.0, estado='candidato') for k, v in tipos.items()], len(r['suspeitas']))
            ap_.fechar()
        print('\n'.join(r['registro'])); print('relatório:', os.path.join(destino, 'suspeitas.md'))
        for s in [s for s in r['suspeitas'] if s['forca'] == 'alta'][:25]: print(f"  ALTA {s['arquivo']}:{s['linha']} — {s['motivo']}")
        return
    if x.cmd == 'testar':
        sys.exit(subprocess.call([sys.executable, '-X', 'utf8', '-m', 'unittest', 'testes.test_sutil', '-v'], cwd=AQUI))
    from sutil.app_api import Sutil
    S = Sutil(os.path.join(AQUI, 'DADOS'), os.path.join(AQUI, 'SAIDA'))
    try:
        if getattr(x, 'sem_aprender', False): S.cfg['sem_aprender'] = True
        if x.cmd == 'analisar':
            S.entrada(caminho=x.arquivo); res = S.analisar()
        elif x.cmd == 'mega':
            res = S.analisar_mega(x.inicio, x.fim, x.pista); print(res['aviso'])
        else:
            from sutil import regua
            res = regua.rodar(*((60, 20, 40, 499) if x.completa else (20, 10, 15, 199)), aprendiz=S.ap)
            S._gravar('regua.json', res); print(json.dumps(res, ensure_ascii=False, indent=1)); return
        print('\n'.join(res['registro'])); print()
        for t in res['passaram'] + res.get('defeitos', []): print('•', t['frase_final'])
        if not res['passaram']: print('Resultado: nenhum achado passou o ajuste (não difere do acaso).')
        if res.get('pista'): print('\nPISTA:', res['pista']['frase'])
        print('\nrelatório:', S.exportar()['pasta'])
    finally:
        S.ap.fechar()


if __name__ == '__main__':
    main()
