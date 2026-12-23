# MRCF – recibo de perfil técnico experimental R1

Base preservada: `f2b889da65945d134807ec1d6ff72fbd1b1b49c4`, candidato recente de incerteza/ruptura. O código de blocos nessa revisão tem o blob `4b1891b68dcbc65fad9da5dbfbc872bf4086c468`, igual ao checkout técnico local usado no teste, sem alteração instalada.

Ensaio separado: [MRC R1 – código, evidência e contraprova](https://github.com/douglascorreacavasso/MRC/tree/candidate/perfis-eficacia-contraprova-20261223/experiencias/PERFIS_EFICACIA_R1), commit `b3271bc0aa010879b1c6e8eb3cfd84364039b3cf`.

640 séries sintéticas de treino, 150 de calibração, 320 de famílias inteiramente reservadas, 160 controles fora do domínio. Misto neural/vizinhança com fallback perdeu do comparador determinístico (regret 0,073186 vs 0,052745; piora relativa 38,76%). Cobriu 55,94%, recusou 160/160 controles declaradamente fora do domínio, falhou duas barreiras. Não promover nem alterar MRCF; o resultado de seno amortecido isolado não permite seleção pós-hoc.

Teste do motor de blocos local com fixture própria seed 6301, 6 blocos: hipótese CPU-latência replicou positivo forte, não replicou nulo e se absteve na deriva. Sem dados reais, novos pesos instalados ou ingestão automática no grafo. Proposta posterior deve comparar vantagem sobre o determinístico com reserva nova por família antes de qualquer ativação.
