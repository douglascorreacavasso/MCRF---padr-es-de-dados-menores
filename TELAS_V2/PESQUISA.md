# SUTIL (item 16) — pesquisa para o desenho V2

*Claude, 16/11/2026. Pesquisa na internet mais funda que a do desenho de 13/11 (que só citou Excel, Power BI e Julius pelo nome). Cada fonte diz o que foi aproveitado no desenho.*

## 1. Concorrentes e ferramentas

| Ferramenta | O que faz | O que o SUTIL aproveita | Falha dela que o SUTIL corrige |
| --- | --- | --- | --- |
| Excel · Analisar Dados (antigo "Ideias") | 4 tipos de achado: tendência, valor fora do normal, maioria vinda de um fator, ranking | lista **curta e fixa** de famílias de teste (F1–F8 na tela 05) | não diz quantos testes fez nem a chance de acaso; sem pista do usuário |
| Power BI · Key Influencers | mostra o que mais pesa num resultado; filtra fatores com teste de Wald (p 0,05) | filtro por número de casos (mínimo 5 linhas por achado) | pede ~1.000 linhas para funcionar; amostra e corta para 10 mil; fraco com poucos dados — justamente o terreno do 16 |
| Julius AI | conversa em linguagem natural sobre a planilha, gráficos | perguntas curtas sobre a tabela pela conversa do Nerael | nuvem e modelo de linguagem de fora; não guarda padrões nem feedback |
| STUMPY (Matrix Profile) | acha subsequências que se repetem (motivos) e anomalias em séries | família F1 "repetição curta" (janelas 3–9) e a lupa dentro de achados do 15 | precisa escolher a janela; com série curta, poucas subsequências — por isso "Poucos dados (N)" |
| SciPy `permutation_test` | chance de acaso por embaralhamento, exata em amostras pequenas | régua do núcleo: 9.999 embaralhamentos por teste | — |
| charset-normalizer + `csv.Sniffer` / CleverCSV | descobrem codificação (cp1252) e separador (`;`) | leitor de tabela comum ("entendi assim", tela 02) | Sniffer erra em amostra curta → mostrar e pedir confirmação |
| defusedcsv / OWASP CSV Injection | apóstrofo antes de células com `= + - @` | exportação segura (tela 12) | apóstrofo pode ser removido pelo Excel → também XLSX só valores |

## 2. Estatística para poucos dados (o centro do programa)
- **Muitos testes fabricam achados.** O procedimento de Benjamini–Hochberg controla a taxa de falsos entre os achados mostrados; Bonferroni é mais duro e serve quando há poucos testes. O SUTIL mostra o número de testes no topo e ajusta por ele.
- **p de embaralhamento nunca zero:** usar (b+1)/(m+1). Com 9.999 embaralhamentos, a menor chance mostrável é 1 em 10.000.
- **Um ponto decide tudo com poucos dados:** diagnóstico de tirar 1 linha (jackknife, distância de Cook). O SUTIL repete cada achado tirando 1 linha e avisa quando some.
- **Séries no tempo (sensores):** leituras vizinhas dependem umas das outras; o teste de Ljung–Box perde controle com muitos atrasos em série curta (usar no máximo n/4 atrasos). Daí a família F5 com "conta de vizinhos" e a bateria E da régua.
- **Loterias:** estudos com o 6/49 da Romênia (2.706 sorteios) não acharam desvio do acaso pelo qui-quadrado; ensaios mostram que quase todo "padrão" de loteria some depois do ajuste por muitos testes. A Mega serve como **régua negativa**: o que aparece também na Mega embaralhada é sorte.

