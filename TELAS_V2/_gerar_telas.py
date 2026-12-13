# Gera as telas do SUTIL (item 16) em TELAS_V2. Claude, 16/11/2026.
import os
OUT = r"E:\PROJETOS NERAEL\16 - padrões de dados menores\TELAS_V2"

ABAS = [("01", "tela_01_inicio.html", "Início", "estrela"),
        ("02", "tela_02_entrada.html", "Entrada", "lista"),
        ("03", "tela_03_fonte_mega.html", "Fonte Mega", "dado"),
        ("04", "tela_04_pista.html", "Pista", "alvo"),
        ("05", "tela_05_varredura.html", "Varredura", "busca"),
        ("06", "tela_06_achados.html", "Achados", "fio"),
        ("08", "tela_08_ponte_mcr15.html", "Ponte 15", "compartilhar"),
        ("09", "tela_09_treino_programas.html", "Treino", "camada"),
        ("10", "tela_10_grafo.html", "Grafo", "grafo"),
        ("11", "tela_11_regua_acaso.html", "Régua", "regua")]
DIREITA = [("12", "tela_12_relatorio.html", "Relatório", "nota"),
           ("13", "tela_13_configuracoes.html", "Configurações", "engrenagem"),
           ("14", "tela_14_ajuda.html", "Ajuda", "livro")]

FERR = [("colar", "tela_02_entrada.html", "Colar", "lista"),
        ("abrir", "tela_02_entrada.html", "Abrir", "pasta"),
        ("mega", "tela_03_fonte_mega.html", "Mega", "dado"),
        ("pista", "tela_04_pista.html", "Pista", "alvo"),
        ("achar", "tela_05_varredura.html", "Achar", "busca"),
        ("formula", "tela_04_pista.html#formula", "Fórmula", "formula"),
        ("grafico", "tela_07_detalhe_achado.html", "Gráfico", "grafico"),
        ("mcr", "tela_08_ponte_mcr15.html", "Ao 15", "compartilhar")]


def moldura(num, nome, titulo, aba_on, ferr_on, conteudo, status, grade="78px minmax(0,1fr) 340px", extra="", corpo_cls=""):
    fita = '<span class="marca">SUTIL</span>'
    for n, arq, rot, ic in ABAS:
        fita += f'<a class="b{" on" if n == aba_on else ""}" href="{arq}" data-ico="{ic}">{rot}</a>'
    fita += '<span class="sep"></span><span style="margin-left:auto"></span>'
    for n, arq, rot, ic in DIREITA:
        fita += f'<a class="b{" on" if n == aba_on else ""}" href="{arq}" data-ico="{ic}">{rot}</a>'
    lat = '<div class="vidro barra-lateral">'
    for k, arq, rot, ic in FERR:
        lat += f'<a class="ferr{" on" if k == ferr_on else ""}" href="{arq}" data-ico="{ic}" data-t="20">{rot}</a>'
    lat += '</div>'
    html = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>SUTIL — {titulo}</title>
<link rel="stylesheet" href="../../_MOLDURA_WINDOWS/moldura.css"><link rel="stylesheet" href="sutil.css">
<script src="../../_MOLDURA_WINDOWS/icones.js"></script></head>
<body><div class="janela">
<div class="titulo"><span class="app" data-ico="fio" data-t="12"></span>SUTIL · Padrões sutis (MCR Leve) — {titulo}<span class="ponte">mesmo núcleo e mesmo banco do 15 · MCR</span><div class="ctrl"><span>—</span><span>☐</span><span>✕</span></div></div>
<div class="fita">{fita}</div>
<div class="corpo {corpo_cls}" style="grid-template-columns:{grade}">{lat}{conteudo}</div>
<div class="status">{status}</div></div>
{extra}
<div class="selo">Tela {num} · proposta pelo Claude · 16/11/2026 · protótipo (dados de exemplo)</div></body></html>'''
    with open(os.path.join(OUT, f"tela_{num}_{nome}.html"), "w", encoding="utf-8") as f:
        f.write(html)


ST_PADRAO = ('<span data-ico="chip" data-t="13">Processador (placa: opcional, não encontrada)</span><span>RAM 412 MB · teto 2 GB</span>'
             '<span>núcleo mcr_nucleo v1.3 = mesmo do 15</span><span>banco E:\\NERAEL_MCR\\mcr_comum.sqlite</span>'
             '<span>grafo E:\\NERAEL_GEP\\sutil.gep.sqlite</span><span style="margin-left:auto">fila do 15: 1 pedido</span>')

# ---------------------------------------------------------------- 01 INÍCIO
c01 = '''
<div class="vidro painel rola">
 <div class="aviso" style="margin-bottom:12px"><b>A janela fechou sem salvar às 13:58.</b> Ficou um rascunho único: a tabela colada (152 linhas) e 2 pistas digitadas.
  <span class="bt-row" style="display:inline-flex;margin:0 0 0 10px"><a class="mini" href="tela_02_entrada.html">Recuperar rascunho</a><a class="mini" href="tela_01_inicio.html">Descartar</a></span></div>
 <h3 data-ico="fio" data-t="14">Padrões sutis: o que se repete em poucos casos</h3>
 <p class="sub" style="font-size:13px;line-height:1.5;margin-bottom:12px">O 15 (MCR grande) olha a massa de dados. O SUTIL olha os <b>pedaços pequenos que voltam</b>: um par que reaparece, um ritmo de 7 em 7, um grupo de 6 linhas que foge do resto, um defeito que se repete na planilha. Cada frase diz quantos casos a sustentam e quantas tabelas sorteadas ao acaso mostrariam a mesma coisa.</p>
 <div class="g4">
  <a class="cartao grande" href="tela_02_entrada.html"><span data-ico="lista" data-t="22"></span><b>Colar uma tabela</b><span class="sub peq">Do Excel, CSV ou lista. Mostra como entendeu cada coluna antes de calcular.</span></a>
  <a class="cartao grande" href="tela_03_fonte_mega.html"><span data-ico="dado" data-t="22"></span><b>Fonte Mega</b><span class="sub peq">Pasta Machine_Learning_2, só leitura. Mesmo espelho que o 15 usa.</span></a>
  <a class="cartao grande" href="tela_04_pista.html"><span data-ico="alvo" data-t="22"></span><b>Dar uma pista</b><span class="sub peq">“O que você desconfia?” A pista é testada primeiro e à parte.</span></a>
  <a class="cartao grande" href="tela_09_treino_programas.html"><span data-ico="camada" data-t="22"></span><b>Dados dos outros programas</b><span class="sub peq">Bancadas, grafos GEP e uso: padrões de melhoria.</span></a>
 </div>
 <div class="sec" data-ico="relogio" data-t="13">Últimas análises</div>
 <table>
  <tr><th>Quando</th><th>Fonte</th><th class="n">Testes</th><th class="n">Passaram</th><th>Estado</th><th></th></tr>
  <tr><td class="mono">16/11 14:32</td><td>Mega · concursos 2.541–2.874 (parte de descoberta)</td><td class="n">1.284</td><td class="n">3</td><td><span class="tag pista">pista não confirmada</span></td><td><a class="mini" href="tela_06_achados.html">ver achados</a></td></tr>
  <tr><td class="mono">16/11 10:05</td><td>Bancada 16/11 · 1.336 achados de 19 programas</td><td class="n">612</td><td class="n">5</td><td><span class="tag cand">candidatos</span></td><td><a class="mini" href="tela_09_treino_programas.html">ver</a></td></tr>
  <tr><td class="mono">15/11 22:47</td><td>vendas_shopee_out.xlsx · 148 linhas</td><td class="n">96</td><td class="n">1</td><td><span class="tag sem">analisado sem aprender</span></td><td><a class="mini" href="tela_12_relatorio.html">relatório</a></td></tr>
  <tr><td class="mono">15/11 19:10</td><td>GEP do Ocrota · 2.899 episódios</td><td class="n">340</td><td class="n">2</td><td><span class="tag conf">1 confirmado no 15</span></td><td><a class="mini" href="tela_08_ponte_mcr15.html">ver na ponte</a></td></tr>
  <tr><td class="mono">15/11 16:02</td><td>Mega · pista P-0107 “21 e 42 depois de lua cheia”</td><td class="n">1</td><td class="n">0</td><td><span class="tag desm">desmentida no 15</span></td><td><a class="mini" href="tela_04_pista.html">ver pista</a></td></tr>
 </table>
</div>
<div class="vidro painel rola">
 <h3 data-ico="compartilhar" data-t="14">Ligação com o 15</h3>
 <div class="g2"><div class="kpi"><b>1</b><small>pedido na fila do 15</small></div><div class="kpi"><b>v1.3</b><small>núcleo igual nos dois</small></div></div>
 <div class="sec">Última volta do 15</div>
 <div class="frase nao">P-0107 “21 e 42 juntos depois de lua cheia”: <b>desmentida</b>. O 15 conferiu na parte guardada (concursos 2.875–3.041) e o efeito não apareceu.<span class="acaso">voltou 16/11 09:12 · o SUTIL anotou no grafo e baixou o peso da pista</span></div>
 <div class="sec">Régua de acaso</div>
 <div class="linha peq"><span>Falsos achados em tabelas aleatórias</span><span class="esp"></span><b class="mono ok">4,6%</b><span class="sub">meta ≤ 5%</span></div>
 <div class="barra" style="margin:6px 0 4px"><i style="width:46%"></i></div>
 <a class="mini" href="tela_11_regua_acaso.html">abrir régua (calibrada 16/11 06:00)</a>
 <div class="sec">Banco comum</div>
 <table class="peq"><tr><td>mcr_comum.sqlite</td><td class="n">38,4 MB</td></tr><tr><td>pistas abertas</td><td class="n">7</td></tr><tr><td>achados do SUTIL (como pista)</td><td class="n">41</td></tr><tr><td>confirmados pelo 15</td><td class="n">6</td></tr></table>
 <div class="bt-row"><a class="btn" href="tela_02_entrada.html" data-ico="mais">Nova análise</a><a class="btn s" href="tela_14_ajuda.html" data-ico="livro">Modo instrução</a></div>
