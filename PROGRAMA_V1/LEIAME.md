# SUTIL · Padrões sutis (MCR Leve) — item 16, versão 1.0

Programa de padrões finos. O 15 (MCR) olha a massa; o SUTIL olha o miúdo. Escrito por Claude em 20/11/2026 (infraestrutura), seguindo o desenho V2 (`..\TELAS_V2\`) e o documento de desenvolvimento de domingo.

- **Abrir:** `SUTIL.bat` (janela própria; usa o Python do ARCH-NEURAL, que tem numpy). Offline.
- **Linha de comando:** `sutil_cmd.py analisar <arquivo>` · `mega [--pista "..."]` · `regua [--completa]` · `codigo <pasta> [--so-raiz]` · `testar`.
- **Varrer código de um programa:** `sutil_cmd.py codigo "<pasta>"` → `SAIDA\codigo_*\suspeitas.md` (arquivo, linha, motivo, força). Só lê.
- **Ponte com o 15:** pacotes TROCA_MCR v1 em `E:\NERAEL_MCR\troca\fila`; o lado do 15 é `conferir_no_15.py` (rodar pela fila do executor).
- **Aprendizado:** `E:\NERAEL_GEP\sutil.gep.sqlite` (contrato GEP V1; só o tipo de achado vira nó). Nunca escreve no cérebro.
- **Pastas:** `sutil\` (motor), `web\` (telas), `DADOS\` (configurações e régua), `SAIDA\` (relatórios), `testes\` (19 testes automáticos).
- Na Mega, nenhum achado é palpite de jogo: sorteio é aleatório.
