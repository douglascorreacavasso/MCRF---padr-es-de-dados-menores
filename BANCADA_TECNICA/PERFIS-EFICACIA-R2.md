# R2 – recibo da contraprova de custo

A correção planejada em R1 foi executada como [experiência separada R2](https://github.com/douglascorreacavasso/MRC/tree/candidate/perfis-eficacia-contraprova-20261223/experiencias/PERFIS_EFICACIA_R2), commit `b01640c0858f1150d44e9e867346e9c8244963be`.

Treino reaproveitou R1 já exposta, mas calibração e reserva R2 são famílias integralmente novas. A rede passou a prever vantagem relativa ao determinístico e a guardar intervalo conservador. Sem guarda, acertou mais decisões ótimas, mas perdeu em custo; com guarda, não trocou método em nenhuma das 320 séries. Regret igual ao baseline 0,030354, cobertura zero, 160 controles fora dos limites rejeitados. Falhou ganho e cobertura. A proteção funciona nesse ensaio; não constitui melhoria funcional. Status: não promover. Versão e inferência MRCF atuais não foram alteradas; não há dados reais ou pesos transferidos.