</div>'''
moldura("01", "inicio", "Início", "01", "", c01, ST_PADRAO)

# ---------------------------------------------------------------- 02 ENTRADA
c02 = '''
<div class="vidro painel rola">
 <h3 data-ico="lista" data-t="14">Entendi assim · confira antes de procurar padrões</h3>
 <div class="linha peq" style="flex-wrap:wrap;gap:6px;margin-bottom:10px">
  <span class="pill">Colado da área de transferência</span><span class="pill">152 linhas × 7 colunas</span>
  <span class="pill">Excel brasileiro: vírgula decimal, ponto de milhar</span><span class="pill">separador: TAB</span><span class="pill">codificação: Windows-1252 → convertida</span>
  <span class="pill" style="border-color:rgba(20,184,166,.5)">teto do modo leve: 50.000 linhas × 60 colunas</span></div>
 <table class="tab-lida">
  <tr><th>Data<br><span class="tc data">data · dia/mês</span><br><span class="sub peq">3 números do Excel convertidos</span></th>
   <th>Produto<br><span class="tc txt">texto · 14 valores</span></th>
   <th>Qtd<br><span class="tc num">número inteiro</span><br><span class="sub peq">2 vazios = falta</span></th>
   <th>Preço unit.<br><span class="tc num">número · R$</span></th>
   <th>Comprador<br><span class="tc pes">pessoal · escondido</span></th>
   <th>Telefone<br><span class="tc pes">pessoal · escondido</span></th>
   <th>Frete<br><span class="tc duv">número? confirmar unidade</span></th></tr>
  <tr><td>01/10/2026</td><td>Capinha MagSafe</td><td>3</td><td>39,90</td><td class="esc">C01</td><td class="esc">••••</td><td>12,50</td></tr>
  <tr><td>01/10/2026</td><td>Película 3D</td><td>12</td><td>1.234,50 → 1234,5</td><td class="esc">C02</td><td class="esc">••••</td><td>1250 ⚠</td></tr>
  <tr><td>45932 → 02/10/2026</td><td>Cabo USB-C 2 m</td><td class="falta">falta</td><td>24,00</td><td class="esc">C03</td><td class="esc">••••</td><td>9,80</td></tr>
  <tr><td>03/10/2026</td><td>Capinha MagSafe</td><td>1</td><td>#N/D → falta</td><td class="esc">C01</td><td class="esc">••••</td><td>12,50</td></tr>
  <tr><td>04/10/2026</td><td>Suporte veicular</td><td>2</td><td>58,00</td><td class="esc">C04</td><td class="esc">••••</td><td>1480 ⚠</td></tr>
  <tr><td>05/10/2026</td><td>Película 3D</td><td>7</td><td>12% → 0,12 ⚠</td><td class="esc">C05</td><td class="esc">••••</td><td>11,20</td></tr>
 </table>
 <div class="sec" data-ico="escudo" data-t="13">Separado da análise (não entra nos padrões)</div>
 <div class="g3 peq">
  <div class="cartao">Linha 151 <b>“TOTAL”</b> e 152 <b>“Subtotal frete”</b>: linhas de soma.</div>
  <div class="cartao">Linha 77: <b>cabeçalho repetido</b> (colado de duas páginas).</div>
  <div class="cartao">Linhas 98–99: <b>vazias</b>. Vazio nunca vira zero.</div>
 </div>
 <div class="bt-row"><a class="btn" href="tela_05_varredura.html" data-ico="busca">Confirmar leitura e achar padrões</a><a class="btn s" href="tela_04_pista.html" data-ico="alvo">Dar uma pista antes</a><span class="btn s" data-ico="pincel">Corrigir coluna (clique no tipo)</span><span class="btn s" data-ico="pasta">Abrir arquivo…</span></div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="escudo" data-t="14">Antes de calcular</h3>
 <div class="rotulo">De onde vem esta tabela?</div><div class="campo">Relatório de vendas Shopee (meu, outubro) ▾</div>
 <div class="rotulo">Fonte para o crédito (sai no gráfico e no relatório)</div><div class="campo sub">— sem crédito obrigatório —</div>
 <div class="cfg"><span class="sw on"></span>Analisar sem aprender <span class="sub peq">(nada vai ao grafo nem ao banco)</span></div>
 <div class="cfg"><span class="sw on"></span>Esconder colunas pessoais <span class="v">2 escondidas</span></div>
 <div class="peq sub" style="margin:6px 0 10px">Comprador virou código (C01…C38). Nenhum achado que valha para menos de 5 linhas é escrito.</div>
 <div class="sec">2 dúvidas para você</div>
 <div class="aviso" style="margin-bottom:8px">Frete tem 3 valores 100× maiores (1250, 1480, 1310). Estão em <b>centavos</b>?<div class="bt-row" style="margin-top:6px"><span class="mini">sim, centavos</span><span class="mini">não, é R$</span><span class="mini">tirar as 3</span></div></div>
 <div class="aviso">“12%” no preço da linha 6 parece desconto colado na coluna errada.<div class="bt-row" style="margin-top:6px"><span class="mini">marcar como falta</span><span class="mini">manter 0,12</span></div></div>
 <div class="sec">O que o leitor aceita</div>
 <div class="peq sub" style="line-height:1.55">CSV, TXT e XLSX/XLS só com valores (macros e ligações a outros arquivos são ignoradas, teto 20 MB). Imagem e PDF de tabela: ainda não. Se o colado não tiver forma de tabela (texto solto, senha), recuso e mostro o que veio.</div>
</div>'''
moldura("02", "entrada", "Entrada · Entendi assim", "02", "colar", c02,
        '<span>leitor de tabela comum (mesma peça do item 27)</span><span>R$ · % · #N/D · #DIV/0! · datas 45932 · “;” · cp1252: tratados</span><span style="margin-left:auto">acima do teto → direto ao 15</span>', grade="78px minmax(0,1fr) 360px")

# ---------------------------------------------------------------- 03 FONTE MEGA
c03 = '''
<div class="vidro painel rola">
 <h3 data-ico="pasta" data-t="14">Pasta alvo · somente leitura</h3>
 <div class="campo mono peq" style="margin-bottom:10px">D:\\PROGRAMAS\\MY_AI\\MEGA SENA\\Machine_Learning_MEGA\\Machine_Learning_2</div>
 <table class="peq">
  <tr><th></th><th>Arquivo</th><th>O que tem</th><th>Uso</th></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">Dados_mega_formulas\\mega_historico_completo.xlsx</td><td>concursos 1–3.041, 6 dezenas, data</td><td><span class="tag cand">base</span></td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">Dados_mega_formulas\\mega_formulas.xlsx</td><td>colunas calculadas pelos scripts antigos</td><td><span class="tag cand">conferir</span></td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">dados_lua\\</td><td>fase lunar por concurso</td><td><span class="tag cand">coluna extra</span></td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">Dados_mega_formulas\\regras_NL1.json</td><td>regras de nível 1 dos scripts</td><td><span class="tag pista">vira pista</span></td></tr>
  <tr><td><span class="chk">&nbsp;</span></td><td class="mono">Dados_mega_formulas\\TESTES_AGRUPAMENTO.xlsx</td><td>agrupamentos de teste</td><td><span class="tag sem">opcional</span></td></tr>
  <tr><td><span class="chk">&nbsp;</span></td><td class="mono">Resultados\\similaridade_temporal_TOP200.xlsx</td><td>pares de concursos parecidos</td><td><span class="tag pista">vira pista</span></td></tr>
  <tr><td><span class="chk">&nbsp;</span></td><td class="mono">hipoteses\\ · memoria_estrategica\\</td><td>hipóteses antigas dos scripts</td><td><span class="tag pista">vira pista</span></td></tr>
  <tr><td><span class="chk">–</span></td><td class="mono">dados_sena\\DATASET3.db</td><td>0 bytes</td><td><span class="tag sem">ignorado</span></td></tr>
  <tr><td><span class="chk">–</span></td><td class="mono">TESTE\\patterns.db</td><td>tabela patterns vazia</td><td><span class="tag sem">ignorado</span></td></tr>
 </table>
 <div class="aviso verde" style="margin-top:10px">Nada é gravado na pasta da Mega. O espelho fica no banco comum como <b class="mono">fonte_mega v3</b> (3.041 linhas, impressão digital <span class="mono">9f3c…a1</span>, lida 16/11 14:20) e é <b>o mesmo</b> que o 15 usa. Os scripts .py da pasta não são executados: só os dados são lidos.</div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="relogio" data-t="14">Recorte</h3>
 <div class="rotulo">Janela de concursos</div><div class="campo mono">2.541 → 3.041 (501 concursos)</div>
 <div class="rotulo">Divisão (fixa antes de olhar)</div>
 <div style="display:flex;height:26px;border-radius:8px;overflow:hidden;font-size:11px;margin-bottom:4px"><div style="flex:2;background:rgba(20,184,166,.45);display:grid;place-items:center">descoberta · 2.541–2.874</div><div style="flex:1;background:rgba(165,180,252,.3);display:grid;place-items:center">guardada · 2.875–3.041</div></div>
 <div class="peq sub">O SUTIL nunca olha a parte guardada. Só o 15 confirma nela. Assim, uma pista tirada dos dados não é “provada” pelos mesmos dados.</div>
 <div class="sec">Formas de ver o mesmo concurso</div>
 <div class="peq" style="line-height:1.9">
  <span class="chk on">✓</span>dezenas como conjunto (pares e trios)<br><span class="chk on">✓</span>atraso de cada dezena (concursos desde a última saída)<br>
  <span class="chk on">✓</span>soma, pares/ímpares, consecutivas<br><span class="chk on">✓</span>dezenas em ordem (1ª a 6ª posição)<br><span class="chk on">✓</span>fase lunar (dados_lua)<br><span class="chk">&nbsp;</span>dia da semana do sorteio</div>
 <div class="sec">Aviso honesto</div>
 <div class="aviso peq">A Mega é sorteio. A régua de acaso usa a própria Mega embaralhada 200 vezes: o que também aparece nos embaralhados é sorte. O SUTIL procura repetições e defeitos nos dados; ele não sugere jogo nem promete acerto.</div>
 <div class="bt-row"><a class="btn" href="tela_05_varredura.html" data-ico="busca">Usar recorte e achar</a><a class="btn s" href="tela_04_pista.html" data-ico="alvo">Pista sobre a Mega</a><a class="btn s" href="tela_08_ponte_mcr15.html" data-ico="compartilhar">O que o 15 já sabe</a></div>
