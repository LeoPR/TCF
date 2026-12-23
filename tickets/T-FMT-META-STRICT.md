---
title: T-FMT-META-STRICT, integridade de metadados e limites de expansão
status: open
priority: P3
created: 2026-07-10
updated: 2026-12-23
gate: pre-1.0
blocked-by: []
related:
  - tickets/T-QA-8-material-comprobatorio.md
  - tickets/T-TOOL-TCF-FIX-CORRUPTION.md
  - tickets/T-API-BOUNDARY-CONTRACTS.md
  - experiments/lab/dirty/notas/2026-05/futuras-otimizacoes-formato.md
---

# Integridade dos metadados e limites de expansão

O leitor rejeita estruturas impossíveis de emitir. Uma troca de nome ou de
conteúdo que produza outro documento válido exige integridade externa ao texto
TCF. O registro O-FMT-20 trata do transporte e do armazenamento.

## Garantias verificáveis

- [x] Validar tamanhos, escapes, identificadores de nature, índices do dicionário
  e delimitadores do split. Em `view`, conferir comprimentos entre colunas lidas.
- [x] Rejeitar referências inexistentes, intervalos inválidos e leituras sem
  progresso. Ver [test_decode_corpo_failloud.py](../tests/test_decode_corpo_failloud.py).
- [x] Aplicar [`max_length`](../docs/reference/api.md) em colunas, tabelas,
  registros e hierarquias. Contar repetições simples, sequenciais e periódicas
  juntas antes de expandir o marcador que excede o teto.
  Ver [test_decode_max_length.py](../tests/test_decode_max_length.py).

## Pendências para a 1.0

- [x] Em `view.select()`, comparar o comprimento da projeção com a contagem
  estrutural quando não há índice e limitar a alocação mesmo sem colunas.
  A contagem isolada continua lazy e avisa sobre divergências.
- [ ] Avaliar custo acumulado entre colunas, fragmentos e strings longas.
  Incluir casos com poucas linhas e alto custo de materialização e conferir
  o comportamento de consultas parciais em `view`.
- [ ] Decidir se escapes de prefixo fora da posição inicial devem ser recusados.
  Exigir contraprova de que o encoder nunca emite cada forma recusada.
