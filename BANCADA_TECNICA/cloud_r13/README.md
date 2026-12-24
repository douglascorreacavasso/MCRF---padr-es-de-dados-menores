# R13 — calibração por ruído/autocorrelação e templates disjuntos: REPROVADA
24/12/2026, Dot cloud; candidata isolada retrospectiva e sintética, nenhuma previsão, apostas, treinamento neural, integração, banco ou alteração em instalação. Fontes nativas MRC e MRCF verificadas por SHA256. Pré-registro, regra e sementes congelados antes da calibração; limiares condicionais ajustados apenas em novos positivos antes de abrir a reserva. Nenhum cálculo histórico repetido, nenhum label R11/R12 reutilizado.

720 registros de calibração (240 seeds; 714 passaram a guarda inicial), 1.680 registros de reserva (240 novas seeds), 480 checkpoints, 2.160 chamadas MRC e 11.768 MRCF reais, 17,71s. Todas as partições são separadas; casos dentro de um seed são pareados. IC Wilson é descritivo por estrato. 
**26/27 critérios, R13 reprovada.** A única falha foi taxa absoluta de falso certificado em defeitos: 80/480=16,67%, acima de 10%. Redução de 108/480=22,50% (B2) para 80/480, −25,93%, atende ganho relativo >=25%. Comparação B0 48/480=10%, B1 95/480=19,79%. B0 teve menor falso positivo, mas cobertura simétrica baixa; esta limitação impede declarar a combinação melhor em todos os critérios.
Cobertura de positivos C 689/720=95,69%, B2 696/720=96,67%, B1 692/720=96,11%, B0 582/720=80,83%. Todas as portas de cobertura e perda por estrato passaram. C jamais certifica caso recusado pelo B2 (1680/1680). Impulso e ausência recusados integralmente (0/240 certificado em cada).

| Regime | C | B2 | B1 | B0 |
|---|---:|---:|---:|---:|
| Limpo (positivos) | 240/240 | 240/240 | 240/240 | 240/240 |
| Ruído baixo (positivos) | 225/240 | 229/240 | 226/240 | 240/240 |
| Ruído alto (positivos) | 224/240 | 227/240 | 226/240 | 102/240 |
| Defeito local (falsos certificados) | 80/240 | 108/240 | 95/240 | 20/240 |
| Defeito amplo (falsos certificados) | 0/240 | 0/240 | 0/240 | 28/240 |
| Impulso (falsos certificados) | 0/240 | 0/240 | 0/240 | 0/240 |
| Ausência (falsos certificados) | 0/240 | 0/240 | 0/240 | 0/240 |

Defeito local em log_hump: B2 62→C59 de 120; atan_plateau: 46→21 de 120. Os perfis e subtipo do defeito variam conjuntamente pela paridade do seed (unilateral vs bipolar), portanto não é possível atribuir a diferença a uma única causa. O maior gargalo restante é o pequeno defeito unilateral/local sob ruído alto; não corrigir os limiares com esses labels. Resultado imutável e não promovido.

## Próxima hipótese (não executada)
Uma eventual R14 deve usar desenho fatorial que desacople forma da geometria, subtipo focal, magnitude, autocorrelação e ruído. Calibrar regras com positivos e um conjunto novo de negativos de desenvolvimento, comparando fronteiras de risco/cobertura, com orçamento explícito para falsos certificados (FPR <=10%) e cobertura em cada estrato. Testar templates não sobrepostos de forma cega e estimativa de ruído fora da região de suspeita; manter o limite do baseline forte inviolável. Fixar seeds, escolha de método e critérios antes de abrir uma reserva completamente inédita, sem importar labels R11/R12/R13 nem repetir reservas. Não há prova de que essa hipótese atingirá as metas. A R13 encerra este lote; não disparar automaticamente outra rodada.

## Experiência portátil
O helper transfer.py conserva verificações anteriores e estende IDs até R13. Primeiro use python transfer.py import MRC_MRCF_R13_experiencia.zip ledger-isolada.jsonl (dry-run). --apply só após revisão, em ledger nova/separada; segunda importação deve retornar 0 novos e 2400 duplicados. O pacote contém só metadados sintéticos, hashes, métricas e protocolo, não arrays de contorno; não execute/recalcule para transferir. Candidato REPROVADO, não ingerir como treinamento automático; preservar rótulos de partição e o resultado negativo. O pacote de auditoria arquiva também os checkpoints originais e fonte congelada por SHA.