</div>'''
moldura("03", "fonte_mega", "Fonte Mega", "03", "mega", c03,
        '<span>pasta alvo: somente leitura</span><span>espelho fonte_mega v3 no banco comum (mesmo do 15)</span><span style="margin-left:auto">resultados em E:\\NERAEL_MCR\\resultados\\i16\\</span>', grade="78px minmax(0,1fr) 400px")

# ---------------------------------------------------------------- 04 PISTA
c04 = '''
<div class="vidro painel rola">
 <h3 data-ico="alvo" data-t="14">O que você desconfia?</h3>
 <div class="campo area" style="font-size:14px">Quando sai a 53, a 10 volta em 2 a 4 concursos.</div>
 <div class="aviso verde" style="margin-top:8px"><b>Entendi como:</b> <span class="tag cand">atraso entre eventos</span> &nbsp;A = dezena 53 sai · B = dezena 10 sai · atraso de 2 a 4 concursos · fonte Mega, parte de descoberta.
  <div class="bt-row" style="margin-top:6px"><span class="mini">está certo</span><span class="mini">corrigir</span></div></div>
 <div class="peq sub" style="margin:8px 0 2px">O entendimento da fala é o do próprio Nerael, preso a 7 tipos de pista. Se eu não entender, mostro os tipos para você escolher:</div>
 <div class="linha" style="flex-wrap:wrap;gap:6px"><span class="mini">maior / menor</span><span class="mini">média por grupo</span><span class="mini">tendência no tempo</span><span class="mini">relação entre colunas</span><span class="mini">sequência que volta</span><span class="mini" style="border-color:var(--a)">atraso entre eventos</span><span class="mini">fórmula</span></div>
 <div class="sec" id="formula" data-ico="formula" data-t="13">Fórmula (opcional)</div>
 <div class="campo mono">(soma(dezenas) mod 9) = fase_lua</div>
 <div class="peq ok" style="margin-top:4px">Aceita: números, nomes de coluna, + − × ÷ ^, mod, abs, mín, máx, média, soma. Leitor próprio: nada é executado como código.</div>
 <div class="campo mono peq er" style="margin-top:6px">__import__('os').system('del …') → recusado: “__import__” não é coluna nem operação.</div>
 <div class="sec">Como a pista é tratada</div>
 <div class="passo"><i>1</i><div>Testada <b>primeiro e à parte</b>: 1 teste, sem se misturar na varredura livre.</div></div>
 <div class="passo"><i>2</i><div>Se pedir algo que não está na tabela, entra como <b>variável fantasma</b> (hipótese), nunca como dado — mesma checagem do 15.</div></div>
 <div class="passo"><i>3</i><div>Como você viu a ideia nestes mesmos dados, fica <span class="tag pista">pista não confirmada</span> até o 15 conferir na parte guardada.</div></div>
 <div class="bt-row"><a class="btn" href="tela_05_varredura.html" data-ico="play">Testar a pista primeiro</a><span class="btn s" data-ico="salvar">Só guardar a pista</span><a class="btn s" href="tela_08_ponte_mcr15.html" data-ico="compartilhar">Mandar direto ao 15</a></div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="lista" data-t="14">Pistas anteriores</h3>
 <div class="frase nao"><b>P-0107</b> “21 e 42 juntos depois de lua cheia”<span class="acaso">Mega · <span class="tag desm">desmentida no 15</span> · 3.041 concursos · 16/11 09:12</span></div>
 <div class="frase fraca"><b>P-0112</b> “a 05 some 10+ concursos e volta junto com outra baixa”<span class="acaso">Mega · <span class="tag fila">na fila do 15 · posição 1</span></span></div>
 <div class="frase"><b>P-0098</b> “vendas caem na 2ª semana do mês”<span class="acaso">Shopee · <span class="tag conf">confirmada em dados novos</span> · set→out, 2 meses</span></div>
 <div class="frase fraca"><b>P-0101</b> “o Ocrota erra mais em print com fundo escuro”<span class="acaso">GEP Ocrota · <span class="tag conf">confirmada no 15</span> · 2.899 episódios</span></div>
 <div class="frase nao"><b>P-0093</b> “toda fórmula com 13 dá mais acerto” (regras_NL1)<span class="acaso">Mega · <span class="tag desm">sorte</span> · 19 de 100 embaralhados mostram igual</span></div>
 <div class="sec">Se o 15 e você discordarem</div>
 <div class="peq sub" style="line-height:1.5">A sua rejeição fica anotada com quantos dados havia. Se o 15 mostrar o contrário com muito mais dados, a pergunta volta para você na Ponte.</div>
</div>'''
moldura("04", "pista", "Pista do doug", "04", "pista", c04,
        '<span>7 tipos de pista · leitor de fórmula próprio (sem eval)</span><span>fantasma = hipótese, nunca dado</span><span style="margin-left:auto">pistas abertas: 7</span>', grade="78px minmax(0,1fr) 380px")

# ---------------------------------------------------------------- 05 VARREDURA
c05 = '''
<div class="vidro painel rola">
 <h3 data-ico="busca" data-t="14">Varredura · Mega 2.541–2.874 (334 concursos de descoberta)</h3>
 <div class="linha peq" style="margin-bottom:6px"><span>Rodada 16/11 14:32 · cópia congelada da tabela (impressão <span class="mono">4b1e…07</span>)</span><span class="esp"></span><b class="mono">1.284 / 1.284 testes</b></div>
 <div class="barra" style="margin-bottom:12px"><i style="width:100%"></i></div>
 <table>
  <tr><th>Família (lista fixa)</th><th>O que procura</th><th class="n">Testes</th><th class="n">Teto</th><th style="width:150px">Andamento</th></tr>
  <tr><td><b>0 · Pista P-0113</b></td><td>atraso 53 → 10 (2–4 concursos) · à parte</td><td class="n">1</td><td class="n">—</td><td><div class="barra"><i style="width:100%"></i></div></td></tr>
  <tr><td>F1 · Repetição curta</td><td>sequência de 3–9 valores que volta 3+ vezes</td><td class="n">410</td><td class="n">500</td><td><div class="barra"><i style="width:100%"></i></div></td></tr>
  <tr><td>F2 · Coocorrência rara</td><td>par/trio junto mais que o acaso (só com 5+ casos)</td><td class="n">380</td><td class="n">400</td><td><div class="barra"><i style="width:100%"></i></div></td></tr>
  <tr><td>F3 · Intervalo regular</td><td>dezena que volta em ritmo quase fixo</td><td class="n">60</td><td class="n">60</td><td><div class="barra"><i style="width:100%"></i></div></td></tr>
  <tr><td>F4 · Subgrupo diferente</td><td>grupo de 5+ linhas que foge da média</td><td class="n">214</td><td class="n">300</td><td><div class="barra"><i style="width:100%"></i></div></td></tr>
  <tr><td>F5 · Tendência no tempo</td><td>sobe ou desce, contando leituras vizinhas</td><td class="n">60</td><td class="n">60</td><td><div class="barra"><i style="width:100%"></i></div></td></tr>
  <tr><td>F6 · Relação entre colunas</td><td>com o teste de tirar 1 linha</td><td class="n">120</td><td class="n">120</td><td><div class="barra"><i style="width:100%"></i></div></td></tr>
  <tr><td>F7 · Fórmula curta</td><td>até 3 termos; só as que melhoram</td><td class="n">39</td><td class="n">50</td><td><div class="barra"><i style="width:100%"></i></div></td></tr>
  <tr><td>F8 · Defeito que se repete</td><td>linha duplicada, data trocada, valor 10/100/1000×</td><td class="n">—</td><td class="n">—</td><td><span class="peq sub">checagem direta, sem acaso</span></td></tr>
 </table>
 <div class="aviso" style="margin-top:10px">Ficaram de fora <b>1.390 pares</b> com menos de 5 casos e <b>2.361 fórmulas</b> que não melhoravam nada. A lista vai no relatório. Nada fica escondido: o total de testes entra na conta do acaso.</div>
 <div class="bt-row"><a class="btn" href="tela_06_achados.html" data-ico="fio">Ver achados</a><span class="btn s" data-ico="pausa">Pausar</span><span class="btn s" data-ico="mais">Cancelar</span></div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="chip" data-t="14">Recursos</h3>
 <table class="peq"><tr><td>Processo</td><td class="n">1 (único)</td></tr><tr><td>RAM</td><td class="n">612 MB / 2 GB</td></tr><tr><td>Placa de vídeo</td><td class="n">não achada → processador</td></tr><tr><td>Núcleos usados</td><td class="n">6 de 8</td></tr><tr><td>Embaralhamentos</td><td class="n">9.999 por teste</td></tr><tr><td>Tempo</td><td class="n">41 s</td></tr></table>
 <div class="peq sub" style="margin:6px 0">Chance de acaso por embaralhamento: p = (b+1)/(m+1), nunca zero. Ajuste pelo número de testes: taxa de falsos entre os achados (Benjamini–Hochberg).</div>
 <div class="sec">Registro</div>
 <div class="log">14:32:03 cópia congelada · 334 linhas<br>14:32:03 pista P-0113 → 1 teste<br>14:32:05 P-0113: 28 de 100 embaralhados iguais<br>14:32:09 F1 repetição curta · 410<br>14:32:21 F2 · 1.770 pares, 380 com 5+ casos<br>14:32:30 F8 · 12 linhas quase duplicadas<br>14:32:38 ajuste BH sobre 1.284<br>14:32:44 3 passaram · 9 “quase”</div>
 <div class="peq sub" style="margin-top:8px">Se a planilha de origem mudar durante a rodada, o resultado é descartado e aviso.</div>
