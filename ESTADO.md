# MCRF - padrões de dados menores

## Contexto e histórico (22/11/2026)

*Escrito pelo Claude em 22/11/2026 (pedido do doug: cada trabalho na pasta do seu projeto, com contexto e histórico nela). Infraestrutura minha, não aprendizado do Nerael.*

- **Item da lista de domingo:** 16
- **Estado em 21/11 (levantamento):** feito V1 (SUTIL). 19–20/11 PROGRAMA_V1 (19NOV_sutil).
- **Programa:** `E:\PROJETOS\MCRF - padrões de dados menores`
- **Trabalhos do executor ligados a este projeto:** nenhum
- **Relatórios:** `C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso` (pastas com a data e o nome do projeto).

### Histórico (mais novo em cima)
- 22/11: caminhos das fichas do executor atualizados para `E:\PROJETOS\...` depois da reorganização do E: de 21/11.
- 21/11: levantamento da lista de domingo (`21NOV_levantamento_lista_domingo\HISTORICO_DESTA_CONVERSA.md`).

Quem mexer neste projeto: acrescente uma linha no histórico acima (data + o que fez + onde ficou).

- 26/11 noite (Claude Opus): família F15 "união de grupos de chutes" (`sutil\cobertura_ponte.py`), mesma conta do MCR pelo núcleo comum `_COMUM\_NUCLEO_MCR\cobertura_grupos.py`; ligada em `analise.py` (backup `.antes_cobertura_26nov`). Só abre em tabela com concurso + n1..n6 + grupo (linhas SORTEIO = sorteios). Controle: acha grupos plantados, não acha no acaso, não abre em tabela comum. ATENÇÃO: `test_aleatorio_quase_nunca_acha` falha (7 > 2) por causa da ponte MCR6 (com ela desligada passa); não é da F15. Testes com o Python do .venv do ARCH (tem pyflakes).
