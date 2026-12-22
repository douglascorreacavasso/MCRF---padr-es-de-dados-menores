# MRCF Técnico Candidato 1.1.0 (Windows)

O MRCF (também registrado como MCRF/SUTIL) é distinto do MRC. O candidato
instala uma bancada de padrões em dados técnicos civis, com ícone derivado
do logotipo original. Não substitui MRC, MRCF legado, Git main, dados ou
grafo do usuário. O instalador não contém entrada de loteria, navegação de
arquivos privados, importação de dados legados, atualização agendada ou
programas externos. O Windows foi testado com identidade de QA separada.

## Uso e método

No Menu Iniciar abra **MRCF Tecnico Candidato**. O executável serve a
interface no navegador por loopback, sem serviço de rede externa. Pode
usar **Carregar exemplo sintético**, analisar, salvar mediante checkbox
e exportar o documento mínimo. O JSON usa exatamente duas tabelas
rotuladas pelo operador como ensaios independentes em benchmark civil
de software: `cpu_pct`, `latencia_ms`, `fila`, `memoria_mb`, `falha`
e uma chave de caso opaca local. Não informe dados pessoais, financeiros,
clínicos, de apostas ou de segurança ofensiva. Grafo e histórico gravam
apenas IDs opacos, resultados e transições fixas, nunca as linhas.
A afirmação de independência dos ensaios é responsabilidade da bancada,
não validada pelo minerador.

As quatro hipóteses de associação monotônica positiva são predefinidas:
CPU–latência, fila–latência, fila–memória, fila–falha. São testadas nas
duas tabelas separadamente. A correlação é Spearman com empates na média;
p é conservador por permutação `(1+b)/(1+1999)`, sem extrapolar a cauda,
e q é Benjamini–Yekutieli para as quatro hipóteses em cada tabela.
A confirmação requer dois lotes com n≥16, mesmo sentido positivo,
ρ≥0,45 e q≤0,05 em ambos. Constância ou amostra insuficiente provoca
abstenção. Não há interpretação causal nem mineração livre de colunas.
O programa não verifica intercambialidade de amostras repetidas,
serialmente dependentes ou de diferentes populações.

Em 120 lotes sintéticos pareados: 24/24 positivos replicaram; 0/24
controles nulos (qualquer das quatro hipóteses), 0/24 invertidos e
0/24 com sinal restrito à descoberta replicaram. A regra forte usando
o mesmo ajuste e o mesmo efeito, mas apenas a descoberta, sinalizou
todos os 48 casos invertidos/descoberta. Isso demonstra o efeito da
checagem de confirmação nestas fixtures, não taxa de falso positivo
geral, previsão ou qualidade em dados reais.

## Fontes e aprendizagem

O trabalho local pendente foi preservado no Windows antes do checkout
candidato. O novo entry point reutiliza a implementação local do grafo
`GrafoAprendizado`; no instalador sua base é separada e idempotente por
relatório. O núcleo comum privado do próprio projeto foi encontrado e
seus operadores de rank e BH passaram em cinco fixtures de paridade.
O GEP FORJA local também foi testado nativamente em banco descartável:
dois nós e uma aresta. Esses dois arquivos privados e `nucleo_app.py`
não são empacotados ou redistribuídos. O legado R04 `29df647` permanece
intacto. Prestação de contas: não houve homologação da rota HTTP R04
legada, de seus pesos ou do grafo existente do usuário. O relatório
`mrcf.resultado.tecnico.v1` é a única ponte oferecida ao MRC; um
validador independente reconferiu o envelope sintético HTTP com q/decisão.
Sem fila automática nem escrita no perfil ativo do MRC.

O laboratório shadow treinou uma MLP 5→8→1 em 256 descobertas de 64
tabelas procedurais, supervisionada por confirmação de replicação. Na
reserva de 64 tabelas de quatro famílias distintas, incluindo 12 nulas,
achou uma réplica na primeira escolha em 22 tabelas: empate com o
comparador q+efeito+estabilidade, com 46 abstenções/fallback. A perda de
treino mudou de 0,73994 para 0,13760. Não houve ganho demonstrado de
ordenação; não foi promovida, não altera p/q e não está no instalador.
A pasta de perfil do candidato continua com o grafo de resultados
mínimos, não um treinamento neural automático.

## Instalação, atualização e retorno

O setup EXE tem verificação SHA-256, atalho no Menu Iniciar e identidade
separada. Atualize manualmente com setup da mesma família e não compartilhe
o banco. O teste em QA fez 1.0.0→1.1.0, comprovou bloqueio de downgrade e
desinstalação preservando o SQLite sintético. Para retornar ao estado
anterior, remova somente **MRCF Tecnico Candidato** em Aplicativos
instalados; o perfil técnico é preservado, e o MRC e o checkout antigo
não são alterados. Não há certificação final de uma versão do legado.

Para reproduzir use venv Python 3.12 exclusivo com NumPy 2.2.6 e
PyInstaller 6.22.3, `prova_tecnica.py --bancada`, `build.ps1` e
`setup.ps1 -QA`; a instalação local só é feita pelo operador com
`setup.ps1 -QA -Instalar`. Pesos/resultados e dados privados não são
requisitos da instalação.