</div>'''
moldura("05", "varredura", "Varredura", "05", "achar", c05, ST_PADRAO, grade="78px minmax(0,1fr) 330px")

# ---------------------------------------------------------------- 06 ACHADOS
c06 = '''
<div class="vidro painel rola">
 <div class="g4" style="margin-bottom:12px">
  <div class="kpi"><b>1.284</b><small>testes feitos nesta tabela</small></div>
  <div class="kpi"><b>3</b><small>passaram o ajuste dos 1.284</small></div>
  <div class="kpi av"><b>28/100</b><small>sua pista P-0113: sorte provável</small></div>
  <div class="kpi"><b>0</b><small>palpites de jogo (não é o objetivo)</small></div>
 </div>
 <div class="sec" data-ico="alvo" data-t="13">Sua pista · à parte</div>
 <div class="frase fraca"><span class="pd">Poucos dados (33):</span> depois de sair a 53, a 10 voltou em 2–4 concursos 11 vezes; o acaso dá cerca de 9.<span class="acaso">De cada 100 Megas embaralhadas, 28 mostram isso também. · <span class="tag pista">pista não confirmada</span></span>
  <div class="acoes"><a class="mini" href="tela_07_detalhe_achado.html" data-ico="grafico" data-t="12">detalhe e gráfico</a><a class="mini" href="tela_08_ponte_mcr15.html" data-ico="compartilhar" data-t="12">conferir no 15</a><span class="mini">é sorte, arquivar</span></div></div>
 <div class="sec" data-ico="fio" data-t="13">Passaram o ajuste</div>
 <div class="frase def"><span class="tag desm" style="float:right">defeito de dado</span><span class="pd">Poucos dados (12):</span> na <span class="mono">mega_formulas.xlsx</span>, 12 linhas repetem o concurso anterior com uma dezena trocada (concursos 2.611–2.633).<span class="acaso">Checagem direta contra o mega_historico_completo: não é acaso, é cópia. Some tirando 1 linha? não.</span>
  <div class="acoes"><a class="mini" href="tela_07_detalhe_achado.html">detalhe</a><a class="mini" href="tela_08_ponte_mcr15.html">avisar o 15 (corrige a fonte)</a><span class="mini">já sabia</span></div></div>
 <div class="frase def"><span class="tag desm" style="float:right">defeito de dado</span><span class="pd">Poucos dados (7):</span> em <span class="mono">dados_lua</span>, 7 concursos marcam “cheia” em dia de lua nova; todos depois de 22h — provável fuso trocado.<span class="acaso">Checagem direta (calendário lunar). 7 casos, todos no mesmo horário.</span>
  <div class="acoes"><a class="mini" href="tela_07_detalhe_achado.html">detalhe</a><a class="mini" href="tela_08_ponte_mcr15.html">avisar o 15</a><span class="mini">não faz sentido</span></div></div>
 <div class="frase estr"><span class="tag estr" style="float:right">formato do jogo</span>Soma das 6 dezenas entre 141 e 225 em 80% dos 334 concursos.<span class="acaso">Esperado pela matemática do sorteio: em 100 Megas embaralhadas, 100 mostram igual. Não é padrão do sorteio, é o formato do jogo — fica marcado para não enganar.</span></div>
 <div class="sec" data-ico="olho" data-t="13">Não passaram (os 4 mais fortes de 9)</div>
 <div class="frase nao"><span class="pd">Poucos dados (6):</span> a 23 voltou a cada 7–9 concursos em 6 ciclos seguidos (2.871–2.919).<span class="acaso">De cada 100 embaralhadas, 31 têm algum ciclo assim em alguma dezena. Sorte provável.</span></div>
 <div class="frase nao">Trio 04-17-38 saiu 3 vezes em 334 concursos.<span class="acaso">Com 1.284 testes, uns 64 “quase achados” como esse são esperados só por sorte.</span></div>
 <div class="frase nao"><span class="pd">Poucos dados (19):</span> concursos de lua cheia têm 0,3 dezena par a mais.<span class="acaso">Some quando se tira o concurso 2.702. Não passa.</span></div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="livro" data-t="14">Como ler</h3>
 <div class="peq" style="line-height:1.55">
  <p><b class="avt">“Poucos dados (N):”</b> vem escrito no começo da frase, não só como cor.</p>
  <p style="margin-top:6px"><b>“De cada 100 tabelas embaralhadas, X mostram isso”</b> é a chance de acaso em linguagem do dia a dia.</p>
  <p style="margin-top:6px">Os 1.284 testes já entram na conta: com tantos testes, alguns “achados” saem por sorte e são cortados.</p></div>
 <div class="sec">Estados</div>
 <div class="peq" style="line-height:2"><span class="tag pista">pista não confirmada</span> <span class="tag cand">candidato</span> <span class="tag conf">confirmado no 15</span> <span class="tag desm">desmentido / defeito</span> <span class="tag estr">formato do jogo</span></div>
 <div class="sec">Esta tabela já foi vista</div>
 <div class="aviso peq">Em 15/11, com 322 concursos, a P-0113 saiu “16 de 100”. Agora, com 12 concursos novos, saiu “28 de 100”. Antes parecia forte; agora parece sorte.</div>
 <div class="sec">Selo da análise</div>
 <div class="peq sub">Análise rápida completa: nenhuma correção obrigatória foi cortada (ajuste por testes, tirar 1 linha, vizinhos no tempo).</div>
 <div class="bt-row"><a class="btn" href="tela_12_relatorio.html" data-ico="nota">Relatório</a><a class="btn s" href="tela_10_grafo.html" data-ico="grafo">O que foi aprendido</a></div>
