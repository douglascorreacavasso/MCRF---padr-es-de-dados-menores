# SUTIL · Padrões sutis (MCR Leve) — navegação entre telas

*Desenho do Claude, 16/11/2026. Programa do Windows (moldura comum), item 16, junto com o item 15 (MCR grande).*

## Comum a todas as telas
- **Fita de abas (topo):** Início → 01 · Entrada → 02 · Fonte Mega → 03 · Pista → 04 · Varredura → 05 · Achados → 06 · Ponte 15 → 08 · Treino → 09 · Grafo → 10 · Régua → 11 · Relatório → 12 · Configurações → 13 · Ajuda → 14.
- **Barra lateral de ferramentas:** Colar → 02 · Abrir → 02 (abre o seletor de arquivo e cai no "entendi assim") · Mega → 03 · Pista → 04 · Achar → 05 · Fórmula → 04 (campo de fórmula) · Gráfico → 07 · Ao 15 → 08.
- **Barra de status:** só informa (processador/placa, RAM, versão do núcleo, banco, grafo, fila do 15).
- A tela 07 não tem aba própria: abre a partir de um achado (06), da ferramenta Gráfico ou do modo instrução.

| Tela | Botão | Destino / ação |
| --- | --- | --- |
| 01 Início | Recuperar rascunho | 02 com a tabela e as 2 pistas do rascunho |
| 01 Início | Descartar | apaga o rascunho único; fica na 01 |
| 01 Início | Colar uma tabela | 02 |
| 01 Início | Fonte Mega | 03 |
| 01 Início | Dar uma pista | 04 |
| 01 Início | Dados dos outros programas | 09 |
| 01 Início | ver achados / ver / relatório / ver na ponte / ver pista (tabela) | 06 / 09 / 12 / 08 / 04 |
| 01 Início | abrir régua | 11 |
| 01 Início | Nova análise | 02 |
| 01 Início | Modo instrução | 14 |
| 02 Entrada | Confirmar leitura e achar padrões | 05 (cópia congelada da tabela) |
| 02 Entrada | Dar uma pista antes | 04 |
| 02 Entrada | Corrigir coluna (clique no tipo) | ação: troca o tipo da coluna na própria 02 |
| 02 Entrada | Abrir arquivo… | ação: seletor de arquivo (CSV/TXT/XLSX só valores); volta à 02 |
| 02 Entrada | sim, centavos / não, é R$ / tirar as 3; marcar como falta / manter | ação: resolve a dúvida na própria 02 |
| 02 Entrada | (tabela acima do teto 50.000 × 60) | ação: aviso e envio direto à 08 (fila do 15) |
| 03 Fonte Mega | Usar recorte e achar | 05 |
| 03 Fonte Mega | Pista sobre a Mega | 04 |
| 03 Fonte Mega | O que o 15 já sabe | 08 |
| 04 Pista | está certo / corrigir | ação: confirma ou abre os 7 tipos de pista na própria 04 |
| 04 Pista | Testar a pista primeiro | 05 (família 0, à parte) |
| 04 Pista | Só guardar a pista | ação: grava no banco comum como pista; fica na 04 |
| 04 Pista | Mandar direto ao 15 | 08 |
| 05 Varredura | Ver achados | 06 |
| 05 Varredura | Pausar / Cancelar | ação: pausa ou descarta a rodada; fica na 05 |
| 06 Achados | detalhe e gráfico / detalhe | 07 |
| 06 Achados | conferir no 15 / avisar o 15 | 08 |
| 06 Achados | é sorte, arquivar / já sabia / não faz sentido | ação: episódio de feedback no grafo (10) |
| 06 Achados | Relatório | 12 |
| 06 Achados | O que foi aprendido | 10 |
| 07 Detalhe | é sorte / já sabia / não faz sentido / continua desconfiado | ação: episódio douglas_feedback no grafo |
| 07 Detalhe | Conferir no 15 | 08 |
| 07 Detalhe | Exportar gráfico | 12 |
| 07 Detalhe | Voltar | 06 |
| 08 Ponte 15 | Pôr na fila do 15 | ação: grava o pacote TROCA_MCR v1 e põe na fila do executor; botão trava até a volta |
| 08 Ponte 15 | Voltar à tela pequena | 06 |
| 08 Ponte 15 | rever a pergunta | ação: reabre a discordância A-0071 (pede a sua decisão) |
| 08 Ponte 15 | abrir na varredura (lupa) | 05 com o recorte que o 15 mandou |
| 09 Treino | Analisar selecionadas | 05 |
| 09 Treino | Ver no grafo | 10 |
| 10 Grafo | Validar (validar_gep.py) | ação: roda o validador do contrato GEP V1 |
| 10 Grafo | Achados | 06 |
| 11 Régua | Rodar régua (pela fila) | ação: põe as baterias A–F na fila do executor |
| 11 Régua | Abrir colagem C-17 | 02 com a colagem que falhou |
| 12 Relatório | Exportar | ação: grava em E:\NERAEL_MCR\resultados\i16\… |
| 12 Relatório | Copiar frases para a conversa | ação: copia as frases (com "Poucos dados (N):") para o Nerael |
| 12 Relatório | Voltar | 06 |
| 13 Configurações | Salvar / Restaurar padrão | ação: grava ou volta aos padrões |
| 13 Configurações | Rodar régua depois de mudar | 11 |
| 14 Ajuda | Sair do modo instrução | 06 |
| 14 Ajuda | Ir ao início | 01 |

## Caminhos principais
1. **Tabela colada:** 01 → 02 (entendi assim) → [04 pista] → 05 → 06 → 07 → 08 (fila do 15) → volta do 15 aparece na 01/08.
2. **Mega:** 01 → 03 (recorte; parte guardada fica para o 15) → 04 → 05 → 06 → 12.
3. **Treino com outros programas:** 01 → 09 → 05 → 06 → 10.
4. **Lupa vinda do 15:** 08 (o 15 pede) → 05 → 06.
5. **Confiança:** qualquer tela → 11 (régua) → 13 (limites) → 11.
