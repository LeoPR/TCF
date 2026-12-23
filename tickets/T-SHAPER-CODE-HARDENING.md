---
title: T-SHAPER-CODE-HARDENING, amostragem e integridade do Shaper
status: open
priority: P2
created: 2026-05-30
updated: 2026-12-23
blocked-by: []
related:
  - src/shaper/pipeline.py
  - T-SHAPER-SCIENTIFIC-GATING
---

# Amostragem e integridade do Shaper

- [x] Selecionar tabelas antes de carregar linhas e preservar os totais do hub.
- [x] Fixar a ordem das estratégias, com falha explícita em importações ausentes.
- [x] Compartilhar as cotas com a seleção por chave estrangeira e aplicar o
  volume uma vez. Preservar o nome das colunas ao remover prefixos em junções.
  Ver [test_shaper.py](../tests/test_shaper.py).
- [x] Verificar integridade referencial, volume da tabela de fatos e
  reprodutibilidade nas [amostras relacionais](../tests/test_shaper_scientific.py).
- [x] Conferir dados reconstruídos e consultas sobre pares de colunas nas
  [amostras completas](../tests/test_shaper_codec.py).
- [x] Unir referências a dimensões compartilhadas em ordem topológica,
  verificar cadeias longas e rejeitar ciclos ou referências órfãs em escopo.
  Conferir o esquema completo do TPC-H além do recorte em cadeia.
- [ ] Medir o pico para uma única tabela grande. A seleção de esquema evita
  materializar tabelas excluídas, mas cada tabela selecionada ainda cabe inteira
  em memória durante o sorteio.

O [guia do Shaper](../src/shaper/README.md) indica quais conclusões cada teste permite.
