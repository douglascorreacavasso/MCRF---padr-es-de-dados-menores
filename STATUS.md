<!-- PLANO-MELHORIAS-2026-12-21 -->
# STATUS — MRCF — micropadrões (especialista em amostras pequenas)

**Status oficial:** ATIVO
**Atualizado em:** 21/12/2026 (plano de melhorias consolidado)

**Prioridade no plano:** Etapa 4 (saída padronizada)

## Checklist (lista fechada — sem feature nova no meio)

- [ ] NÃO fundir com o MRC — manter separado
- [ ] Padronizar a saída no mesmo contrato do MRC: `tipo_entrada`, `tamanho_amostra`, `confianca`, `padroes_achados`, `origem`, `data`
- [ ] Participar do relatório comparativo MRC × MRCF
- [ ] Registrar no README: nome correto é MRCF (o repo ainda se chama MCRF)

## Por quê

Juntar os dois mataria a sensibilidade do especialista em pouco dado.

<!-- EXECUCAO-2026-12-21 -->
## Execução 21/12/2026

- FEITO: o exportar grava também `saida_padrao.json` no contrato comum `padroes-v1` (produtor, tipo_entrada, origem, data, tamanho_amostra, testes, ajuste, confianca, padroes_achados). Relatório e CSV antigos inalterados.
- Testado isolado: OK. Os testes completos dependem do `_NUCLEO_MCR` no E: (fora do repo).

---
Plano mestre: `DOCUMENTA-O-BASE/PLANO-MELHORIAS-2026-12.md`
