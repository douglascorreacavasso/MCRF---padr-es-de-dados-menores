# MRCF Técnico por blocos 1.2.0 — candidato Windows

Este é um aprofundamento da bancada civil MRCF 1.1, não do MRC instalado.
Os relatórios simples V1 continuam disponíveis no candidato, sem
alteração de método. O programa anterior, o MRC, o checkout original
com suas alterações locais e o candidato 1.1 não foram substituídos.
O perfil técnico 1.2 nasce separado, sem migração automática e sem
base GEP de outros programas no instalador.

## Usar e interpretar

Abra **MRCF Tecnico Blocos Candidato** e escolha **Bancada de blocos
V1.2**. O exemplo local mostra as duas tabelas de **blocos**. Use apenas
ensaios independentes em benchmarks de software civil. Um bloco contém
3–24 medidas técnicas, e um lote tem até 32 blocos. Há quatro hipóteses
fixas e dados numéricos delimitados. Não aceita nomes, textos livres,
apostas, saúde, finanças, armas, investigações de pessoas ou atividade
de segurança ofensiva. A independência e intercambialidade dos blocos
devem ser previstas pelo desenho experimental, não inferidas pelo app.

### O que mudou e por quê

| Lacuna | Melhoria V1.2 |
| --- | --- |
| Medições correlacionadas no mesmo ensaio podiam inflar n | cada bloco tem peso igual; mediana por bloco, proporção para falha. Só se embaralham blocos, nunca linhas. |
| Poucas unidades e p aproximado | p exato com todas as permutações de 6 a 7 blocos (inclui empates); a partir de 8, 4.095 permutações com semente fixa e correção +1. Abaixo de 6, abstém. |
| Mais de uma hipótese que pode compartilhar variáveis | BY padrão para dependência arbitrária; Holm disponível; BH é mostrado como exploratório, mas a decisão conserva BY. q independente por lote. |
| Um bloco extremo ou mudança dos lotes | estabilidade leave-one-block-out, abstenção se forte sensibilidade, deriva marginal robusta, constância ou falta de blocos. O restante mantém o efeito e sentido mínimos nos dois lotes. |
| Efeito incerto | intervalo percentil bootstrap emparelhado por blocos, descritivo, a partir de 8; se mais de 20% das amostras degeneram, omite o intervalo. Não usa o intervalo como certificado inferencial. |
| Reanálise, cache e exportação | LRU de 64 relatórios em memória, sem reter linhas, chave inclui revisão/método, correção, lotes normalizados e vínculo macro. Uma mudança de lote recalcula a prova inteira. Exportação SQLite só opt-in, reabertura e deduplicação testadas. |
| Descoberta macro e confirmação micro | o envelope `mrc.hipotese.tecnica.v1` vincula apenas o ID fixo de hipótese, versão declarada e fingerprint. Sem dados, comandos nem caminhos. A confirmação fornece feedback estruturado, nunca executa o pedido macro sem acionamento e dados novos. |

O fluxo real no MRC não foi alterado; a ponte publicada é um protocolo
de troca manual, não aprendizado automático. O validador separado
confere p em grade exata/Monte Carlo, q e estados, sem autenticar o
emissor nem verificar o desenho amostral.
Para MNEMOS há um exportador offline limitado à fixture sintética
congelada, exigindo opção explícita. Produziu quatro evidências
minimizadas; nenhuma foi ingerida, promovida ou treinada no MNEMOS.
Não há integração HEUREKA ativa nem mineração do item 13.

## Evidência observada, não extrapolada

Com 6, 8 e 12 blocos por lote e 20 cenários de cada forma por estrato:
60/60 sinais sintéticos positivos **fortes** confirmados, 0/60 controles
nulos confirmaram qualquer hipótese, 0/60 inversões e 60/60 derivas
fortes abstiveram na hipótese-alvo. Os seeds são reutilizados entre
estratos de tamanho; não combinar os resultados como 60 ensaios
independentes. Em cada estrato, o IC de Wilson de 0/20 vai até 16,1%.
Não se trata de garantia geral de tipo I, calibração, poder ou causalidade.
Duplicar as linhas dentro dos mesmos blocos não mudou n, p ou q na prova.

A MLP própria foi avaliada **somente em sombra**: 48 tabelas de treino,
48 de reserva de famílias diferentes, 192 candidatos de treino,
8 controles nulos e 8 sinais fracos na reserva. Perda .74536→.13955;
empate de 10/48 primeiras revisões com o comparador q+efeito+estabilidade,
com 46 abstenções/fallback. Nenhum peso foi instalado ou promovido.
A autoridade permanece com o teste determinístico. Não há promessa de
autoaperfeiçoamento em dados do usuário sem prova de generalização.

## Windows

Ícone original preservado. Instalação por usuário separada da versão
1.1. QA com versões de setup sintéticas 1.1.0/1.2.0: upgrade, bloqueio de
downgrade e desinstalação preservando o SQLite com os dois esquemas.
O executável final instalado foi testado via HTTP e Edge headless em
perfil descartável de prova. Para rollback, desinstale só **MRCF Tecnico
Blocos Candidato**; o instalador não apaga os dados da bancada.
A instalação anterior do MRCF 1.1 e seus dados permanecem à parte.

Build: Python 3.12 em venv exclusivo, NumPy 2.2.6, PyInstaller 6.22.3,
Inno Setup 6. `prova_blocos.py --bancada`, `build.ps1` e `setup.ps1 -QA`.
`setup.ps1 -QA -Instalar` faz instalação local apenas após a prova.
