# MCRF R04 — Triagem de replicação para poucas linhas

Programa oficial: SUTIL/MCRF. A opção ordena **somente** hipóteses F6
(relações entre pares) já calculadas pelo motor, em tabelas de 24–95 linhas,
até nove colunas. Nenhuma regra nova é declarada significativa. Mantém
p/q, estado, controles e catálogo nativo. O lote externo exige as mesmas
colunas numéricas e rejeita linhas iguais às da descoberta. A análise
externa usa o número de embaralhamentos e o ajuste da origem, fixando
outra semente; conta como replicação se o F6 passa no lote externo na
mesma direção. Falhar em replicar não prova que uma relação não existe.

As alternativas: ordem nativa, margem conservadora (usada só para
ordenar), margem com estabilidade ao retirar blocos da tabela e a
anterior com ajuste aprendido limitado a ±0,08. Até haver 12 provas no
grupo de tamanho efetivo, efeito e estabilidade, não aplica ajuste.
As provas locais em SQLite são idempotentes. Quando disponível, o GEP
nativo recebe episódios e feedback de replicação próprios, sem mudar
os pesos da bancada padrão. Com GEP ausente, o candidato usa a
memória local e reporta a ausência. Não grava tabelas na memória
de aprendizado e não opera no fluxo Mega.

A rota opt-in proposta é `/api/sutil/triagem_replica`. Após a
análise nativa, receba a ordenação com `policy` de `native`, `margin`,
`bounded` ou `learned`. Para avaliação, envie texto do lote externo
em `reserva`; apenas `aprender: true` registra as provas, quando
aprendizado não desativado.

## Validação disponível

O ranker e o SQLite executaram no Linux, com três testes.
O benchmark cria candidatos **SciPy Spearman + BH** na bancada de teste;
não substitui nem afirma ter rodado o cálculo MCRF. No treino: 72 tabelas
de três geradores e 469 provas simuladas. Reserva independente por
família: 90 tabelas com relações implantadas de três outros geradores,
mais 30 controles nulos, com resultados congelados antes da avaliação.
Com orçamento de duas revisões por tabela, certos/180:
**136** com aprendizado limitado, **116** com estabilidade sem
aprendizado, **85** com ordem por q de referência (pesos nativos
desconhecidos, portanto 1), **79** pela margem conservadora.
Em 2/30 controles nulos houve pelo menos um q ≤ 0,05, idêntico sob todas
as ordenações: o ranker não cria, suprime ou corrige esse resultado.
Esses dados sintéticos não demonstram desempenho no dataset do usuário.

O lançamento HTTP real e a coleta dos testes legados foram tentados.
No checkout oficial faltaram `nucleo_app.py` (inicialização HTTP),
`mcr_nucleo.py` (estatística compartilhada) e a biblioteca GEP externa.
Logo a rota, a ponte GEP e a análise externa nativa **não foram executadas**.
Não foi criado substituto para esses três módulos. O candidato permanece
opt-in, sem promoção à main nem instalador novo.

    cd PROGRAMA_V1
    python -m unittest testes.test_replicacao_r04 -v
    PYTHONPATH=. OPENBLAS_NUM_THREADS=1 python experiencias/replicacao_r04/avaliar.py
