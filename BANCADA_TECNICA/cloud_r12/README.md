# R12 — evidência focal com limiar residual inviolável: REPROVADO
24/12/2026, cloud, candidato isolado. MRC e MRCF nativos conferidos por SHA, sem histórico, treinamento neural, previsão, dados privados, hardware, banco ou produção. R11 foi reprovada e não foi reutilizada. Protocolo e código congelados antes da calibração, 480 novos registros positivos (160 seeds) + 1.400 novos registros holdout (200 seeds). 360 checkpoints inéditos, zero reutilizados, 1.680 chamadas MRC e 10.080 MRCF, 18,75s. Nenhum resultado antigo recalculado. Registros do mesmo seed são pareados; intervalos Wilson por estrato descritivos. Métricas preservadas mesmo quando negativas.

## Resultado
21/27 portões, REPROVADO. C nunca certificou caso rejeitado por B1 (1400/1400), e os impulsos e ausências foram recusados integralmente (0/200 cada). Nenhum estrato de defeito teve aumento de falso certificado versus B1. Redução de falsos certificados: 61/400 (15,25%) → 47/400 (11,75%), −22,95%; mínimo pré-registrado ≥25% e máximo absoluto ≤10%, portanto reprovado. B0 68/400 (17%); A 400/400. Cobertura simétrica C 549/600 (91,50%), B1 560/600 (93,33%), B0 551/600 (91,83%). Não confundir cobertura com precisão.
| Regime | C | B1 | B0 |
|---|---:|---:|---:|
| Limpo (positivos) | 200/200 | 200/200 | 200/200 |
| Ruído baixo (positivos) | 172/200 | 178/200 | 200/200 |
| Ruído alto (positivos) | 177/200 | 182/200 | 151/200 |
| Defeito local (falsos certificados) | 47/200 | 61/200 | 38/200 |
| Defeito amplo (falsos certificados) | 0/200 | 0/200 | 30/200 |
| Impulso (falsos certificados) | 0/200 | 0/200 | 0/200 |
| Ausência (falsos certificados) | 0/200 | 0/200 | 0/200 |

C em exp_bell com ruído baixo: 83/100 vs B1 86/100 e B0 100/100; em logistic com ruído baixo: 89/100, B1 92/100, B0 100/100. Falhou cobertura mínima em exp_bell e perda ≤10 pp no agregado e em ambas famílias. Em defeito local exp_bell 34→31 falso; logistic 27→16. A nova proteção estrutural corrigiu a falha R11 de abrir o limiar, mas o método não atingiu critérios de acerto operacional. Não promover e não ajustar sobre a reserva.

## Próxima hipótese (ainda não executada)
Investigar calibração condicional à escala e autocorrelação observadas, com estratos de calibração novos, mais um contraste focal não sobreposto entre regiões e templates localizados pré-fixados. O principal limite observado não é só o veto focal: B1 já perde cobertura em baixo ruído. Comparar baseline forte B0/B1, novo baseline de resíduos calibrado por estrato e candidato com veto, sem relaxar o teto do baseline escolhido e sem usar os casos/labels R11/R12 no ajuste. Uma nova reserva deve congelar regra, critérios e seeds disjuntos antes de gerar. Não declarar ganho neural, causal ou homologação.

## Portabilidade
Helper transfer.py conserva as proteções de R10, agora IDs até R12 incluídos. Importação apenas de metadados/IDs e digests numa ledger isolada, sem execução das experiências, alteração de banco ou treinamento. Primeiro: python transfer.py import MRC_MRCF_R12_experiencia.zip ledger-isolada.jsonl. Após revisão manual, --apply anexa somente IDs novos. Se desejar rollback, use recibo correspondente e ledger com hash atual inalterado. O pacote separado de auditoria inclui código, fontes, lock, checkpoints e resultados. Preservar distinção calibração/holdout e status reprovado.