## 3. Dados do domínio
- **Mega-Sena:** fonte oficial é o portal Loterias Caixa; existe conjunto aberto CC BY 4.0 (ValorFinal) com histórico desde 11/03/1996 e soma de verificação SHA-256. No PC do doug, a pasta alvo `D:\PROGRAMAS\MY_AI\MEGA SENA\Machine_Learning_MEGA\Machine_Learning_2` tem `Dados_mega_formulas\mega_historico_completo.xlsx`, `mega_formulas.xlsx`, `regras_NL1.json`, `dados_lua\`, `Resultados\similaridade_temporal_*.xlsx`; `dados_sena\DATASET3.db` está com 0 bytes e `TESTE\patterns.db` tem a tabela `patterns` vazia (verificado só leitura em 16/11).
- **Dados dos outros programas (verificado só leitura em 16/11):** 9 grafos em `E:\NERAEL_GEP` (ocrota 1.455 nós/2.899 episódios; amor_explosivo 227/695; ota 226/411; hipnolab 905/202; videos_facebook 533/125; orfeu 47/12; cis, baixador e bim sem episódios). Bancada 16/11: 19 arquivos, 1.336 achados (469 alta, 703 média, 164 baixa).
- **LGPD:** princípio da necessidade (só o necessário para a finalidade); dado anonimizado fica fora da lei só se a anonimização não puder ser revertida; pseudonimização (código no lugar do nome) ainda é dado pessoal. Daí: colunas pessoais escondidas por padrão, mínimo de 5 linhas por achado, e "analisar sem aprender".

## 4. Fontes
1. Microsoft — Analyze Data in Excel: https://support.microsoft.com/excel/analyze-data-in-excel
2. Microsoft Learn — Key influencers visual: https://learn.microsoft.com/en-gb/power-BI/visuals/power-bi-visualization-influencers
3. Comunidade Fabric — downsampling a 10 mil linhas no Key Influencers: https://community.fabric.microsoft.com/t5/Desktop/Key-Influencers-Impact-is-sometimes-off-wrong/m-p/3689815
4. Julius AI — recursos: https://julius.ai/features
5. DataCamp — guia do Julius AI: https://www.datacamp.com/pl/tutorial/julius-ai-guide
6. Wikipedia — False discovery rate (Benjamini–Hochberg): https://en.wikipedia.org/wiki/False_discovery_rate
7. Handbook of Biological Statistics — comparações múltiplas: https://www.biostathandbook.com/multiplecomparisons.html
8. Phipson & Smyth — "Permutation p-values should never be zero" (arXiv 1603.05766): https://arxiv.org/pdf/1603.05766
9. SciPy — `scipy.stats.permutation_test`: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html
10. STUMPY — Analyzing Motifs and Anomalies with STUMP: https://stumpy.readthedocs.io/en/latest/Tutorial_STUMPY_Basics.html
11. STUMPY — artigo JOSS: https://joss.theoj.org/papers/10.21105/joss.01504.pdf
12. CMU — diagnóstico de influência (lecture 20): https://www.stat.cmu.edu/~cshalizi/mreg/15/lectures/20/lecture-20.pdf
13. JMP — Outliers, jackknife distance: https://community.jmp.com/t5/JMP-Blog/Outliers-Episode-4-Detecting-outliers-using-jackknife-distance/m-p/364613
14. Wikipedia — Ljung–Box test: https://en.wikipedia.org/wiki/Ljung%E2%80%93Box_test
15. Rob Hyndman — Thoughts on the Ljung-Box test: https://robjhyndman.com/hyndsight/ljung-box-test/
16. OWASP — CSV Injection: https://owasp.org/www-community/attacks/CSV_Injection
17. defusedcsv (GitHub): https://github.com/raphaelm/defusedcsv
18. CleverCSV — documentação: https://clevercsv.readthedocs.io/en/latest/source/clevercsv.html
19. charset-normalizer: https://simple-repository.app.cern.ch/project/charset-normalizer
20. Estudo do 6/49 da Romênia (RePEc): https://ideas.repec.org/a/blg/reveco/v77y2025i1p13-24.html
21. Ensaio sobre testes de padrão em loteria: https://lottolaboratory.pages.dev/blog/lottery-pattern-tests/
22. ValorFinal — dataset aberto Mega-Sena (CC BY 4.0): https://valorfinal.com.br/dados/loteria-megasena
23. LGPD (texto da lei): https://www2.camara.leg.br/legin/fed/lei/2018/lei-13709-14-agosto-2018-787077-normaatualizada-pl.html
24. Mattos Filho — consulta da ANPD sobre anonimização e pseudonimização: https://www.mattosfilho.com.br/unico/anonimizacao-pseudonimizacao-direitos-titulares/
25. Cescon Barrieu — guia de anonimização da ANPD: https://cesconbarrieu.com.br/anpd-abre-consulta-a-sociedade-sobre-proposta-de-guia-de-anonimizacao-e-pseudonimizacao-para-protecao-de-dados-pessoais/

*Ressalvas honestas:* os números de mínimo de linhas do Key Influencers vêm de guias de terceiros e da comunidade, não de documento oficial; preços do Julius divergem entre fontes (não usados); não confirmei se a versão final do guia de anonimização da ANPD já saiu.