</div>'''
moldura("06", "achados", "Achados", "06", "", c06, ST_PADRAO, grade="78px minmax(0,1fr) 330px")

# ---------------------------------------------------------------- 07 DETALHE
barras = ""
alturas = [2, 5, 11, 19, 28, 34, 33, 27, 19, 12, 7, 3, 1]
for i, h in enumerate(alturas):
    x = 40 + i * 34
    cor = "#14b8a6" if i < 8 else "#fbbf24"
    barras += f'<rect x="{x}" y="{170-h*4}" width="26" height="{h*4}" rx="3" fill="{cor}" opacity=".8"/><text x="{x+13}" y="188" fill="#9fbfbb" font-size="10" text-anchor="middle">{i+3}</text>'
svg_hist = f'''<svg viewBox="0 0 500 205" width="100%"><line x1="34" y1="170" x2="490" y2="170" stroke="#3b5b58"/>{barras}
<line x1="325" y1="20" x2="325" y2="172" stroke="#fde68a" stroke-width="2" stroke-dasharray="4 3"/><text x="331" y="30" fill="#fde68a" font-size="11">observado: 11</text>
<text x="40" y="18" fill="#9fbfbb" font-size="11">9.999 Megas embaralhadas · quantas vezes a 10 voltou em 2–4</text><text x="380" y="200" fill="#9fbfbb" font-size="10">28% ≥ 11</text></svg>'''
pts = [12, 19, 33, 47, 58, 66, 90, 121, 150, 177, 205, 233, 260, 274, 301, 322]
voltou = {33, 66, 121, 177, 205, 233, 274, 301, 322, 90, 19}
tl = ""
for p in pts:
    x = 20 + p * 1.38
    tl += f'<line x1="{x}" y1="28" x2="{x}" y2="52" stroke="#5eead4" stroke-width="2"/>'
    if p in voltou:
        tl += f'<circle cx="{x+5}" cy="66" r="4" fill="#fbbf24"/>'
svg_tl = f'''<svg viewBox="0 0 500 92" width="100%" style="max-height:150px"><line x1="20" y1="40" x2="485" y2="40" stroke="#3b5b58"/>{tl}
<text x="20" y="16" fill="#9fbfbb" font-size="10.5">concurso 2.541</text><text x="400" y="16" fill="#9fbfbb" font-size="10.5">2.874</text>
<text x="20" y="88" fill="#5eead4" font-size="10.5">| saiu a 53 (33×, 16 mostradas)</text><text x="250" y="88" fill="#fbbf24" font-size="10.5">● a 10 voltou em 2–4 (11×)</text></svg>'''
c07 = f'''
<div class="vidro painel rola">
 <h3 data-ico="grafico" data-t="14">P-0113 · “Quando sai a 53, a 10 volta em 2 a 4 concursos”</h3>
 <div class="linha" style="gap:6px;margin-bottom:8px"><span class="tag pista">pista não confirmada</span><span class="pill">atraso entre eventos</span><span class="pill">Mega 2.541–2.874</span><span class="pill">núcleo v1.3 · o 15 também está em v1.3</span></div>
 <div class="cartao" style="margin-bottom:10px">{svg_tl}</div>
 <div class="cartao">{svg_hist}</div>
 <div class="g3" style="margin-top:10px">
  <div class="kpi av"><b>11 / 33</b><small>vezes que a 10 voltou</small></div>
  <div class="kpi"><b>≈ 8,9</b><small>esperado pelo acaso (27%)</small></div>
  <div class="kpi av"><b>28 de 100</b><small>embaralhadas mostram igual</small></div>
 </div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="raiox" data-t="14">Provas do achado</h3>
 <table class="peq">
  <tr><td>Casos que sustentam</td><td class="n">33 saídas da 53</td></tr>
  <tr><td>Testes nesta rodada</td><td class="n">1 (pista à parte)</td></tr>
  <tr><td>Tirar 1 concurso qualquer</td><td class="n ok">estável (10 a 11)</td></tr>
  <tr><td>Leituras vizinhas (série)</td><td class="n">sem dependência</td></tr>
  <tr><td>Fantasma pedida</td><td class="n">nenhuma</td></tr>
  <tr><td>Circular?</td><td class="n avt">sim: vista nestes dados</td></tr>
  <tr><td>Peso inicial no grafo</td><td class="n">0,07 (n e acaso)</td></tr>
 </table>
 <div class="aviso peq" style="margin-top:10px">Em frase simples: a 10 voltou um pouco mais do que o acaso daria, mas uma em cada quatro Megas embaralhadas faz o mesmo. Só o 15, olhando a parte guardada (2.875–3.041), pode dizer se é real.</div>
 <div class="sec">O que você acha?</div>
 <div class="bt-row" style="margin-top:0"><span class="mini">é sorte, arquivar</span><span class="mini">já sabia</span><span class="mini">não faz sentido</span><span class="mini">continua desconfiado</span></div>
 <div class="peq sub" style="margin-top:6px">Cada clique vira um episódio no grafo (origem douglas_feedback), com o tamanho da amostra junto.</div>
 <div class="bt-row"><a class="btn" href="tela_08_ponte_mcr15.html" data-ico="compartilhar">Conferir no 15</a><a class="btn s" href="tela_12_relatorio.html" data-ico="salvar">Exportar gráfico</a><a class="btn s" href="tela_06_achados.html" data-ico="lista">Voltar</a></div>
</div>'''
moldura("07", "detalhe_achado", "Detalhe do achado", "06", "grafico", c07, ST_PADRAO, grade="78px minmax(0,1fr) 360px")

# ---------------------------------------------------------------- 08 PONTE 15
svg_ponte = '''<svg viewBox="0 0 560 300" width="100%" height="300" font-family="Segoe UI" font-size="11.5">
<defs><marker id="s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#5eead4"/></marker></defs>
<g fill="rgba(255,255,255,.05)" stroke="rgba(153,246,228,.35)">
<rect x="10" y="20" width="150" height="46" rx="10"/><rect x="10" y="90" width="150" height="46" rx="10"/><rect x="10" y="160" width="150" height="46" rx="10"/>
<rect x="205" y="110" width="150" height="70" rx="12" fill="rgba(20,184,166,.15)"/>
<rect x="400" y="30" width="150" height="62" rx="12"/><rect x="400" y="198" width="150" height="62" rx="12" fill="rgba(20,184,166,.12)"/>
<rect x="205" y="232" width="150" height="46" rx="10"/><rect x="205" y="20" width="150" height="50" rx="10"/></g>
<g fill="#e9fbf8"><text x="22" y="40">Pasta Mega (só leitura)</text><text x="22" y="110">Tabela colada / arquivo</text><text x="22" y="180">GEP e bancadas dos</text>
<text x="217" y="135" font-weight="700">Banco comum MCR</text><text x="412" y="52" font-weight="700">15 · MCR grande</text><text x="412" y="220" font-weight="700">16 · SUTIL</text>
<text x="217" y="252">Fila do executor</text><text x="217" y="40">Leitor de tabela comum</text></g>
<g fill="#9fbfbb" font-size="10.5"><text x="22" y="56">mega_historico_completo…</text><text x="22" y="126">“entendi assim”</text><text x="22" y="196">outros programas (ler só)</text>
<text x="217" y="151">mcr_comum.sqlite</text><text x="217" y="166">fontes·pistas·achados·envios</text><text x="412" y="68">massa, descoberta livre,</text><text x="412" y="82">fantasma, confirma</text>
<text x="412" y="236">poucos casos que voltam,</text><text x="412" y="250">rápido, pistas, lupa</text><text x="217" y="268">um processo pesado por vez</text><text x="217" y="56">mesma peça do item 27</text></g>
<g stroke="#5eead4" stroke-width="1.5" fill="none" marker-end="url(#s)">
<path d="M160 43 C185 43 190 45 205 45"/><path d="M160 113 C185 113 190 60 205 58"/><path d="M160 183 C180 183 190 160 205 160"/>
<path d="M280 70 L280 108"/><path d="M355 130 C380 120 385 80 398 70"/><path d="M355 160 C380 170 385 210 398 220"/>
<path d="M400 238 C375 250 370 255 357 255"/><path d="M280 232 L280 182"/><path d="M475 92 C490 140 490 160 476 196"/></g>
<text x="488" y="150" fill="#fde68a" font-size="10.5">lupa ↓</text><text x="424" y="150" fill="#fde68a" font-size="10.5">confirma ↑</text>
<text x="10" y="295" fill="#9fbfbb" font-size="10.5">núcleo estatístico mcr_nucleo v1.3: o mesmo código nos dois (sem cópia). Mudou o núcleo → baterias do 15 e do 16.</text></svg>'''
c08 = f'''
<div class="vidro painel rola">
 <h3 data-ico="compartilhar" data-t="14">Como o 15 e o 16 trabalham juntos</h3>
 <div class="cartao">{svg_ponte}</div>
 <div class="sec">Pacote TROCA_MCR v1 · P-0113 + 3 achados</div>
 <table class="peq">
  <tr><td>Tabela</td><td>referência a <span class="mono">fonte_mega v3</span> (sem cópia) · recorte 2.541–2.874</td></tr>
  <tr><td>Tipos das colunas</td><td>6 dezenas: número · data: data dia/mês · fase_lua: texto</td></tr>
  <tr><td>Pista</td><td>texto do doug + “atraso entre eventos, A=53, B=10, 2–4”</td></tr>
  <tr><td>Achados</td><td>4, cada um com N, chance de acaso, nº de testes (1.284) e estado</td></tr>
  <tr><td>Parte guardada</td><td>2.875–3.041 · o SUTIL não olhou</td></tr>
  <tr><td>Colunas pessoais</td><td>nenhuma nesta fonte (se houver, saem por padrão)</td></tr>
  <tr><td>Versão</td><td>núcleo v1.3 · contrato TROCA_MCR v1</td></tr>
  <tr><td>Impressão digital</td><td class="mono">sha256 7d21…e9 · o 15 recusa impressão repetida e pacote incompleto</td></tr>
 </table>
</div>
<div class="vidro painel rola">
 <h3 data-ico="salvar" data-t="14">Antes de mandar</h3>
 <div class="aviso peq">Vai ficar guardado no banco comum: a pista e os 4 achados, <b>como pista</b>. Só vira padrão quando o 15 confirmar com os próprios dados.</div>
 <div class="bt-row"><span class="btn" data-ico="play">Pôr na fila do 15</span><a class="btn s" href="tela_06_achados.html" data-ico="lista">Voltar à tela pequena</a></div>
 <div class="peq sub" style="margin-top:6px">Fila: <b>posição 2</b>. O 15 está rodando “Bancada fase 1”. Pela conversa, o Nerael também só põe na fila; nunca abre o 15 no meio do turno. Sem o 15, o pacote fica em <span class="mono">E:\\NERAEL_MCR\\troca\\saida\\</span> e o SUTIL segue sozinho.</div>
 <div class="sec">Envios</div>
 <div class="frase fraca"><b>P-0112</b> <span class="tag fila">na fila · 1</span><span class="acaso">enviado 16/11 11:40 · botão travado até a volta</span></div>
 <div class="frase nao"><b>P-0107</b> <span class="tag desm">desmentida</span><span class="acaso">o 15 viu 3.041 concursos; nada na parte guardada</span></div>
 <div class="frase"><b>A-0090</b> Ocrota erra em fundo escuro <span class="tag conf">confirmado</span><span class="acaso">voltou como padrão mcr:… e o SUTIL ligou o nó por “eh”</span></div>
 <div class="sec">Discordância</div>
 <div class="aviso rosa peq">Você rejeitou <b>A-0071</b> (“frete sobe no fim do mês”) com 148 linhas. O 15 confirmou com 12.400. <span class="mini" style="margin-left:4px">rever a pergunta</span></div>
 <div class="sec">Lupa (o 15 pede ao 16)</div>
 <div class="frase">O 15 achou “ciclo fraco de 7 concursos”. Procurar pedaços pequenos que se repetem dentro dele?<div class="acoes"><a class="mini" href="tela_05_varredura.html">abrir na varredura</a></div></div>
