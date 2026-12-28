# MRCF Técnico por blocos 1.2.1 — conexão CAIN R24

## Novo recurso opcional
A bancada de blocos mantém todos os cálculos, hipóteses, correções e a autoridade do resultado 1.2.0.
No fluxo normal, quando algum teste nativo não replica, a opção marcada por padrão propõe novos desenhos de validação CAIN; o usuário pode desmarcá-la ou solicitar manualmente pelo botão separado
"Explorar alternativas com CAIN R24". O receptor envia apenas um contrato tipado de revisão;
não envia linhas, medidas, arquivos, comandos, pesos ou o laudo. R24 oficial e suas dependências
foram copiados de seu pacote de publicação, sem alteração. O planner busca até três combinações distintas de tamanhos de lotes de descoberta e confirmação e correções BY/Holm, em gramática tipada; ambos os tamanhos diferem dos originais. As alternativas são desenhos prospectivos que exigem dados novos independentes, sem reutilização dos lotes ou teste repetido oportunista (correção pré-declarada, quatro hipóteses fixas). Python reproduz independentemente cada
caminho, estado-alvo e orçamento. Nenhum caminho é aplicado ao laudo, ao grafo de MRCF ou à
decisão estatística. O componente é exclusivamente consultivo para benchmark técnico civil.

## Experiência separada
A proposta é associada ao ID de relatório calculado nesta sessão. Propostas verificadas são gravadas nesta base separada, deduplicadas por recibo, sem alterar o laudo. Feedback explícito
"Útil"/"Não útil" atualiza acertos/erros pelo grafo original CAIN R17, via bridge local
restrita. Regras, relatórios e grafo nativos de MRCF não são alterados por feedback;
a base separada `cain24-mrcf-experiencia.sqlite` mantém recibos únicos, pesos de arestas
e origem de revisão do mesmo receptor, sem dados crus. O grafo CAIN consulta suas
preferências na próxima exploração; não há seleção automática de hipótese, promoção de
pesos neurais, integração de simulação espacial/pulsos do core 3D, nem prova de ganho
universal. Reinício recupera experiência durável, sem reprocessar o banco do MRCF.
Sem Node.js ou resposta válida, retorna fallback e mantém a análise nativa. Node.js local
é pré-requisito somente para opção CAIN; Windows .NET 10 e WebView2 para janela nativa.

## QA limitado
A prova `prova_cain.py` usa só perfis descartáveis e dados sintéticos. Cobre
paridade estatística, variantes verificadas, origem e recibo inválido, replay,
feedback, idempotência, colisão de veredito, integridade da base separada,
peso real de grafo e consulta após reinício. Três desenhos distintos foram executados na bancada com controles sintéticos positivos/nulos, nenhum nulo replicado. Sem estimativa de poder, eficácia universal ou prova em dados reais. Não treina rede neural, não faz aposta,
não infere causalidade, não toca MRC ativo ou MRCF 1.1.0 histórico.
Compilação via `build.ps1`; use instalador 1.2.1 apenas após prova da versão.
O script legado setup.ps1 é o protocolo de QA histórico V1.2; não o execute sobre
instalação existente. O executável de janela do 1.2.1 preserva a interface sem barra
nativa e a proteção de envio. A atualização incremental deve guardar cópia do payload
1.2.0 e perfis antes de substituir somente arquivos descritos no manifesto.

## Limites
A gramática é específica para esta bancada, não para tarefas externas. A escolha
criativa oferece combinações prospectivas de protocolo, não novos testes sobre os dados existentes. Não confundir avaliação de
preferências com modelo de aprendizado profundo. Nenhuma atividade de previsão de
loteria, apostas, ou domínios fora do benchmark civil foi adicionada.


