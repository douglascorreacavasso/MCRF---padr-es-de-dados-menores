# MRCF 1.2.2 — receptor neural CAIN (candidato)

Preserva a versão 1.2.1 instalada e sua experiência. A adição conecta o MLP 8→8→1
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

Candidato adicional 1.2.2; não instalar sem regressões, instalador e validação.
A versão 1.2.1, MRCF histórico 1.1 e MRC ativo ficam intactos.