</div>'''
moldura("08", "ponte_mcr15", "Ponte com o 15 (MCR grande)", "08", "mcr", c08,
        '<span>contrato TROCA_MCR v1</span><span>15 em v1.3 · 16 em v1.3: iguais</span><span style="margin-left:auto">o que vem do 16 entra no 15 só como pista</span>', grade="78px minmax(0,1fr) 380px")

# ---------------------------------------------------------------- 09 TREINO
c09 = '''
<div class="vidro painel rola">
 <h3 data-ico="camada" data-t="14">Treino com os dados dos outros programas · só leitura</h3>
 <table class="peq">
  <tr><th></th><th>Fonte</th><th class="n">Nós</th><th class="n">Episódios</th><th>O que dá para aprender</th></tr>
  <tr><td><span class="chk on">✓</span></td><td>Bancada 16/11 · 19 arquivos achados_iNN.json</td><td class="n">—</td><td class="n">1.336 achados</td><td>falhas que se repetem entre programas</td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">ocrota.gep.sqlite</td><td class="n">1.455</td><td class="n">2.899</td><td>onde a leitura de letras erra</td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">amor_explosivo.gep.sqlite</td><td class="n">227</td><td class="n">695</td><td>o que o jogador repete</td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">ota.gep.sqlite</td><td class="n">226</td><td class="n">411</td><td>tipos de tela que voltam</td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">hipnolab.gep.sqlite</td><td class="n">905</td><td class="n">202</td><td>sessões e respostas</td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">videos_facebook.gep.sqlite</td><td class="n">533</td><td class="n">125</td><td>vídeos parecidos</td></tr>
  <tr><td><span class="chk on">✓</span></td><td class="mono">orfeu.gep.sqlite</td><td class="n">47</td><td class="n">12</td><td>poucos dados: bom teste do “poucos dados”</td></tr>
  <tr><td><span class="chk">–</span></td><td class="mono">cis · baixador · bim</td><td class="n">280</td><td class="n">0</td><td>sem episódios ainda: só estrutura</td></tr>
  <tr><td><span class="chk on">✓</span></td><td>Mega (pasta alvo)</td><td class="n">—</td><td class="n">3.041 concursos</td><td>régua de acaso: sorteio de verdade</td></tr>
 </table>
 <div class="sec" data-ico="fio" data-t="13">Padrões de melhoria achados na bancada (16/11 10:05)</div>
 <div class="frase"><span class="pd">Poucos dados (14 achados, 6 programas):</span> leitura do Excel brasileiro (vírgula decimal, datas) volta em programas diferentes.<span class="acaso">Pequeno e repetido: é um padrão sutil. Sugestão: um só leitor de tabela (o do 27) para todos. <span class="tag cand">candidato</span></span></div>
 <div class="frase">Chance de acaso e “poucos dados” pedidos em 13 programas (68 achados).<span class="acaso">Oferecer o mcr_nucleo como peça comum para Tarot (11), Neuróbica (12) e ASTRAL (28). <span class="tag cand">candidato</span></span></div>
 <div class="frase">Dados pessoais em 19 de 19 programas (86 achados) · versão de contrato em 18 (123) · fila de processo pesado em 13 (51).<span class="acaso">Comuns demais para serem “sutis”: vão ao 15 como padrão de massa. <span class="tag fila">enviado ao 15</span></span></div>
 <div class="frase nao">“Trava/RAM/congela” citados em 492 achados de 19 programas.<span class="acaso">Contagem de palavras infla (“travar o botão” também conta). Precisa leitura por sentido antes de valer.</span></div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="relogio" data-t="14">Quando roda</h3>
 <div class="peq" style="line-height:1.55">Pela fila do executor de fundo, com o PC ocioso. Um processo por vez, leitura paginada, teto de RAM. Os arquivos dos outros programas são abertos <b>só para leitura</b>; nada é escrito neles.</div>
 <div class="sec">O que vira grafo</div>
 <div class="peq" style="line-height:1.55">Só o <b>tipo</b> da melhoria (ex.: <span class="mono">sutil:melhoria:leitor_excel_br</span>), com quantos programas e achados a sustentam. Nomes de coluna e valores nunca viram nó.</div>
 <div class="sec">Próxima rodada</div>
 <table class="peq"><tr><td>Bancada (nova versão)</td><td class="n">quando sair</td></tr><tr><td>GEP com episódios novos</td><td class="n">+214 desde ontem</td></tr><tr><td>Régua de acaso</td><td class="n">diária 06:00</td></tr></table>
 <div class="bt-row"><a class="btn" href="tela_05_varredura.html" data-ico="busca">Analisar selecionadas</a><a class="btn s" href="tela_10_grafo.html" data-ico="grafo">Ver no grafo</a></div>
</div>'''
moldura("09", "treino_programas", "Treino com outros programas", "09", "", c09,
        '<span>9 grafos GEP em E:\\NERAEL_GEP · 4.344 episódios</span><span>bancada: 1.336 achados (469 alta · 703 média · 164 baixa)</span><span style="margin-left:auto">só leitura</span>', grade="78px minmax(0,1fr) 330px")

# ---------------------------------------------------------------- 10 GRAFO
svg_g = '''<svg viewBox="0 0 640 400" width="100%" height="400" font-family="Segoe UI" font-size="11">
<g stroke="rgba(153,246,228,.35)" stroke-width="1.4">
<line x1="320" y1="200" x2="150" y2="90"/><line x1="320" y1="200" x2="500" y2="90"/><line x1="320" y1="200" x2="140" y2="300"/><line x1="320" y1="200" x2="500" y2="310"/>
<line x1="150" y1="90" x2="60" y2="40"/><line x1="500" y1="90" x2="600" y2="40"/><line x1="140" y1="300" x2="60" y2="370"/><line x1="500" y1="310" x2="600" y2="370"/>
<line x1="320" y1="200" x2="320" y2="60"/></g>
<g stroke="#fde68a" stroke-dasharray="4 3" stroke-width="1.4"><line x1="320" y1="200" x2="320" y2="350"/><line x1="500" y1="90" x2="560" y2="200"/></g>
<circle cx="320" cy="200" r="30" fill="rgba(20,184,166,.35)" stroke="#5eead4" stroke-width="2"/>
<g fill="rgba(255,255,255,.07)" stroke="rgba(153,246,228,.5)"><circle cx="150" cy="90" r="20"/><circle cx="500" cy="90" r="20"/><circle cx="140" cy="300" r="20"/><circle cx="500" cy="310" r="20"/><circle cx="320" cy="60" r="16"/></g>
<g fill="rgba(251,191,36,.25)" stroke="#fbbf24"><circle cx="60" cy="40" r="10"/><circle cx="600" cy="40" r="10"/><circle cx="60" cy="370" r="10"/><circle cx="600" cy="370" r="10"/></g>
<g fill="rgba(165,180,252,.25)" stroke="#a5b4fc"><rect x="270" y="340" width="100" height="24" rx="12"/><rect x="520" y="190" width="100" height="24" rx="12"/></g>
<g fill="#e9fbf8" text-anchor="middle"><text x="320" y="196" font-weight="700">sutil:achado</text><text x="320" y="210">atraso_eventos</text>
<text x="150" y="124">sutil:achado:defeito_de_dado</text><text x="500" y="124">sutil:melhoria:leitor_excel_br</text><text x="140" y="334">sutil:achado:formato_do_jogo</text><text x="500" y="344">sutil:pista:P-0113</text><text x="320" y="38">sutil:achado:repeticao_curta</text>
<text x="320" y="356" fill="#c7d2fe">mcr:atraso</text><text x="570" y="206" fill="#c7d2fe">regiao:leitor27</text></g>
<g fill="#fde68a" font-size="10" text-anchor="middle"><text x="60" y="22">já sabia ×3</text><text x="600" y="22">6 programas</text><text x="60" y="392">ok ×2</text><text x="600" y="392">sorte? ×1</text></g>
<text x="330" y="290" fill="#fde68a" font-size="10.5">eh →</text><text x="535" y="160" fill="#fde68a" font-size="10.5">eh →</text></svg>'''
c10 = f'''
<div class="vidro painel">
 <h3 data-ico="grafo" data-t="14">Grafo de aprendizado · E:\\NERAEL_GEP\\sutil.gep.sqlite (contrato GEP V1)</h3>
 <div class="g4" style="margin-bottom:8px"><div class="kpi"><b>214</b><small>nós</small></div><div class="kpi"><b>389</b><small>arestas</small></div><div class="kpi"><b>1.106</b><small>variáveis</small></div><div class="kpi"><b>57</b><small>episódios</small></div></div>
 <div class="cartao">{svg_g}</div>
 <div class="peq sub" style="margin-top:6px">Verde: tipo de achado do SUTIL · amarelo: episódios de feedback · lilás: nós de outros donos (15 e 27), ligados por “eh” em vez de copiados.</div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="raiox" data-t="14">Nó selecionado</h3>
 <div class="mono peq" style="margin-bottom:8px">sutil:achado:atraso_eventos</div>
 <table class="peq">
  <tr><td>n_amostra</td><td class="n">33</td></tr><tr><td>chance_acaso</td><td class="n">0,28</td></tr><tr><td>testes_na_rodada</td><td class="n">1</td></tr>
  <tr><td>versao_nucleo</td><td class="n">1.3</td></tr><tr><td>estado</td><td class="n">pista_nao_confirmada</td></tr><tr><td>peso_inicial</td><td class="n">0,07</td></tr>
  <tr><td>confirmacoes_15</td><td class="n">0</td></tr><tr><td>rejeicoes_doug</td><td class="n">0</td></tr><tr><td>eh</td><td class="n">mcr:atraso</td></tr></table>
 <div class="sec">Regras do grafo</div>
 <div class="peq" style="line-height:1.55">• Nome de coluna e valor nunca viram nó; só o tipo de achado.<br>• Peso inicial cresce com N e cai com a chance de acaso.<br>• Achado com “analisar sem aprender” não entra.<br>• Pista só sobe de peso quando o 15 confirma.</div>
 <div class="sec">Origem dos episódios</div>
 <table class="peq"><tr><td>douglas_feedback</td><td class="n">19</td></tr><tr><td>uso_programa</td><td class="n">31</td></tr><tr><td>simulacao_propria (régua)</td><td class="n">7</td></tr></table>
 <div class="peq sub" style="margin-top:6px">O leitor de tabela, o núcleo e esta tela são <b>infraestrutura escrita pelo Claude</b> (claude_infraestrutura), não aprendizado do Nerael. Nenhum modelo de IA baixado dentro do programa.</div>
 <div class="bt-row"><span class="btn s" data-ico="escudo">Validar (validar_gep.py)</span><a class="btn s" href="tela_06_achados.html" data-ico="fio">Achados</a></div>
