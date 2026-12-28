# MRCF 1.2.2 — receptor neural CAIN (candidato)

Preserva o backup integral da versão 1.2.1 anterior e sua experiência. A adição conecta o MLP 8→8→1
original de CAIN (R17/laboratory) à validação prospectiva explícita. Nenhuma rede de
MRCF é copiada, combinada ou substituída. O grafo e o planner já integrados permanecem.

Após gerar uma proposta, use "Preparar validação com dados novos"; informe dois novos
lotes conforme o tamanho e correção pré-declarados; confirme independência. MRCF
executa sua análise normalmente. CAIN recusa o mesmo relatório, protocolo de tamanhos
ou correção diferente, blocos com conteúdo idêntico no próprio lote, entre lotes de
origem e entre exemplos de experiência. A declaração de independência e hashes
de igualdade exata não provam desenho amostral, nem detectam conteúdo semelhante
alterado; a responsabilidade da amostragem continua no pesquisador.

O rótulo independente observa somente estimabilidade das quatro hipóteses fixas:
1 se nenhum estado foi abstenção; 0 se o resultado nativo abstém em alguma hipótese.
Uma hipótese não replicada não é rótulo negativo. Nenhuma confirmação, p/q, causalidade,
escolha de hipótese ou potência é aprendida a partir de resultado estatístico.
Os oito descritores anteriores ao teste são tamanhos antigos/novos dos lotes,
correções e proporções de abstenção/replicação de origem. Apenas hashes de conteúdo e
sumários são persistidos na base CAIN separada (registros de evidência, ciclo,
snapshot neural), sem linhas dos lotes ou pesos MRCF. Recibos são revalidados na
reabertura, duplicatas rejeitadas; snapshot JS preserva ordem de campos e checksum.

Cold start: mínimo 20 evidências válidas, cinco ciclos distintos, ambas as classes
na parte de treino e holdout fixo. Eventual treino é candidato interno, score desativado
até aceitação independente no domínio. Nenhum treino ou uso de peso novo nesta rodada;
testes sintéticos comprovam dois recibos separados, reabertura e recusa de reutilização
com o modelo em cold-start. Não copiar estado sintético de QA aos dados reais.





## Homologação local 28/12/2026

Atualizado o canal local Candidato para 1.2.2 com o artefato da CI 52318102778
do source 25500bd2654ce3fd68f4e78358cef74841d787f9 (artifact 18060915104).
ZIP e EXE conferidos pelos SHA publicados pela CI. QA local recompilada do
mesmo source/pins, canal exclusivo instalado, smoke congelado e fluxo neural
HTTP/WebView2 aprovados; canal temporário desinstalado antes da atualização.

Backup reversível completo 1.2.1: 148 arquivos do payload com hashes conferidos,
2 arquivos do perfil de dados byte a byte, atalho e chave de registro.
No canal real 1.2.2: smoke exit 0, 153 arquivos no payload, manifesto CAIN
33/33, 38/38 arquivos CAIN idênticos à fonte e 2/2 HTML idênticos. Perfil de
Douglas preservado 2/2 hashes antes e depois. Atalho real aponta para o shell
e WebView confirma paridade de abas simples/blocos, controles e perfil isolado.

Na interface real, usando somente lotes sintéticos em perfil descartável:
3 alternativas, confirmação obrigatória de novos lotes, recibo prospectivo,
duplicata recusada, laudo nativo idêntico, rede em cold-start com 1 amostra,
0 relatórios gravados no host, 0 erros JS e 0 requisições externas da aplicação.
Nenhuma experiência QA foi copiada ao perfil real. Não houve treino nem
pontuação neural de produção. MRC ativo e MRCF histórico 1.1 intocados.

Ver recibo comprovável em evidencias-cain-r24/PROOF-PRODUCTION-NEURAL-1.2.2.json.
Branch candidata/PR, sem promoção da main.
