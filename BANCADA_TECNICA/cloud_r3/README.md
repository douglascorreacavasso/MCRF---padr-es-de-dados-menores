# MRCF R3 — auditoria técnica sintética no servidor
Base: MRCF `11a22e5546e295db703a8400938fd9ba28b00967`; referência MRC R2b `c47f746faa2b6f5643a550bc9b3b10047ea29aed`. Nenhum dado real/pessoal, jogo de azar, finanças ou decisão automatizada. A rodada não alterou o motor antigo ou o sistema instalado.

## Resultados (preregistrados)
Executei o motor real `micro_series.analisar_micro` em 560 casos de desenvolvimento e 1.120 casos inéditos de holdout. O candidato B conserva o mesmo modelo/predição A, adicionando veto calibrado por diferenças locais observadas antes do alvo. 18/18 gates sintéticos passaram; não é homologação de sensores reais. Alta precisão: 54/80 estáveis aceitos, 48/54 dentro da faixa e 53/54 dentro da tolerância; baixa: 58/80 aceitos, 51/58 dentro da faixa, 58/58 dentro da tolerância. A aceitou 59/80 e 64/80, respectivamente. B absteve 100% nas cinco rupturas observáveis nos 80 casos por precisão. Slope-baixa: A absteve 33/80, B 80/80. Rupturas que só aparecem no valor futuro não são detectáveis: zero cobertura nos casos surpresa aceitos. Não extrapolar.

Aprendizado mensurável = calibração do limiar, não rede neural/pesos. Curva de 20–160 casos de calibração com validação de desenvolvimento fixa: limiares 1,7133; 1,5742; 1,6231; 1,6284. Aceitações estáveis altas 27, 24, 26, 26/40; baixas 30, 26, 29, 29/40. Não houve melhoria monotônica; o tamanho final foi predefinido, sem ajuste no holdout. 

Cooperação: comparei os guardas MRC e MRCF sobre 560 novos grupos sintéticos, usando limiares MRC R2b publicados anteriormente, sem rerodar a rodada anterior. A união vetou 15% dos nulos vs MRC 6,25% e MRCF 10%; pior recuperação de ruptura observável MRC 92,5% e híbrido 92,5% (MRCF 10%). **Híbrido reprovado**, sem ganho incremental. A pequena janela MRCF não substitui as referências macro e pode perder rupturas mais antigas.

## Reprodução e transferência
- Executar `python -B run_cloud.py NOVA_PASTA CAMINHO_MRC_R2_AUDIT.PY RECIBO_MRC_R2B.JSON` em ambiente com NumPy. Os dois arquivos MRC devem vir do commit exato indicado; a execução verifica o hash do código.
- `summary.json` contém métricas, hashes e receitas de calibração; nenhum valor de sensor bruto. O pacote de experiência contém também os erros normalizados/decisões por caso e hashes, e vetores de calibração dos guardas.
- Verificar e simular importação: `python transfer.py import PACOTE.zip LEDGER.jsonl` (não escreve). Para importar explicitamente: acrescentar `--apply`. Repetição deduplica por ID+digest; conflito é erro, não substituição.
- Para desfazer após importação: `python transfer.py rollback LEDGER.jsonl RECIBO_TRANSACTION.json` (requer hashes atuais e backup corretos, preserva evidências; arquivo vazio se state inicial vazio). Não importar diretamente num banco existente do programa: ledger técnico separado, somente leitura aditiva quando integrar.
- O script não transfere pesos neurais, não promete execução local e não elimina a necessidade de testar a integração real. A fonte continua no ramo candidato, sem promoção para main.