</div>'''
moldura("10", "grafo", "Grafo de aprendizado", "10", "", c10,
        '<span>ids “sutil:…” · tabelas gep_nos / gep_arestas / gep_variaveis / gep_episodios / gep_meta</span><span style="margin-left:auto">importador para o cérebro: ainda não escrito</span>', grade="78px minmax(0,1fr) 340px")

# ---------------------------------------------------------------- 11 RÉGUA
def barra_par(y, rot, anun, med, ok):
    cor = "#4ade80" if ok else "#fb7185"
    return (f'<text x="0" y="{y+12}" fill="#e9fbf8" font-size="11.5">{rot}</text>'
            f'<rect x="230" y="{y}" width="{anun*30}" height="8" rx="3" fill="rgba(255,255,255,.25)"/>'
            f'<rect x="230" y="{y+10}" width="{med*30}" height="8" rx="3" fill="{cor}"/>'
            f'<text x="{236+max(anun,med)*30}" y="{y+16}" fill="{cor}" font-size="11">{str(med).replace(".", ",")}%</text>')
svg_r = ('<svg viewBox="0 0 560 170" width="100%" height="170" font-family="Segoe UI">'
         + barra_par(5, "A · 2.000 tabelas aleatórias", 5, 4.6, True)
         + barra_par(40, "B · Mega embaralhada ×200", 5, 3.9, True)
         + barra_par(75, "E · sensores (sem ajuste vizinhos)", 5, 6.8, False)
         + barra_par(110, "E · sensores (com ajuste vizinhos)", 5, 4.9, True)
         + '<line x1="380" y1="0" x2="380" y2="140" stroke="#fde68a" stroke-dasharray="3 3"/><text x="384" y="158" fill="#fde68a" font-size="10.5">meta 5%</text>'
         + '<text x="230" y="158" fill="#9fbfbb" font-size="10.5">cinza: anunciado · cor: medido</text></svg>')
c11 = f'''
<div class="vidro painel rola">
 <h3 data-ico="regua" data-t="14">Régua de acaso · o programa prova que não inventa achados</h3>
 <div class="cartao" style="margin-bottom:10px">{svg_r}</div>
 <table class="peq">
  <tr><th>Bateria</th><th>O que mede</th><th class="n">Resultado</th><th>Estado</th></tr>
  <tr><td>A · tabelas aleatórias</td><td>8 a 5.000 linhas, 2 a 40 colunas: quantas mostram algum achado</td><td class="n">4,6%</td><td class="ok">passa</td></tr>
  <tr><td>B · Mega embaralhada</td><td>achados fora do “formato do jogo” por rodada</td><td class="n">3,9%</td><td class="ok">passa</td></tr>
  <tr><td>C · 30 colagens BR</td><td>vírgula, R$, %, #N/D, #DIV/0!, 45932, “;”, cp1252, totais, mesclas</td><td class="n">29 / 30</td><td class="er">1 falha</td></tr>
  <tr><td>D · 5 tabelas do doug</td><td>o achado que você espera de cada uma (critério de pronto)</td><td class="n">0 / 5</td><td class="avt">esperando você</td></tr>
  <tr><td>E · séries de sensor</td><td>leituras vizinhas dependentes, picos isolados</td><td class="n">4,9%</td><td class="ok">passa com ajuste</td></tr>
  <tr><td>F · portão do núcleo</td><td>qualquer mudança no mcr_nucleo roda A+B+C+E aqui e a bateria do 15</td><td class="n">v1.3</td><td class="ok">liberado</td></tr>
 </table>
 <div class="aviso rosa peq" style="margin-top:10px">Falha C-17: cabeçalho em duas linhas com célula mesclada (“Vendas” sobre “Qtd | R$”). O leitor juntou como “Vendas Qtd” e “R$”. Correção proposta: perguntar quando a 1ª linha tiver células vazias seguidas.</div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="alvo" data-t="14">Bateria D: falta você</h3>
 <div class="peq" style="line-height:1.55">Mande 5 tabelas reais suas e escreva, para cada uma, o que você espera que o SUTIL encontre. O programa só fica “pronto” quando achar esses 5.</div>
 <div class="campo peq" style="margin-top:8px">1. ________ espero: ________<br>2. ________ espero: ________<br>3. …</div>
 <div class="sec">Última rodada</div>
 <table class="peq"><tr><td>Quando</td><td class="n">16/11 06:00</td></tr><tr><td>Tempo</td><td class="n">11 min</td></tr><tr><td>Processo</td><td class="n">1, fila do executor</td></tr><tr><td>RAM máx.</td><td class="n">1,1 GB</td></tr></table>
 <div class="bt-row"><span class="btn" data-ico="play">Rodar régua (pela fila)</span><a class="btn s" href="tela_02_entrada.html" data-ico="lista">Abrir colagem C-17</a></div>
</div>'''
moldura("11", "regua_acaso", "Régua de acaso", "11", "", c11,
        '<span>simulacao_propria → grafo (7 episódios)</span><span style="margin-left:auto">meta de falsos: 5% · ajuste: Benjamini–Hochberg</span>', grade="78px minmax(0,1fr) 330px")

# ---------------------------------------------------------------- 12 RELATÓRIO
c12 = '''
<div class="vidro painel rola">
 <h3 data-ico="nota" data-t="14">Prévia do relatório</h3>
 <div class="cartao" style="background:rgba(255,255,255,.06);padding:18px 22px;line-height:1.55;font-size:13px">
  <div style="font-size:18px;font-weight:700">Padrões sutis · Mega 2.541–2.874</div>
  <div class="sub peq">16/11/2026 14:32 · SUTIL núcleo v1.3 · análise rápida completa · 1.284 testes · fonte dos dados: resultados oficiais da Mega-Sena (Caixa Econômica Federal), cópia em mega_historico_completo.xlsx</div>
  <p style="margin-top:10px"><b>Sua pista P-0113:</b> Poucos dados (33): a 10 voltou em 2–4 concursos 11 vezes depois da 53; o acaso dá cerca de 9. De cada 100 Megas embaralhadas, 28 mostram isso. Pista não confirmada; mandada ao 15.</p>
  <p style="margin-top:6px"><b>Defeitos de dado:</b> 12 linhas quase duplicadas na mega_formulas.xlsx (2.611–2.633); 7 fases lunares com provável fuso trocado.</p>
  <p style="margin-top:6px"><b>Formato do jogo (não é padrão):</b> soma entre 141 e 225 em 80% dos concursos.</p>
  <p style="margin-top:6px"><b>De fora:</b> 1.390 pares com menos de 5 casos; 2.361 fórmulas que não melhoravam. Lista no anexo.</p>
  <svg viewBox="0 0 520 90" width="100%" height="90" style="margin-top:8px"><polyline points="0,70 60,62 120,66 180,40 240,48 300,30 360,44 420,36 480,50" fill="none" stroke="#5eead4" stroke-width="2"/><text x="484" y="54" fill="#5eead4" font-size="11">10 após 53</text>
  <polyline points="0,60 60,58 120,57 180,55 240,56 300,54 360,55 420,53 480,54" fill="none" stroke="#fbbf24" stroke-width="2" stroke-dasharray="5 3"/><text x="484" y="66" fill="#fbbf24" font-size="11">acaso</text></svg>
 </div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="salvar" data-t="14">Exportar</h3>
 <div class="cfg"><span class="chk on">✓</span>Markdown (relatório em frases)</div>
 <div class="cfg"><span class="chk on">✓</span>CSV dos achados <span class="v">células = + − @ ganham apóstrofo</span></div>
 <div class="cfg"><span class="chk">&nbsp;</span>XLSX só valores <span class="v">sem fórmulas ativas</span></div>
 <div class="cfg"><span class="chk on">✓</span>PNG do gráfico <span class="v">cores seguras · nome na ponta</span></div>
 <div class="cfg"><span class="chk on">✓</span>Anexo: testes feitos e de fora</div>
 <div class="rotulo">Fonte dos dados (crédito obrigatório em CC-BY)</div><div class="campo peq">Mega-Sena · Caixa Econômica Federal (resultados oficiais)</div>
 <div class="rotulo">Destino</div><div class="campo mono peq">E:\\NERAEL_MCR\\resultados\\i16\\2026-11-16_1432_mega\\</div>
 <div class="peq sub" style="margin-top:6px">Links que vierem nas células nunca são abertos. Colunas pessoais escondidas continuam escondidas na exportação.</div>
 <div class="bt-row"><span class="btn" data-ico="salvar">Exportar</span><span class="btn s" data-ico="chat">Copiar frases para a conversa</span><a class="btn s" href="tela_06_achados.html" data-ico="lista">Voltar</a></div>
</div>'''
moldura("12", "relatorio", "Relatório e exportação", "12", "", c12,
        '<span>o relatório diz quantos testes foram feitos e o que ficou de fora</span><span style="margin-left:auto">resultados sempre no E:</span>', grade="78px minmax(0,1fr) 380px")

# ---------------------------------------------------------------- 13 CONFIGURAÇÕES
def cfg(t, v, sw=None):
    s = "" if sw is None else f'<span class="sw{" on" if sw else ""}"></span>'
    vv = f'<span class="v">{v}</span>' if v else ""
    return f'<div class="cfg">{s}{t}{vv}</div>'
c13 = ('<div class="vidro painel rola"><h3 data-ico="engrenagem" data-t="14">Configurações</h3><div class="g2" style="gap:18px">'
       '<div><div class="sec">Limites do modo leve</div>'
       + cfg("Teto de linhas (acima: vai ao 15)", "50.000") + cfg("Teto de colunas", "60") + cfg("Testes por rodada", "2.000")
       + cfg("Mínimo de linhas por achado", "5") + cfg("Embaralhamentos por teste", "9.999")
       + '<div class="sec">Chance de acaso</div>'
       + cfg("Meta de falsos achados", "5%") + cfg("Ajuste pelo número de testes", "Benjamini–Hochberg ▾")
       + cfg("Conta para séries no tempo (vizinhos)", "automática") + cfg("Teste de tirar 1 linha", "", True)
       + '<div class="sec">Leitura</div>'
       + cfg("Decimal", "automático (vírgula BR) ▾") + cfg("Datas ambíguas", "dia/mês") + cfg("Vazio vira", "falta (nunca zero)")
       + cfg("Separar linhas de total e cabeçalho repetido", "", True) + cfg("Avisar saltos de 10×, 100×, 1000×", "", True)
       + '</div><div><div class="sec">Privacidade</div>'
       + cfg("Esconder colunas que pareçam CPF, e-mail, telefone, nome, endereço", "", True)
       + cfg("Tabela de terceiros: “analisar sem aprender” por padrão", "", True)
       + cfg("Rascunho automático único (apagado ao fechar normal)", "", True)
       + '<div class="sec">Ligação com o 15</div>'
       + cfg("Banco comum", "E:\\NERAEL_MCR\\mcr_comum.sqlite") + cfg("Pasta de troca", "E:\\NERAEL_MCR\\troca\\")
       + cfg("Contrato", "TROCA_MCR v1") + cfg("Avisar se o núcleo do 15 for outra versão", "", True)
       + '<div class="sec">Desempenho</div>'
       + cfg("Placa de vídeo", "auto: tenta e cai para o processador ▾") + cfg("Teto de RAM", "2 GB") + cfg("Leitura paginada (paginacao.py)", "", True)
       + '<div class="sec">Pastas</div>'
       + cfg("Alvo Mega (somente leitura)", "D:\\…\\Machine_Learning_2") + cfg("Resultados", "E:\\NERAEL_MCR\\resultados\\i16\\")
       + cfg("Grafo", "E:\\NERAEL_GEP\\sutil.gep.sqlite")
       + '<div class="bt-row"><span class="btn" data-ico="salvar">Salvar</span><span class="btn s">Restaurar padrão</span><a class="btn s" href="tela_11_regua_acaso.html" data-ico="regua">Rodar régua depois de mudar</a></div>'
       '</div></div></div>'
       '<div class="vidro painel rola"><h3 data-ico="livro" data-t="14">Por que estes valores</h3><div class="peq" style="line-height:1.6">'
       '<p><b>50.000 linhas:</b> acima disso a tela pequena trava; o 15 tem banco e leitura paginada.</p>'
       '<p style="margin-top:6px"><b>Mínimo 5 linhas:</b> menos que isso o achado pode apontar uma pessoa só.</p>'
       '<p style="margin-top:6px"><b>Benjamini–Hochberg:</b> controla quantos dos achados mostrados são falsos. Bonferroni fica como opção mais dura.</p>'
       '<p style="margin-top:6px"><b>9.999 embaralhamentos:</b> a menor chance mostrável é 1 em 10.000.</p>'
       '<p style="margin-top:6px"><b>Mudou algo aqui?</b> A régua roda de novo; se a meta de 5% estourar, a mudança volta.</p></div></div>')
moldura("13", "configuracoes", "Configurações", "13", "", c13,
        '<span>mudanças em acaso ou leitura disparam a régua</span><span style="margin-left:auto">versão SUTIL 0.1 (desenho)</span>', grade="78px minmax(0,1fr) 300px")

# ---------------------------------------------------------------- 14 AJUDA
c14 = '''
<div></div>
<div class="vidro painel rola" style="opacity:.92">
 <div class="g4 realce" style="margin-bottom:12px">
  <div class="kpi"><b>1.284</b><small>testes feitos nesta tabela</small></div><div class="kpi"><b>3</b><small>passaram o ajuste</small></div>
  <div class="kpi av"><b>28/100</b><small>sua pista: sorte provável</small></div><div class="kpi"><b>0</b><small>palpites de jogo</small></div></div>
 <div class="frase fraca realce" style="margin-top:62px"><span class="pd">Poucos dados (33):</span> depois de sair a 53, a 10 voltou em 2–4 concursos 11 vezes; o acaso dá cerca de 9.<span class="acaso">De cada 100 Megas embaralhadas, 28 mostram isso também. · <span class="tag pista">pista não confirmada</span></span>
  <div class="acoes"><span class="mini">detalhe e gráfico</span><span class="mini">conferir no 15</span><span class="mini realce">é sorte, arquivar</span></div></div>
 <div class="frase estr realce" style="margin-top:84px">Soma das 6 dezenas entre 141 e 225 em 80% dos concursos.<span class="acaso">Formato do jogo, não padrão do sorteio.</span></div>
 <div class="sec" style="margin-top:80px">Primeiros passos</div>
 <div class="g4 peq"><div class="passo"><i>1</i><div>Cole ou escolha a Mega.</div></div><div class="passo"><i>2</i><div>Confira o “entendi assim”.</div></div><div class="passo"><i>3</i><div>Diga o que desconfia (opcional).</div></div><div class="passo"><i>4</i><div>Leia as frases; mande ao 15 o que valer.</div></div></div>
 <div class="bt-row"><a class="btn" href="tela_06_achados.html" data-ico="mais">Sair do modo instrução</a><a class="btn s" href="tela_01_inicio.html" data-ico="estrela">Ir ao início</a></div>
</div>
<div class="vidro painel rola">
 <h3 data-ico="livro" data-t="14" style="margin-top:96px">Modo instrução</h3>
 <div class="peq" style="line-height:1.55">Cada balão amarelo explica uma ferramenta. Clique em qualquer item para ver o balão dele; tecla F1 liga e desliga. Os balões não fazem nada sozinhos: só explicam.</div>
 <div class="sec">Ferramentas da barra</div>
 <table class="peq"><tr><td>Colar / Abrir</td><td>tela 02</td></tr><tr><td>Mega</td><td>tela 03</td></tr><tr><td>Pista / Fórmula</td><td>tela 04</td></tr><tr><td>Achar</td><td>tela 05</td></tr><tr><td>Gráfico</td><td>tela 07</td></tr><tr><td>Ao 15</td><td>tela 08</td></tr></table>
</div>'''
balas = [
    (100, 115, 1, "<b>Colar / Abrir:</b> cola do Excel ou abre CSV/XLSX. Antes de calcular, mostra como leu cada coluna."),
    (100, 230, 2, "<b>Mega:</b> lê a pasta Machine_Learning_2 sem gravar nada nela. O mesmo espelho do 15."),
    (100, 320, 3, "<b>Pista e Fórmula:</b> o que você desconfia é testado primeiro e à parte. Fórmula só aceita conta, nunca código."),
    (100, 455, 4, "<b>Gráfico:</b> mostra o achado contra 9.999 tabelas embaralhadas."),
    (100, 530, 5, "<b>Ao 15:</b> põe o pacote na fila do MCR grande; nunca abre um segundo processo pesado."),
    (360, 196, 6, "<b>Testes feitos:</b> quanto mais testes, mais achados de sorte. Este número entra na conta."),
    (360, 382, 7, "<b>“Poucos dados (N):”</b> sempre escrito no começo. N = quantos casos sustentam a frase."),
    (700, 382, 8, "<b>Seu retorno:</b> “é sorte”, “já sabia”, “não faz sentido” viram episódio no grafo."),
    (360, 540, 9, "<b>Formato do jogo:</b> coisas que todo sorteio tem. Marcadas para não parecerem descoberta."),
    (1150, 112, 10, "<b>Abas:</b> Treino lê os dados dos outros programas; Régua prova que o acaso está bem contado."),
    (1150, 760, 11, "<b>Barra de baixo:</b> processador ou placa, RAM, versão do núcleo (igual à do 15)."),
]
extra14 = "".join(f'<div class="ajuda" style="left:{x}px;top:{y}px"><b class="nn">{n}</b>{t}</div>' for x, y, n, t in balas)
moldura("14", "ajuda", "Ajuda · modo instrução", "14", "", c14, ST_PADRAO, grade="78px 236px minmax(0,1fr) 300px", extra=extra14)
print("ok")
